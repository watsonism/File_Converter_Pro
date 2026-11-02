"""PDF -> PNG conversion (pdf_to_png): registration and real rendering."""

import glob
import os

import fitz
import pytest


def test_pdf_to_png_is_registered():
    from context_menu.formats import CONVERSION_MAP, LABELS
    from converter.registry import CATEGORY_MAP, DISPATCH

    assert CATEGORY_MAP["pdf_to_png"] == "document"
    assert DISPATCH["pdf_to_png"] == ("_pdf_to_png_pages", "png")
    assert "pdf_to_png" in CONVERSION_MAP["pdf"]
    assert LABELS["pdf_to_png"] == "PDF → PNG"


@pytest.fixture
def two_page_pdf(tmp_path):
    src = tmp_path / "sample.pdf"
    doc = fitz.open()
    for i in range(2):
        page = doc.new_page(width=300, height=400)
        page.insert_text((50, 100), f"Page {i + 1}", fontsize=24)
    doc.save(str(src))
    doc.close()
    return src


def test_pdf_to_png_writes_one_png_per_page(two_page_pdf, tmp_path):
    from converter.converters import AdvancedConverterEngine

    out = tmp_path / "out"
    out.mkdir()
    result = AdvancedConverterEngine().convert("pdf_to_png", str(two_page_pdf), str(out))

    assert result.success, result.error
    names = sorted(os.path.basename(p) for p in glob.glob(str(out / "*")))
    assert names == ["sample.png", "sample_page_2.png"]
    for name in names:
        pix = fitz.Pixmap(str(out / name))
        assert (pix.width, pix.height) == (600, 800)  # 2x matrix of 300x400
