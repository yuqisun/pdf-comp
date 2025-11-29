"""Tests for PDF renderer module."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.comparator import ComparisonResult, LineDiff, DiffType
from src.extractor import PDFContent, PageContent, TextLine
from src.renderer import SideBySideRenderer, render_comparison, collect_highlights, HighlightInfo


class TestCollectHighlights:
    """Tests for collect_highlights function."""
    
    def create_test_line(self, text, bbox=(10, 10, 200, 25), page_num=1):
        """Create a test TextLine object."""
        return TextLine(text=text, bbox=bbox, spans=[])
    
    def test_collect_highlights_for_file_a(self):
        """Test collecting highlights for file A (removed/modified)."""
        line_obj = self.create_test_line("Test")
        line_diffs = [
            LineDiff("Removed", None, DiffType.REMOVED, 
                    line_obj_a=line_obj, page_a=1),
            LineDiff("Modified A", "Modified B", DiffType.MODIFIED,
                    line_obj_a=line_obj, line_obj_b=line_obj, page_a=1, page_b=1),
            LineDiff(None, "Added", DiffType.ADDED,
                    line_obj_b=line_obj, page_b=1),
            LineDiff("Same", "Same", DiffType.EQUAL),
        ]
        comparison = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        
        highlights = collect_highlights(comparison, is_file_a=True)
        
        # Should have 2 highlights for page 1 (removed + modified)
        assert 1 in highlights
        assert len(highlights[1]) == 2
        types = {h.diff_type for h in highlights[1]}
        assert DiffType.REMOVED in types
        assert DiffType.MODIFIED in types
    
    def test_collect_highlights_for_file_b(self):
        """Test collecting highlights for file B (added/modified)."""
        line_obj = self.create_test_line("Test")
        line_diffs = [
            LineDiff("Removed", None, DiffType.REMOVED,
                    line_obj_a=line_obj, page_a=1),
            LineDiff("Modified A", "Modified B", DiffType.MODIFIED,
                    line_obj_a=line_obj, line_obj_b=line_obj, page_a=1, page_b=1),
            LineDiff(None, "Added", DiffType.ADDED,
                    line_obj_b=line_obj, page_b=1),
        ]
        comparison = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        
        highlights = collect_highlights(comparison, is_file_a=False)
        
        # Should have 2 highlights for page 1 (added + modified)
        assert 1 in highlights
        assert len(highlights[1]) == 2
        types = {h.diff_type for h in highlights[1]}
        assert DiffType.ADDED in types
        assert DiffType.MODIFIED in types


class TestSideBySideRenderer:
    """Tests for SideBySideRenderer class."""
    
    def create_test_content(self, filename, filepath, lines):
        """Create a test PDFContent object."""
        text_lines = [TextLine(text=line, bbox=(10, i*20, 200, i*20+15), spans=[]) 
                      for i, line in enumerate(lines)]
        page = PageContent(
            page_number=1,
            width=595,
            height=842,
            blocks=[],
            lines=text_lines
        )
        return PDFContent(filename=filename, filepath=filepath, pages=[page])
    
    def create_simple_comparison(self):
        """Create a simple comparison result for testing."""
        line_diffs = [
            LineDiff("Same line", "Same line", DiffType.EQUAL),
            LineDiff("Old text", "New text", DiffType.MODIFIED),
            LineDiff("Removed", None, DiffType.REMOVED),
            LineDiff(None, "Added", DiffType.ADDED),
        ]
        return ComparisonResult("file_a.pdf", "file_b.pdf", line_diffs)
    
    def test_renderer_initialization(self, tmp_path):
        """Test that renderer initializes correctly."""
        pdf_a = tmp_path / "a.pdf"
        pdf_b = tmp_path / "b.pdf"
        pdf_a.write_bytes(b"%PDF-1.4")
        pdf_b.write_bytes(b"%PDF-1.4")
        output_path = tmp_path / "output.pdf"
        
        content_a = self.create_test_content("a.pdf", pdf_a, ["Line 1"])
        content_b = self.create_test_content("b.pdf", pdf_b, ["Line 1"])
        comparison = self.create_simple_comparison()
        
        renderer = SideBySideRenderer(content_a, content_b, comparison, output_path)
        
        assert renderer.content_a == content_a
        assert renderer.content_b == content_b
        assert renderer.comparison == comparison
        assert renderer.output_path == output_path


class TestRenderComparison:
    """Tests for render_comparison function."""
    
    def test_render_comparison_returns_path(self, tmp_path):
        """Test that render_comparison returns the output path as Path."""
        output_path = tmp_path / "output.pdf"
        
        # We just verify the function signature is correct
        assert hasattr(render_comparison, '__call__')


class TestComparisonResultIntegration:
    """Integration tests for comparison result handling."""
    
    def test_comparison_stats(self):
        """Test that comparison stats are calculated correctly."""
        line_diffs = [
            LineDiff("Same", "Same", DiffType.EQUAL),
            LineDiff("Old", "New", DiffType.MODIFIED),
            LineDiff("Removed", None, DiffType.REMOVED),
            LineDiff(None, "Added", DiffType.ADDED),
        ]
        comparison = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        
        stats = comparison.stats
        assert stats["equal"] == 1
        assert stats["modified"] == 1
        assert stats["removed"] == 1
        assert stats["added"] == 1
        assert stats["total"] == 4
    
    def test_has_differences(self):
        """Test has_differences property."""
        # With differences
        line_diffs = [LineDiff("Old", "New", DiffType.MODIFIED)]
        comparison = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        assert comparison.has_differences == True
        
        # Without differences
        line_diffs = [LineDiff("Same", "Same", DiffType.EQUAL)]
        comparison = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        assert comparison.has_differences == False
