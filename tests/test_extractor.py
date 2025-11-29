"""Tests for PDF text extractor module."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.extractor import (
    PDFExtractor, PDFContent, PageContent, TextLine, TextSpan, TextBlock, extract_pdf
)


class TestPDFExtractor:
    """Tests for PDFExtractor class."""
    
    def test_init_file_not_found(self):
        """Test that FileNotFoundError is raised for missing files."""
        with pytest.raises(FileNotFoundError) as exc_info:
            PDFExtractor("nonexistent.pdf")
        assert "not found" in str(exc_info.value).lower()
    
    def test_init_not_pdf_file(self, tmp_path):
        """Test that ValueError is raised for non-PDF files."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("Hello")
        
        with pytest.raises(ValueError) as exc_info:
            PDFExtractor(txt_file)
        assert "not a PDF" in str(exc_info.value)
    
    @patch("src.extractor.fitz")
    def test_extract_encrypted_pdf(self, mock_fitz, tmp_path):
        """Test that ValueError is raised for encrypted PDFs."""
        # Create a fake PDF file
        pdf_file = tmp_path / "encrypted.pdf"
        pdf_file.write_bytes(b"%PDF-1.4")
        
        # Mock fitz to return encrypted document
        mock_doc = MagicMock()
        mock_doc.is_encrypted = True
        mock_fitz.open.return_value = mock_doc
        
        extractor = PDFExtractor(pdf_file)
        with pytest.raises(ValueError) as exc_info:
            extractor.extract()
        assert "encrypted" in str(exc_info.value).lower()
    
    @patch("src.extractor.fitz")
    def test_extract_single_page(self, mock_fitz, tmp_path):
        """Test extracting text from a single page PDF."""
        # Create a fake PDF file
        pdf_file = tmp_path / "single.pdf"
        pdf_file.write_bytes(b"%PDF-1.4")
        
        # Mock fitz page - rawdict format with chars
        mock_page = MagicMock()
        mock_page.rect.width = 595
        mock_page.rect.height = 842
        mock_page.get_text.return_value = {
            "blocks": [
                {
                    "type": 0,
                    "bbox": (0, 0, 500, 100),
                    "lines": [
                        {
                            "bbox": (10, 10, 200, 25),
                            "spans": [{
                                "bbox": (10, 10, 200, 25), 
                                "size": 12, 
                                "font": "Arial",
                                "chars": [
                                    {"c": "H", "bbox": (10, 10, 20, 25)},
                                    {"c": "e", "bbox": (20, 10, 30, 25)},
                                    {"c": "l", "bbox": (30, 10, 40, 25)},
                                    {"c": "l", "bbox": (40, 10, 50, 25)},
                                    {"c": "o", "bbox": (50, 10, 60, 25)},
                                    {"c": " ", "bbox": (60, 10, 70, 25)},
                                    {"c": "W", "bbox": (70, 10, 80, 25)},
                                    {"c": "o", "bbox": (80, 10, 90, 25)},
                                    {"c": "r", "bbox": (90, 10, 100, 25)},
                                    {"c": "l", "bbox": (100, 10, 110, 25)},
                                    {"c": "d", "bbox": (110, 10, 200, 25)},
                                ]
                            }]
                        },
                        {
                            "bbox": (10, 30, 150, 45),
                            "spans": [{
                                "bbox": (10, 30, 150, 45), 
                                "size": 12, 
                                "font": "Arial",
                                "chars": [
                                    {"c": "L", "bbox": (10, 30, 20, 45)},
                                    {"c": "i", "bbox": (20, 30, 30, 45)},
                                    {"c": "n", "bbox": (30, 30, 40, 45)},
                                    {"c": "e", "bbox": (40, 30, 50, 45)},
                                    {"c": " ", "bbox": (50, 30, 60, 45)},
                                    {"c": "2", "bbox": (60, 30, 150, 45)},
                                ]
                            }]
                        }
                    ]
                }
            ]
        }
        
        mock_doc = MagicMock()
        mock_doc.is_encrypted = False
        mock_doc.__len__ = MagicMock(return_value=1)
        mock_doc.__getitem__ = MagicMock(return_value=mock_page)
        mock_fitz.open.return_value = mock_doc
        mock_fitz.TEXT_PRESERVE_WHITESPACE = 1
        
        extractor = PDFExtractor(pdf_file)
        result = extractor.extract()
        
        assert isinstance(result, PDFContent)
        assert result.filename == "single.pdf"
        assert len(result.pages) == 1
        assert result.pages[0].page_number == 1
        assert len(result.pages[0].lines) == 2
        assert result.pages[0].lines[0].text == "Hello World"
    
    @patch("src.extractor.fitz")
    def test_extract_multi_page(self, mock_fitz, tmp_path):
        """Test extracting text from a multi-page PDF."""
        pdf_file = tmp_path / "multi.pdf"
        pdf_file.write_bytes(b"%PDF-1.4")
        
        # Create mock pages with rawdict format (chars instead of text)
        def create_mock_page(text):
            mock_page = MagicMock()
            mock_page.rect.width = 595
            mock_page.rect.height = 842
            # Build chars from text
            chars = [{"c": c, "bbox": (10 + i*10, 10, 20 + i*10, 25)} for i, c in enumerate(text)]
            mock_page.get_text.return_value = {
                "blocks": [
                    {
                        "type": 0,
                        "bbox": (0, 0, 500, 50),
                        "lines": [
                            {
                                "bbox": (10, 10, 200, 25),
                                "spans": [{
                                    "bbox": (10, 10, 200, 25), 
                                    "size": 12, 
                                    "font": "Arial",
                                    "chars": chars
                                }]
                            }
                        ]
                    }
                ]
            }
            return mock_page
        
        mock_pages = [create_mock_page("Page 1 content"), create_mock_page("Page 2 content")]
        
        mock_doc = MagicMock()
        mock_doc.is_encrypted = False
        mock_doc.__len__ = MagicMock(return_value=2)
        mock_doc.__getitem__ = MagicMock(side_effect=mock_pages)
        mock_fitz.open.return_value = mock_doc
        mock_fitz.TEXT_PRESERVE_WHITESPACE = 1
        
        extractor = PDFExtractor(pdf_file)
        result = extractor.extract()
        
        assert len(result.pages) == 2
        assert result.pages[0].page_number == 1
        assert result.pages[1].page_number == 2
        assert result.pages[0].lines[0].text == "Page 1 content"
        assert result.pages[1].lines[0].text == "Page 2 content"


class TestPDFContent:
    """Tests for PDFContent class."""
    
    def create_test_line(self, text, bbox=(0, 0, 100, 20)):
        """Create a test TextLine object."""
        return TextLine(text=text, bbox=bbox, spans=[])
    
    def create_test_page(self, page_num, lines):
        """Create a test PageContent object."""
        text_lines = [self.create_test_line(line) for line in lines]
        return PageContent(
            page_number=page_num,
            width=595,
            height=842,
            blocks=[],
            lines=text_lines
        )
    
    def test_all_lines_property(self):
        """Test all_lines property combines all pages."""
        content = PDFContent(
            filename="test.pdf",
            filepath=Path("test.pdf"),
            pages=[
                self.create_test_page(1, ["Line 1", "Line 2"]),
                self.create_test_page(2, ["Line 3"]),
            ]
        )
        
        all_lines = content.all_lines
        assert len(all_lines) == 3
        assert all_lines[0].text == "Line 1"
        assert all_lines[1].text == "Line 2"
        assert all_lines[2].text == "Line 3"
    
    def test_all_line_texts_property(self):
        """Test all_line_texts property returns text strings."""
        content = PDFContent(
            filename="test.pdf",
            filepath=Path("test.pdf"),
            pages=[
                self.create_test_page(1, ["Line 1", "Line 2"]),
                self.create_test_page(2, ["Line 3"]),
            ]
        )
        
        assert content.all_line_texts == ["Line 1", "Line 2", "Line 3"]
    
    def test_full_text_property(self):
        """Test full_text property joins page texts."""
        content = PDFContent(
            filename="test.pdf",
            filepath=Path("test.pdf"),
            pages=[
                self.create_test_page(1, ["Page 1 Line 1"]),
                self.create_test_page(2, ["Page 2 Line 1"]),
            ]
        )
        
        assert "Page 1 Line 1" in content.full_text
        assert "Page 2 Line 1" in content.full_text
    
    def test_page_count_property(self):
        """Test page_count property."""
        content = PDFContent(
            filename="test.pdf",
            filepath=Path("test.pdf"),
            pages=[
                self.create_test_page(1, ["Line 1"]),
                self.create_test_page(2, ["Line 2"]),
            ]
        )
        
        assert content.page_count == 2


class TestTextLine:
    """Tests for TextLine class."""
    
    def test_bbox_properties(self):
        """Test bbox coordinate properties."""
        line = TextLine(text="Test", bbox=(10, 20, 100, 40), spans=[])
        
        assert line.x0 == 10
        assert line.y0 == 20
        assert line.x1 == 100
        assert line.y1 == 40
