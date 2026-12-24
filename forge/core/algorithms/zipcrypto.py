# forge/core/algorithms/zipcrypto.py
"""
Legacy ZipCrypto (traditional PKWARE) write support for pyzipper.

pyzipper can READ ZipCrypto archives but only WRITE AES-encrypted ones
(there is no ``WZ_ZIP`` constant).  This module adds writing support by
implementing the traditional PKWARE cipher described in the ZIP APPNOTE
and mirroring pyzipper's own ``CRCZipDecrypter``.

Integration notes:
- The 12-byte encryption header must carry a check byte that the reader
  verifies against the high byte of the entry CRC.  ``ZipFile`` computes
  the CRC while streaming, which is *after* the header is written, so
  :func:`write_zipcrypto_entry` does a first pass over the source to
  pre-compute the CRC and hands the check byte to the encrypter.
- ZipCrypto is weak; AES-256 (``--password`` without ``--legacy``) should
  be preferred.  This exists for Windows-Explorer-native compatibility.
"""

import os
import zlib

from pyzipper.zipfile_aes import AESZipFile, AESZipInfo

# Sentinel value passed as AESZipFile(encryption=...) to select this cipher.
ZIPCRYPTO = "zipcrypto"

_ENCRYPTION_HEADER_LENGTH = 12


def _gen_pkware_crc_table():
    """PKWARE key-schedule CRC table (same values as zlib's internal table,
    but zlib.crc32(single_byte) is not the same thing, so generate it)."""
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
        table.append(c)
    return table


class ZipCryptoEncrypter:
    """Traditional PKWARE encrypter matching pyzipper's BaseZipEncrypter API."""

    def __init__(self, pwd):
        if not pwd:
            raise RuntimeError("ZipCrypto encryption requires a password.")
        self.key0 = 0x12345678
        self.key1 = 0x23456789
        self.key2 = 0x34567890
        self._crctable = _gen_pkware_crc_table()
        for byte in pwd:
            self._update_keys(byte)
        self._check_byte = 0

    # ----- key schedule ---------------------------------------------------
    def _crc32(self, ch, crc):
        return (crc >> 8) ^ self._crctable[(crc ^ ch) & 0xFF]

    def _update_keys(self, c):
        self.key0 = self._crc32(c, self.key0)
        self.key1 = (self.key1 + (self.key0 & 0xFF)) & 0xFFFFFFFF
        self.key1 = (self.key1 * 134775813 + 1) & 0xFFFFFFFF
        self.key2 = self._crc32(self.key1 >> 24, self.key2)

    def _cipher(self, data):
        """PKWARE stream cipher.  The key schedule always advances with the
        *plaintext* byte (per APPNOTE), which is what makes encrypt and
        decrypt keystreams identical."""
        out = bytearray(len(data))
        key0, key1, key2 = self.key0, self.key1, self.key2
        crctable = self._crctable
        for i, c in enumerate(data):
            k = key2 | 2
            d = c ^ (((k * (k ^ 1)) >> 8) & 0xFF)
            out[i] = d
            key0 = (key0 >> 8) ^ crctable[(key0 ^ c) & 0xFF]
            key1 = (key1 + (key0 & 0xFF)) & 0xFFFFFFFF
            key1 = (key1 * 134775813 + 1) & 0xFFFFFFFF
            key2 = (key2 >> 8) ^ crctable[(key2 ^ (key1 >> 24)) & 0xFF]
        self.key0, self.key1, self.key2 = key0, key1, key2
        return bytes(out)

    # ----- BaseZipEncrypter API -------------------------------------------
    def update_zipinfo(self, zipinfo):
        # pyzipper zeroes zipinfo.CRC before this hook runs, but the check
        # byte must match the final CRC.  write_zipcrypto_entry stashes the
        # pre-computed CRC on the ZipInfo; restore it and derive the byte.
        crc = getattr(zipinfo, "_forge_crc", 0)
        zipinfo.CRC = crc
        self._check_byte = (crc >> 24) & 0xFF

    def finalize_zipinfo(self, zipinfo):
        pass  # compress_size already includes the 12-byte header

    def encrypt(self, data):
        return self._cipher(data)

    def encryption_header(self):
        # 11 random bytes + the CRC check byte, all run through the cipher.
        plain = bytearray(os.urandom(_ENCRYPTION_HEADER_LENGTH - 1))
        plain.append(self._check_byte)
        return self._cipher(plain)

    def flush(self):
        return b""


class ZipCryptoZipFile(AESZipFile):
    """AESZipFile that can also write legacy ZipCrypto entries."""

    def get_encrypter(self):
        if self.encryption == ZIPCRYPTO:
            return ZipCryptoEncrypter(pwd=self.pwd)
        return super().get_encrypter()


class ForgeZipInfo(AESZipInfo):
    """AESZipInfo + one extra slot for the pre-computed CRC (needed because
    pyzipper zeroes ZipInfo.CRC before the encrypter sees it)."""
    __slots__ = ("_forge_crc",)


def write_zipcrypto_entry(zf: ZipCryptoZipFile, path: str, arcname: str,
                          compress_type: int) -> None:
    """Write one file into ``zf`` as a legacy ZipCrypto entry.

    Does a first streaming pass to compute the CRC (needed for the check
    byte) before the entry header/encryption header are written.
    """
    crc = 0
    size = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            crc = zlib.crc32(chunk, crc)
            size += len(chunk)

    zf.zipinfo_cls = ForgeZipInfo
    info = ForgeZipInfo.from_file(path, arcname)
    info.compress_type = compress_type
    info.file_size = size
    info._forge_crc = crc
    force_zip64 = size * 1.05 > 0xFFFFFFFF
    with zf.open(info, "w", force_zip64=force_zip64) as dest:
        with open(path, "rb") as src:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                dest.write(chunk)
