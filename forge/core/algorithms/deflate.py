# forge/core/algorithms/deflate.py
import zipfile
import os
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Any
from forge.core.base import CompressionOptions
from forge.templates import create_pptx_template, create_docx_template, create_xlsx_template
from forge.exceptions import ConfigurationError
import logging

logger = logging.getLogger(__name__)

try:
    import pyzipper
    HAS_PYZIPPER = True
except ImportError:
    HAS_PYZIPPER = False


def _open_encrypted_zip(output, mode, legacy_crypto):
    """Open an encrypted ZIP for writing.

    Returns (zipfile_obj, is_legacy).  AES-256 uses pyzipper.WZ_AES;
    legacy ZipCrypto uses forge's own PKWARE encrypter (pyzipper cannot
    write ZipCrypto – there is no WZ_ZIP constant).
    """
    from forge.core.algorithms.zipcrypto import ZipCryptoZipFile, ZIPCRYPTO
    if legacy_crypto:
        return ZipCryptoZipFile(output, "w", compression=mode, encryption=ZIPCRYPTO), True
    return pyzipper.AESZipFile(output, "w", compression=mode, encryption=pyzipper.WZ_AES), False


def _write_entries(z, entries, legacy_crypto):
    """Write [(full_path, arcname)] entries, honoring the encryption mode."""
    if legacy_crypto:
        from forge.core.algorithms.zipcrypto import write_zipcrypto_entry
        for full_path, arcname in entries:
            write_zipcrypto_entry(z, full_path, arcname, z.compression)
    else:
        for full_path, arcname in entries:
            z.write(full_path, arcname=arcname)


def compress_deflate(options: CompressionOptions, temp_name: str, source: str, target_bytes: int) -> Dict[str, Any]:
    """Compress using DEFLATE (ZIP) – also handles Office formats."""
    if options.fmt in ("pptx", "docx", "xlsx"):
        with tempfile.TemporaryDirectory() as tmpdir:
            if options.fmt == "pptx":
                create_pptx_template(tmpdir)
                dummy_path = "ppt/media/dummy.bin"
            elif options.fmt == "docx":
                create_docx_template(tmpdir)
                dummy_path = "word/media/dummy.bin"
            elif options.fmt == "xlsx":
                create_xlsx_template(tmpdir)
                dummy_path = "xl/media/dummy.bin"
            else:
                dummy_path = "dummy.bin"
            dummy_full = Path(tmpdir) / dummy_path
            dummy_full.parent.mkdir(parents=True, exist_ok=True)
            if source is not None and os.path.isfile(source):
                shutil.copy2(source, dummy_full)
            else:
                shutil.move(temp_name, dummy_full)

            mode = zipfile.ZIP_DEFLATED if options.compression else zipfile.ZIP_STORED
            entries = []
            for root, _, files in os.walk(tmpdir):
                for file in files:
                    full_path = os.path.join(root, file)
                    entries.append((full_path, os.path.relpath(full_path, tmpdir)))

            if options.password is not None:
                if not HAS_PYZIPPER:
                    raise ConfigurationError("pyzipper required for encryption")
                z, legacy = _open_encrypted_zip(options.output, mode, options.legacy_crypto)
                with z:
                    z.setpassword(options.password.encode())
                    _write_entries(z, entries, legacy)
            else:
                with zipfile.ZipFile(options.output, "w", compression=mode) as z:
                    _write_entries(z, entries, False)
    else:
        # Plain ZIP
        if source is not None:
            if os.path.isfile(source):
                entries = [(source, os.path.basename(source))]
            else:
                base_dir = os.path.dirname(source)
                entries = []
                for root, _, files in os.walk(source):
                    for file in files:
                        full_path = os.path.join(root, file)
                        entries.append((full_path, os.path.relpath(full_path, base_dir)))
        else:
            entries = [(temp_name, "compression_test_data.bin")]

        mode = zipfile.ZIP_DEFLATED if options.compression else zipfile.ZIP_STORED
        if options.password is not None:
            if not HAS_PYZIPPER:
                raise ConfigurationError("pyzipper required for encryption")
            z, legacy = _open_encrypted_zip(options.output, mode, options.legacy_crypto)
            with z:
                z.setpassword(options.password.encode())
                _write_entries(z, entries, legacy)
        else:
            with zipfile.ZipFile(options.output, "w", compression=mode) as z:
                _write_entries(z, entries, False)
        if source is None:
            os.remove(temp_name)

    compressed_size = os.path.getsize(options.output)
    return compressed_size

def decompress_deflate(archive: str, password: str, output_dir: str) -> None:
    from forge.core.safe_extract import safe_extract_zip
    if HAS_PYZIPPER:
        with pyzipper.AESZipFile(archive, 'r') as z:
            if password:
                z.setpassword(password.encode())
            safe_extract_zip(z, output_dir)
    else:
        with zipfile.ZipFile(archive, 'r') as z:
            if password:
                z.setpassword(password.encode())
            safe_extract_zip(z, output_dir)
