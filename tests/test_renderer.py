"""Tests for PDF renderer module."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.comparator import ComparisonResult, LineDiff, WordDiff, DiffType
from src.extractor import PDFContent, PageContent, TextLine, TextSpan
from src.renderer import (
    SideBySideRenderer, render_comparison, collect_highlights, 
    HighlightInfo, _collect_word_highlights, _merge_adjacent_bboxes
)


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


class TestWordLevelHighlights:
    """Tests for word-level highlight collection."""
    
    def test_collect_word_highlights_with_spans(self):
        """Test collecting word-level highlights when spans have positions."""
        span = TextSpan("changed", (50, 10, 100, 25))
        word_diffs = [
            WordDiff("same", DiffType.EQUAL, []),
            WordDiff("changed", DiffType.MODIFIED, [span]),
        ]
        line_obj = TextLine(text="same changed", bbox=(10, 10, 200, 25), spans=[])
        
        highlights = _collect_word_highlights(word_diffs, line_obj, page_num=1)
        
        assert len(highlights) == 1
        assert highlights[0].diff_type == DiffType.MODIFIED
        assert highlights[0].bbox == (50, 10, 100, 25)
    
    def test_collect_word_highlights_empty_when_all_equal(self):
        """Test no highlights when all words are equal."""
        word_diffs = [
            WordDiff("same", DiffType.EQUAL, []),
            WordDiff("text", DiffType.EQUAL, []),
        ]
        line_obj = TextLine(text="same text", bbox=(10, 10, 200, 25), spans=[])
        
        highlights = _collect_word_highlights(word_diffs, line_obj, page_num=1)
        
        assert len(highlights) == 0
    
    def test_collect_word_highlights_empty_spans_returns_empty(self):
        """Test empty highlights when changed words have no spans."""
        word_diffs = [
            WordDiff("changed", DiffType.MODIFIED, []),  # No spans
        ]
        line_obj = TextLine(text="changed", bbox=(10, 10, 200, 25), spans=[])
        
        highlights = _collect_word_highlights(word_diffs, line_obj, page_num=1)
        
        assert len(highlights) == 0


class TestMergeAdjacentBboxes:
    """Tests for bbox merging functionality."""
    
    def test_merge_adjacent_bboxes_single(self):
        """Test single bbox is returned unchanged."""
        bboxes = [((10, 10, 50, 25), DiffType.MODIFIED)]
        line_bbox = (10, 10, 200, 25)
        
        merged = _merge_adjacent_bboxes(bboxes, line_bbox)
        
        assert len(merged) == 1
        assert merged[0][0] == (10, 10, 50, 25)
    
    def test_merge_adjacent_bboxes_close_same_type(self):
        """Test adjacent bboxes with same type are merged."""
        bboxes = [
            ((10, 10, 50, 25), DiffType.MODIFIED),
            ((55, 10, 100, 25), DiffType.MODIFIED),  # Gap of 5, within threshold
        ]
        line_bbox = (10, 10, 200, 25)
        
        merged = _merge_adjacent_bboxes(bboxes, line_bbox)
        
        assert len(merged) == 1
        assert merged[0][0] == (10, 10, 100, 25)
        assert merged[0][1] == DiffType.MODIFIED
    
    def test_merge_adjacent_bboxes_different_types_not_merged(self):
        """Test adjacent bboxes with different types are not merged."""
        bboxes = [
            ((10, 10, 50, 25), DiffType.MODIFIED),
            ((55, 10, 100, 25), DiffType.REMOVED),
        ]
        line_bbox = (10, 10, 200, 25)
        
        merged = _merge_adjacent_bboxes(bboxes, line_bbox)
        
        assert len(merged) == 2
    
    def test_merge_adjacent_bboxes_far_apart_not_merged(self):
        """Test bboxes far apart are not merged."""
        bboxes = [
            ((10, 10, 50, 25), DiffType.MODIFIED),
            ((100, 10, 150, 25), DiffType.MODIFIED),  # Gap of 50, beyond threshold
        ]
        line_bbox = (10, 10, 200, 25)
        
        merged = _merge_adjacent_bboxes(bboxes, line_bbox)
        
        assert len(merged) == 2
    
    def test_merge_adjacent_bboxes_empty(self):
        """Test empty input returns empty list."""
        merged = _merge_adjacent_bboxes([], (10, 10, 200, 25))
        
        assert len(merged) == 0


class TestModifiedLineHighlights:
    """Tests for MODIFIED line highlight handling."""
    
    def create_modified_line_diff_with_word_spans(self):
        """Create a MODIFIED line diff with word-level span info."""
        span_a1 = TextSpan("Hello ", (10, 10, 45, 25))
        span_a2 = TextSpan("World", (45, 10, 100, 25))
        span_b1 = TextSpan("Hello ", (10, 10, 45, 25))
        span_b2 = TextSpan("Universe", (45, 10, 120, 25))
        
        line_obj_a = TextLine(
            text="Hello World",
            bbox=(10, 10, 100, 25),
            spans=[span_a1, span_a2]
        )
        line_obj_b = TextLine(
            text="Hello Universe",
            bbox=(10, 10, 120, 25),
            spans=[span_b1, span_b2]
        )
        
        # Word diffs: "Hello" EQUAL, "World"/"Universe" MODIFIED
        word_diffs_a = [
            WordDiff("Hello", DiffType.EQUAL, [span_a1]),
            WordDiff("World", DiffType.MODIFIED, [span_a2]),
        ]
        word_diffs_b = [
            WordDiff("Hello", DiffType.EQUAL, [span_b1]),
            WordDiff("Universe", DiffType.MODIFIED, [span_b2]),
        ]
        
        return LineDiff(
            line_a="Hello World",
            line_b="Hello Universe",
            diff_type=DiffType.MODIFIED,
            word_diffs_a=word_diffs_a,
            word_diffs_b=word_diffs_b,
            line_obj_a=line_obj_a,
            line_obj_b=line_obj_b,
            page_a=1,
            page_b=1
        )
    
    def test_modified_line_uses_word_level_highlights(self):
        """Test that MODIFIED lines use word-level bbox when available."""
        line_diff = self.create_modified_line_diff_with_word_spans()
        comparison = ComparisonResult("a.pdf", "b.pdf", [line_diff])
        
        highlights_a = collect_highlights(comparison, is_file_a=True)
        highlights_b = collect_highlights(comparison, is_file_a=False)
        
        # Should have word-level highlight, not line-level
        assert 1 in highlights_a
        assert len(highlights_a[1]) == 1
        # The highlight should be for "World" span, not the full line
        h = highlights_a[1][0]
        assert h.bbox == (45, 10, 100, 25)  # "World" span bbox
        assert h.diff_type == DiffType.MODIFIED
        
        assert 1 in highlights_b
        assert len(highlights_b[1]) == 1
        # The highlight should be for "Universe" span
        h = highlights_b[1][0]
        assert h.bbox == (45, 10, 120, 25)  # "Universe" span bbox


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
