"""PDF Renderer Module.

Render original PDF pages side-by-side with highlighted differences.
Uses PyMuPDF to render original pages and overlay highlight rectangles.
"""

from pathlib import Path
from typing import List, Dict, Tuple, Optional

import fitz  # PyMuPDF

from .comparator import ComparisonResult, DiffType, LineDiff, WordDiff
from .extractor import PDFContent, TextLine


# Color scheme for highlighting differences (RGB, 0-1 range)
HIGHLIGHT_COLORS = {
    DiffType.ADDED: (0.6, 1.0, 0.6),      # Light green
    DiffType.REMOVED: (1.0, 0.6, 0.6),    # Light red
    DiffType.MODIFIED: (1.0, 1.0, 0.6),   # Light yellow
}


class HighlightInfo:
    """Information about a highlight to be drawn."""
    
    def __init__(self, bbox: Tuple[float, float, float, float], 
                 diff_type: DiffType, page_num: int):
        self.bbox = bbox
        self.diff_type = diff_type
        self.page_num = page_num


def collect_highlights(comparison: ComparisonResult, is_file_a: bool) -> Dict[int, List[HighlightInfo]]:
    """Collect highlight information from comparison results.
    
    For MODIFIED lines, collects word-level highlights instead of line-level.
    For ADDED/REMOVED lines, uses line-level highlights.
    
    Args:
        comparison: ComparisonResult with diff information.
        is_file_a: True for file A highlights, False for file B.
        
    Returns:
        Dict mapping page numbers (1-based) to list of HighlightInfo.
    """
    page_highlights: Dict[int, List[HighlightInfo]] = {}
    
    for diff in comparison.line_diffs:
        if diff.diff_type == DiffType.EQUAL:
            continue
        
        # Determine which page, line object, and word diffs to use
        if is_file_a:
            page_num = diff.page_a
            line_obj = diff.line_obj_a
            word_diffs = diff.word_diffs_a
            # For file A, highlight removed and modified lines
            if diff.diff_type not in (DiffType.REMOVED, DiffType.MODIFIED):
                continue
        else:
            page_num = diff.page_b
            line_obj = diff.line_obj_b
            word_diffs = diff.word_diffs_b
            # For file B, highlight added and modified lines
            if diff.diff_type not in (DiffType.ADDED, DiffType.MODIFIED):
                continue
        
        if page_num <= 0 or line_obj is None:
            continue
        
        if page_num not in page_highlights:
            page_highlights[page_num] = []
        
        # For MODIFIED lines with word-level diffs, use word bboxes
        if diff.diff_type == DiffType.MODIFIED and word_diffs:
            word_highlights = _collect_word_highlights(word_diffs, line_obj, page_num)
            if word_highlights:
                page_highlights[page_num].extend(word_highlights)
            else:
                # Fallback to line-level if no word highlights found
                page_highlights[page_num].append(
                    HighlightInfo(line_obj.bbox, diff.diff_type, page_num)
                )
        else:
            # For ADDED/REMOVED, use line-level bbox
            page_highlights[page_num].append(
                HighlightInfo(line_obj.bbox, diff.diff_type, page_num)
            )
    
    return page_highlights


def _collect_word_highlights(word_diffs: List[WordDiff], line_obj: "TextLine", 
                             page_num: int) -> List[HighlightInfo]:
    """Collect highlights for changed words in a modified line.
    
    Merges adjacent changed words into single highlight regions.
    
    Args:
        word_diffs: List of WordDiff objects with position info.
        line_obj: TextLine object for fallback bbox.
        page_num: Page number for the highlights.
        
    Returns:
        List of HighlightInfo for changed words.
    """
    highlights = []
    
    # Collect bboxes for changed words (non-EQUAL)
    changed_bboxes = []
    for word_diff in word_diffs:
        if word_diff.diff_type == DiffType.EQUAL:
            continue
        
        bbox = word_diff.bbox
        if bbox:
            changed_bboxes.append((bbox, word_diff.diff_type))
    
    if not changed_bboxes:
        return highlights
    
    # Merge adjacent bboxes (on same line, close together horizontally)
    merged = _merge_adjacent_bboxes(changed_bboxes, line_obj.bbox)
    
    for bbox, diff_type in merged:
        highlights.append(HighlightInfo(bbox, diff_type, page_num))
    
    return highlights


def _merge_adjacent_bboxes(bboxes: List[Tuple[Tuple[float, float, float, float], DiffType]],
                           line_bbox: Tuple[float, float, float, float]) -> List[Tuple[Tuple[float, float, float, float], DiffType]]:
    """Merge adjacent bounding boxes into larger regions.
    
    Args:
        bboxes: List of (bbox, diff_type) tuples, sorted by x0.
        line_bbox: Line bounding box for reference.
        
    Returns:
        Merged list of (bbox, diff_type) tuples.
    """
    if not bboxes:
        return []
    
    # Sort by x0 (left edge)
    sorted_bboxes = sorted(bboxes, key=lambda x: x[0][0])
    
    # Threshold for merging (in points, roughly character width)
    merge_threshold = 10.0
    
    merged = []
    current_bbox = sorted_bboxes[0][0]
    current_type = sorted_bboxes[0][1]
    
    for i in range(1, len(sorted_bboxes)):
        bbox, diff_type = sorted_bboxes[i]
        
        # Check if should merge (same diff type and close enough)
        gap = bbox[0] - current_bbox[2]  # x0 of new - x1 of current
        
        if diff_type == current_type and gap <= merge_threshold:
            # Merge by extending current bbox
            current_bbox = (
                min(current_bbox[0], bbox[0]),  # x0
                min(current_bbox[1], bbox[1]),  # y0
                max(current_bbox[2], bbox[2]),  # x1
                max(current_bbox[3], bbox[3])   # y1
            )
        else:
            # Save current and start new
            merged.append((current_bbox, current_type))
            current_bbox = bbox
            current_type = diff_type
    
    # Don't forget the last one
    merged.append((current_bbox, current_type))
    
    return merged
    
    return page_highlights


class SideBySideRenderer:
    """Render two PDFs side-by-side with diff highlights."""
    
    def __init__(self, content_a: PDFContent, content_b: PDFContent,
                 comparison: ComparisonResult, output_path: Path):
        """Initialize renderer.
        
        Args:
            content_a: Extracted content from file A.
            content_b: Extracted content from file B.
            comparison: Comparison result.
            output_path: Path for output PDF.
        """
        self.content_a = content_a
        self.content_b = content_b
        self.comparison = comparison
        self.output_path = output_path
        
        # Collect highlights for both files
        self.highlights_a = collect_highlights(comparison, is_file_a=True)
        self.highlights_b = collect_highlights(comparison, is_file_a=False)
    
    def render(self) -> Path:
        """Render side-by-side comparison PDF.
        
        Returns:
            Path to output PDF.
        """
        # Open both source PDFs
        doc_a = fitz.open(self.content_a.filepath)
        doc_b = fitz.open(self.content_b.filepath)
        
        # Create output document
        output_doc = fitz.open()
        
        # Get max page count
        max_pages = max(len(doc_a), len(doc_b))
        
        # Process each page pair
        for page_idx in range(max_pages):
            # Create combined page with highlights drawn on top
            self._create_side_by_side_page(output_doc, doc_a, doc_b, page_idx)
        
        # Add title page at the beginning
        self._add_title_page(output_doc)
        
        # Save output
        output_doc.save(str(self.output_path))
        output_doc.close()
        
        doc_a.close()
        doc_b.close()
        
        return self.output_path
    
    def _create_side_by_side_page(self, output_doc: fitz.Document,
                                   doc_a: fitz.Document,
                                   doc_b: fitz.Document,
                                   page_idx: int):
        """Create a side-by-side page in the output document.
        
        Args:
            output_doc: Output document.
            doc_a: Document A with highlights.
            doc_b: Document B with highlights.
            page_idx: 0-based page index.
        """
        # Check if pages exist
        has_page_a = page_idx < len(doc_a)
        has_page_b = page_idx < len(doc_b)
        
        # Determine page dimensions
        if has_page_a:
            rect_a = doc_a[page_idx].rect
        else:
            rect_a = fitz.Rect(0, 0, 595, 842)  # A4 default
        
        if has_page_b:
            rect_b = doc_b[page_idx].rect
        else:
            rect_b = fitz.Rect(0, 0, 595, 842)
        
        # Calculate output page size (side by side with gap and header)
        gap = 20  # Gap between pages
        header_height = 40  # Space for filename headers
        margin = 20
        
        # Scale factor to fit both pages
        max_height = max(rect_a.height, rect_b.height)
        total_width = rect_a.width + rect_b.width + gap + 2 * margin
        total_height = max_height + header_height + 2 * margin
        
        # Create new page
        new_page = output_doc.new_page(width=total_width, height=total_height)
        
        # Draw header background
        header_rect = fitz.Rect(margin, margin, total_width - margin, margin + header_height)
        new_page.draw_rect(header_rect, color=(0.9, 0.9, 0.9), fill=(0.95, 0.95, 0.95))
        
        # Draw filenames in header
        font_size = 12
        
        # Left header (File A)
        left_header_center = margin + rect_a.width / 2
        new_page.insert_text(
            (left_header_center - len(self.content_a.filename) * 3, margin + header_height / 2 + 4),
            self.content_a.filename,
            fontsize=font_size,
            fontname="helv",
            color=(0.2, 0.2, 0.2)
        )
        
        # Right header (File B)
        right_header_center = margin + rect_a.width + gap + rect_b.width / 2
        new_page.insert_text(
            (right_header_center - len(self.content_b.filename) * 3, margin + header_height / 2 + 4),
            self.content_b.filename,
            fontsize=font_size,
            fontname="helv",
            color=(0.2, 0.2, 0.2)
        )
        
        # Draw page content areas
        content_top = margin + header_height + 5
        
        # Left page area (File A)
        left_rect = fitz.Rect(
            margin,
            content_top,
            margin + rect_a.width,
            content_top + rect_a.height
        )
        
        # Right page area (File B)
        right_rect = fitz.Rect(
            margin + rect_a.width + gap,
            content_top,
            margin + rect_a.width + gap + rect_b.width,
            content_top + rect_b.height
        )
        
        # Draw borders
        new_page.draw_rect(left_rect, color=(0.7, 0.7, 0.7), width=0.5)
        new_page.draw_rect(right_rect, color=(0.7, 0.7, 0.7), width=0.5)
        
        # Insert page contents
        if has_page_a:
            new_page.show_pdf_page(left_rect, doc_a, page_idx)
        else:
            # Draw placeholder for missing page
            new_page.insert_text(
                (left_rect.x0 + 20, left_rect.y0 + 40),
                "(No corresponding page)",
                fontsize=10,
                color=(0.5, 0.5, 0.5)
            )
        
        if has_page_b:
            new_page.show_pdf_page(right_rect, doc_b, page_idx)
        else:
            # Draw placeholder for missing page
            new_page.insert_text(
                (right_rect.x0 + 20, right_rect.y0 + 40),
                "(No corresponding page)",
                fontsize=10,
                color=(0.5, 0.5, 0.5)
            )
        
        # Draw highlights on top of the rendered pages
        # Page number is 1-based in highlights
        page_num = page_idx + 1
        
        # Draw highlights for file A (left side)
        if has_page_a and page_num in self.highlights_a:
            self._draw_highlights(new_page, left_rect, rect_a, 
                                 self.highlights_a[page_num])
        
        # Draw highlights for file B (right side)
        if has_page_b and page_num in self.highlights_b:
            self._draw_highlights(new_page, right_rect, rect_b,
                                 self.highlights_b[page_num])
        
        # Add page number at bottom
        new_page.insert_text(
            (total_width / 2 - 20, total_height - 10),
            f"Page {page_num}",
            fontsize=9,
            color=(0.5, 0.5, 0.5)
        )
    
    def _draw_highlights(self, page: fitz.Page, target_rect: fitz.Rect,
                         source_rect: fitz.Rect, highlights: List[HighlightInfo]):
        """Draw highlight rectangles on a page.
        
        Args:
            page: Target page to draw on.
            target_rect: Rectangle where the source page was rendered.
            source_rect: Original source page dimensions.
            highlights: List of highlights to draw.
        """
        # Calculate scale factors from source to target
        scale_x = target_rect.width / source_rect.width
        scale_y = target_rect.height / source_rect.height
        
        for highlight in highlights:
            # Get color
            color = HIGHLIGHT_COLORS.get(highlight.diff_type)
            if color is None:
                continue
            
            # Transform bbox from source coordinates to target coordinates
            x0 = target_rect.x0 + highlight.bbox[0] * scale_x
            y0 = target_rect.y0 + highlight.bbox[1] * scale_y
            x1 = target_rect.x0 + highlight.bbox[2] * scale_x
            y1 = target_rect.y0 + highlight.bbox[3] * scale_y
            
            # Add padding
            x0 -= 2 * scale_x
            y0 -= 1 * scale_y
            x1 += 2 * scale_x
            y1 += 1 * scale_y
            
            highlight_rect = fitz.Rect(x0, y0, x1, y1)
            
            # Draw semi-transparent filled rectangle
            # Note: PyMuPDF doesn't support alpha directly in draw_rect,
            # so we use a Shape with fill_opacity
            shape = page.new_shape()
            shape.draw_rect(highlight_rect)
            shape.finish(color=color, fill=color, fill_opacity=0.35)
            shape.commit()
    
    def _add_title_page(self, output_doc: fitz.Document):
        """Add a title page with comparison summary at the beginning.
        
        Args:
            output_doc: Output document.
        """
        # Create title page (A4 landscape-ish)
        width, height = 800, 600
        output_doc.new_page(width=width, height=height)
        
        # Move title page to front
        output_doc.move_page(len(output_doc) - 1, 0)
        
        # Get reference to title page after moving
        title_page = output_doc[0]
        
        # Title - 使用 china-s 字体支持中文
        title_page.insert_text(
            (width / 2 - 100, 80),
            "PDF 对比报告",
            fontsize=24,
            fontname="china-s",
            color=(0.2, 0.2, 0.4)
        )
        
        # File info
        y = 150
        title_page.insert_text((50, y), "对比文件:", fontsize=14, fontname="china-s")
        y += 30
        title_page.insert_text((70, y), f"文件 A: {self.content_a.filename}", fontsize=12, fontname="china-s", color=(0.3, 0.3, 0.3))
        y += 25
        title_page.insert_text((70, y), f"文件 B: {self.content_b.filename}", fontsize=12, fontname="china-s", color=(0.3, 0.3, 0.3))
        
        # Statistics
        stats = self.comparison.stats
        y += 50
        title_page.insert_text((50, y), "对比统计:", fontsize=14, fontname="china-s")
        y += 30
        
        # Draw colored boxes with stats
        box_width = 150
        box_height = 60
        box_y = y
        
        # Equal lines - 相同
        self._draw_stat_box(title_page, 50, box_y, box_width, box_height,
                           "相同", stats["equal"], (0.9, 0.9, 0.9))
        
        # Added lines - 新增
        self._draw_stat_box(title_page, 50 + box_width + 20, box_y, box_width, box_height,
                           "新增", stats["added"], HIGHLIGHT_COLORS[DiffType.ADDED])
        
        # Removed lines - 删除
        self._draw_stat_box(title_page, 50 + (box_width + 20) * 2, box_y, box_width, box_height,
                           "删除", stats["removed"], HIGHLIGHT_COLORS[DiffType.REMOVED])
        
        # Modified lines - 修改
        self._draw_stat_box(title_page, 50 + (box_width + 20) * 3, box_y, box_width, box_height,
                           "修改", stats["modified"], HIGHLIGHT_COLORS[DiffType.MODIFIED])
        
        # Legend - 图例
        y = box_y + box_height + 60
        title_page.insert_text((50, y), "图例:", fontsize=14, fontname="china-s")
        y += 25
        
        legend_items = [
            (HIGHLIGHT_COLORS[DiffType.ADDED], "绿色高亮: 文件 B 中新增的内容"),
            (HIGHLIGHT_COLORS[DiffType.REMOVED], "红色高亮: 文件 A 中删除的内容"),
            (HIGHLIGHT_COLORS[DiffType.MODIFIED], "黄色高亮: 两个文件间修改的内容"),
        ]
        
        for color, text in legend_items:
            # Draw color box
            rect = fitz.Rect(70, y - 10, 90, y + 5)
            shape = title_page.new_shape()
            shape.draw_rect(rect)
            shape.finish(color=color, fill=color, fill_opacity=0.35)
            shape.commit()
            title_page.draw_rect(rect, color=(0.5, 0.5, 0.5), width=0.5)
            # Draw text
            title_page.insert_text((100, y), text, fontsize=11, fontname="china-s", color=(0.3, 0.3, 0.3))
            y += 25
        
        # Summary - 总结
        y += 30
        if self.comparison.has_differences:
            summary = f"共发现差异: {stats['added'] + stats['removed'] + stats['modified']} 行"
            title_page.insert_text((50, y), summary, fontsize=12, fontname="china-s", color=(0.6, 0.2, 0.2))
        else:
            title_page.insert_text((50, y), "未发现差异 - 两个文件内容相同",
                                  fontsize=12, fontname="china-s", color=(0.2, 0.6, 0.2))
    
    def _draw_stat_box(self, page: fitz.Page, x: float, y: float,
                       width: float, height: float, label: str,
                       value: int, color: Tuple[float, float, float]):
        """Draw a statistics box.
        
        Args:
            page: Page to draw on.
            x, y: Top-left corner.
            width, height: Box dimensions.
            label: Label text.
            value: Numeric value.
            color: Fill color (RGB tuple).
        """
        rect = fitz.Rect(x, y, x + width, y + height)
        # 使用半透明填充，与高亮效果一致
        shape = page.new_shape()
        shape.draw_rect(rect)
        shape.finish(color=color, fill=color, fill_opacity=0.35)
        shape.commit()
        page.draw_rect(rect, color=(0.5, 0.5, 0.5), width=1)
        
        # Label - 使用中文字体
        page.insert_text(
            (x + width / 2 - len(label) * 6, y + 25),
            label,
            fontsize=12,
            fontname="china-s",
            color=(0.3, 0.3, 0.3)
        )
        
        # Value
        page.insert_text(
            (x + width / 2 - len(str(value)) * 6, y + 48),
            str(value),
            fontsize=18,
            fontname="helv",
            color=(0.2, 0.2, 0.2)
        )


def render_comparison(content_a: PDFContent, content_b: PDFContent,
                      comparison: ComparisonResult, output_path: str | Path) -> Path:
    """Convenience function to render comparison to PDF.
    
    Args:
        content_a: Extracted content from file A.
        content_b: Extracted content from file B.
        comparison: ComparisonResult to render.
        output_path: Path for output PDF file.
        
    Returns:
        Path to the output PDF file.
    """
    output_path = Path(output_path)
    renderer = SideBySideRenderer(content_a, content_b, comparison, output_path)
    return renderer.render()
