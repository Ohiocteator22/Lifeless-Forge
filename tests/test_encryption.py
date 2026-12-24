import pytest
import os
from pathlib import Path
from forge.core import generate_zip, extract_archive, CompressionOptions
import forge.core

def _gen(output, **kw):
    """Build CompressionOptions and run generate_zip (current API)."""
    return generate_zip(CompressionOptions(output=str(output), **kw))

def test_encryption_correct_password(tmp_workdir):
    output = tmp_workdir / "encrypted.zip"
    _gen(output, extracted_mb=1, pattern="A", password="secret", algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), password="secret", output_dir=str(extracted_dir))
    assert (extracted_dir / "compression_test_data.bin").exists()

def test_encryption_wrong_password(tmp_workdir):
    output = tmp_workdir / "encrypted.zip"
    _gen(output, extracted_mb=1, pattern="A", password="secret", algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    with pytest.raises(Exception):  # May raise RuntimeError or ValueError
        extract_archive(str(output), password="wrong", output_dir=str(extracted_dir))

def test_encryption_legacy(tmp_workdir):
    output = tmp_workdir / "encrypted_legacy.zip"
    _gen(output, extracted_mb=1, pattern="A", password="secret", legacy_crypto=True, algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), password="secret", output_dir=str(extracted_dir))
    assert (extracted_dir / "compression_test_data.bin").exists()
    # Legacy ZipCrypto must be readable by the stdlib (Windows-native) reader
    import zipfile
    with zipfile.ZipFile(str(output)) as z:
        data = z.read("compression_test_data.bin", pwd=b"secret")
    assert data[:16] == b"A" * 16

def test_encryption_missing_pyzipper(monkeypatch, tmp_workdir):
    # If pyzipper is installed, we skip this test.
    if forge.core.HAS_PYZIPPER:
        pytest.skip("pyzipper is installed, cannot test missing dependency")
    # Without pyzipper, generating with password should raise ConfigurationError
    from forge.exceptions import ConfigurationError
    with pytest.raises((ConfigurationError, ImportError)):
        _gen(tmp_workdir / "fail.zip", extracted_mb=1, pattern="A", password="secret", algo="deflate", fmt="zip")
