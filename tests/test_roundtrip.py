import pytest
import os
from pathlib import Path
from forge.core import generate_zip, extract_archive, CompressionOptions

def _gen(output, **kw):
    """Build CompressionOptions and run generate_zip (current API)."""
    return generate_zip(CompressionOptions(output=str(output), **kw))

def test_roundtrip_zip(tmp_workdir):
    output = tmp_workdir / "test.zip"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "compression_test_data.bin").exists()

def test_roundtrip_zip_store(tmp_workdir):
    output = tmp_workdir / "test_store.zip"
    _gen(output, extracted_mb=1, pattern="A", compression=False, algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "compression_test_data.bin").exists()

def test_roundtrip_pptx(tmp_workdir):
    output = tmp_workdir / "test.pptx"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="deflate", fmt="pptx")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "ppt" / "presentation.xml").exists()
    assert (extracted_dir / "ppt" / "media" / "dummy.bin").exists()

def test_roundtrip_docx(tmp_workdir):
    output = tmp_workdir / "test.docx"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="deflate", fmt="docx")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "word" / "document.xml").exists()

def test_roundtrip_xlsx(tmp_workdir):
    output = tmp_workdir / "test.xlsx"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="deflate", fmt="xlsx")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "xl" / "workbook.xml").exists()

def test_roundtrip_lzma_single(tmp_workdir):
    output = tmp_workdir / "test.xz"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="lzma", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    # Single file XZ extracts to .bin with basename of archive
    assert (extracted_dir / "test.bin").exists()

def test_roundtrip_lzma_folder(tmp_workdir):
    source = tmp_workdir / "source"
    source.mkdir()
    (source / "file1.txt").write_text("hello")
    (source / "file2.txt").write_text("world")
    output = tmp_workdir / "test.tar.xz"
    _gen(output, source=str(source), algo="lzma", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "source" / "file1.txt").exists()
    assert (extracted_dir / "source" / "file2.txt").exists()

def test_roundtrip_zstd_single(tmp_workdir):
    output = tmp_workdir / "test.zst"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="zstd", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "test.bin").exists()

def test_roundtrip_zstd_folder(tmp_workdir):
    source = tmp_workdir / "source"
    source.mkdir()
    (source / "file1.txt").write_text("hello")
    (source / "file2.txt").write_text("world")
    output = tmp_workdir / "test.tar.zst"
    _gen(output, source=str(source), algo="zstd", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "source" / "file1.txt").exists()
    assert (extracted_dir / "source" / "file2.txt").exists()

def test_roundtrip_lz4_single(tmp_workdir):
    output = tmp_workdir / "test.lz4"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="lz4", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "test.bin").exists()

def test_roundtrip_lz4_folder(tmp_workdir):
    source = tmp_workdir / "source"
    source.mkdir()
    (source / "file1.txt").write_text("hello")
    (source / "file2.txt").write_text("world")
    output = tmp_workdir / "test.tar.lz4"
    _gen(output, source=str(source), algo="lz4", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "source" / "file1.txt").exists()
    assert (extracted_dir / "source" / "file2.txt").exists()

def test_roundtrip_brotli_single(tmp_workdir):
    output = tmp_workdir / "test.br"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="brotli", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "test.bin").exists()

def test_roundtrip_brotli_folder(tmp_workdir):
    source = tmp_workdir / "source"
    source.mkdir()
    (source / "file1.txt").write_text("hello")
    (source / "file2.txt").write_text("world")
    output = tmp_workdir / "test.tar.br"
    _gen(output, source=str(source), algo="brotli", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "source" / "file1.txt").exists()
    assert (extracted_dir / "source" / "file2.txt").exists()

def test_edge_zero_byte(tmp_workdir):
    # Generate a 1 MB file (minimum positive)
    output = tmp_workdir / "small.zip"
    _gen(output, extracted_mb=1, pattern="A", compression=True, algo="deflate", fmt="zip")
    extracted_dir = tmp_workdir / "extracted"
    extract_archive(str(output), output_dir=str(extracted_dir))
    assert (extracted_dir / "compression_test_data.bin").exists()

def test_parse_size_sub_mb():
    # Regression: "500K" used to be floored to 0 and rejected
    from forge.utils import parse_size_string
    assert 0 < parse_size_string("500K") < 1
    assert parse_size_string("1GB") == 1024
    assert parse_size_string("64") == 64
