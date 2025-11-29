"""PDF Text Extractor Module.

Extract text content from PDF files using PyMuPDF, preserving position information.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

import fitz  # PyMuPDF


@dataclass
class TextSpan:
    """Represents a text span with position information."""
    
    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    font_size: float = 12.0
    font_name: str = ""
    
    @property
    def x0(self) -> float:
        return self.bbox[0]
    
    @property
    def y0(self) -> float:
        return self.bbox[1]
    
    @property
    def x1(self) -> float:
        return self.bbox[2]
    
    @property
    def y1(self) -> float:
        return self.bbox[3]


@dataclass
class TextLine:
    """Represents a line of text with position information."""
    
    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    spans: List[TextSpan] = field(default_factory=list)
    
    @property
    def x0(self) -> float:
        return self.bbox[0]
    
    @property
    def y0(self) -> float:
        return self.bbox[1]
    
    @property
    def x1(self) -> float:
        return self.bbox[2]
    
    @property
    def y1(self) -> float:
        return self.bbox[3]


@dataclass
class TextBlock:
    """Represents a text block with position information."""
    
    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    lines: List[TextLine] = field(default_factory=list)
    block_no: int = 0


@dataclass
class PageContent:
    """Represents extracted content from a single PDF page."""
    
    page_number: int
    width: float
    height: float
    blocks: List[TextBlock] = field(default_factory=list)
    lines: List[TextLine] = field(default_factory=list)
    
    @property
    def text(self) -> str:
        """Get all text from the page."""
        return "\n".join(line.text for line in self.lines)
    
    @property
    def line_texts(self) -> List[str]:
        """Get list of line texts."""
        return [line.text for line in self.lines]


@dataclass
class PDFContent:
    """Represents extracted content from a PDF file."""
    
    filename: str
    filepath: Path
    pages: List[PageContent] = field(default_factory=list)
    
    @property
    def all_lines(self) -> List[TextLine]:
        """Get all lines from all pages with position info."""
        result = []
        for page in self.pages:
            result.extend(page.lines)
        return result
    
    @property
    def all_line_texts(self) -> List[str]:
        """Get all line texts from all pages."""
        return [line.text for line in self.all_lines]
    
    @property
    def full_text(self) -> str:
        """Get full text from all pages."""
        return "\n".join(page.text for page in self.pages)
    
    @property
    def page_count(self) -> int:
        """Get number of pages."""
        return len(self.pages)


class PDFExtractor:
    """Extract text content from PDF files with position information."""
    
    def __init__(self, filepath: str | Path):
        """Initialize extractor with PDF file path.
        
        Args:
            filepath: Path to the PDF file.
            
        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is not a valid PDF.
        """
        self.filepath = Path(filepath)
        
        if not self.filepath.exists():
            raise FileNotFoundError(f"File not found: {self.filepath}")
        
        if self.filepath.suffix.lower() != ".pdf":
            raise ValueError(f"File is not a PDF: {self.filepath}")
    
    def extract(self) -> PDFContent:
        """Extract text content from the PDF with position information.
        
        Returns:
            PDFContent object containing extracted text with positions.
            
        Raises:
            ValueError: If the PDF cannot be opened or is encrypted.
        """
        try:
            doc = fitz.open(self.filepath)
        except Exception as e:
            raise ValueError(f"Cannot open PDF: {self.filepath}. Error: {e}")
        
        if doc.is_encrypted:
            doc.close()
            raise ValueError(f"PDF is encrypted: {self.filepath}")
        
        pages = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_content = self._extract_page(page, page_num + 1)
            pages.append(page_content)
        
        doc.close()
        
        return PDFContent(
            filename=self.filepath.name,
            filepath=self.filepath,
            pages=pages
        )
    
    def _extract_page(self, page: fitz.Page, page_number: int) -> PageContent:
        """Extract content from a single page.
        
        Args:
            page: PyMuPDF page object.
            page_number: 1-based page number.
            
        Returns:
            PageContent object.
        """
        # Get page dimensions
        rect = page.rect
        width = rect.width
        height = rect.height
        
        # Extract text with detailed information using "dict" format
        text_dict = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
        
        blocks = []
        all_lines = []
        
        for block_idx, block in enumerate(text_dict.get("blocks", [])):
            # Skip image blocks
            if block.get("type") != 0:
                continue
            
            block_bbox = (
                block.get("bbox", (0, 0, 0, 0))
            )
            
            block_lines = []
            block_text_parts = []
            
            for line in block.get("lines", []):
                line_bbox = line.get("bbox", (0, 0, 0, 0))
                
                spans = []
                line_text_parts = []
                
                for span in line.get("spans", []):
                    span_text = span.get("text", "")
                    span_bbox = span.get("bbox", (0, 0, 0, 0))
                    font_size = span.get("size", 12.0)
                    font_name = span.get("font", "")
                    
                    if span_text.strip():
                        spans.append(TextSpan(
                            text=span_text,
                            bbox=span_bbox,
                            font_size=font_size,
                            font_name=font_name
                        ))
                        line_text_parts.append(span_text)
                
                line_text = "".join(line_text_parts).strip()
                
                if line_text:
                    text_line = TextLine(
                        text=line_text,
                        bbox=line_bbox,
                        spans=spans
                    )
                    block_lines.append(text_line)
                    all_lines.append(text_line)
                    block_text_parts.append(line_text)
            
            if block_lines:
                blocks.append(TextBlock(
                    text="\n".join(block_text_parts),
                    bbox=block_bbox,
                    lines=block_lines,
                    block_no=block_idx
                ))
        
        return PageContent(
            page_number=page_number,
            width=width,
            height=height,
            blocks=blocks,
            lines=all_lines
        )


def extract_pdf(filepath: str | Path) -> PDFContent:
    """Convenience function to extract text from a PDF file.
    
    Args:
        filepath: Path to the PDF file.
        
    Returns:
        PDFContent object containing extracted text with positions.
    """
    extractor = PDFExtractor(filepath)
    return extractor.extract()

