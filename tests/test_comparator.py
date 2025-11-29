"""Tests for text comparator module."""

import pytest

from src.comparator import (
    TextComparator, 
    ComparisonResult, 
    LineDiff, 
    WordDiff, 
    DiffType,
    compare_texts
)
from src.extractor import TextLine, TextSpan


class TestTextComparator:
    """Tests for TextComparator class."""
    
    def test_compare_identical_texts(self):
        """Test comparing identical texts returns no differences."""
        lines = ["Line 1", "Line 2", "Line 3"]
        
        result = compare_texts(lines, lines)
        
        assert not result.has_differences
        assert all(d.diff_type == DiffType.EQUAL for d in result.line_diffs)
    
    def test_compare_added_lines(self):
        """Test detecting added lines in file B."""
        lines_a = ["Line 1", "Line 2"]
        lines_b = ["Line 1", "Line 2", "Line 3"]
        
        result = compare_texts(lines_a, lines_b)
        
        assert result.has_differences
        added = [d for d in result.line_diffs if d.diff_type == DiffType.ADDED]
        assert len(added) == 1
        assert added[0].line_b == "Line 3"
    
    def test_compare_removed_lines(self):
        """Test detecting removed lines from file A."""
        lines_a = ["Line 1", "Line 2", "Line 3"]
        lines_b = ["Line 1", "Line 2"]
        
        result = compare_texts(lines_a, lines_b)
        
        assert result.has_differences
        removed = [d for d in result.line_diffs if d.diff_type == DiffType.REMOVED]
        assert len(removed) == 1
        assert removed[0].line_a == "Line 3"
    
    def test_compare_modified_lines(self):
        """Test detecting modified lines."""
        lines_a = ["Hello World"]
        lines_b = ["Hello Universe"]
        
        result = compare_texts(lines_a, lines_b)
        
        assert result.has_differences
        modified = [d for d in result.line_diffs if d.diff_type == DiffType.MODIFIED]
        assert len(modified) == 1
        assert modified[0].line_a == "Hello World"
        assert modified[0].line_b == "Hello Universe"
    
    def test_word_level_diff(self):
        """Test word-level differences in modified lines."""
        lines_a = ["The quick brown fox"]
        lines_b = ["The slow brown dog"]
        
        result = compare_texts(lines_a, lines_b)
        
        modified = [d for d in result.line_diffs if d.diff_type == DiffType.MODIFIED][0]
        
        # Check word diffs exist
        assert len(modified.word_diffs_a) > 0
        assert len(modified.word_diffs_b) > 0
        
        # Check that there are MODIFIED word diffs (character-level now)
        modified_words_a = [w for w in modified.word_diffs_a if w.diff_type == DiffType.MODIFIED]
        modified_words_b = [w for w in modified.word_diffs_b if w.diff_type == DiffType.MODIFIED]
        assert len(modified_words_a) > 0  # "quick" and "fox" should be modified
        assert len(modified_words_b) > 0  # "slow" and "dog" should be modified
        
        # Check EQUAL parts exist (common parts like "The" and "brown")
        equal_words_a = [w for w in modified.word_diffs_a if w.diff_type == DiffType.EQUAL]
        assert len(equal_words_a) > 0  # Should have some equal parts
    
    def test_empty_file_comparison(self):
        """Test comparing with empty files."""
        lines_a = []
        lines_b = ["New content"]
        
        result = compare_texts(lines_a, lines_b)
        
        assert result.has_differences
        assert len(result.line_diffs) == 1
        assert result.line_diffs[0].diff_type == DiffType.ADDED


class TestWordDiffWithSpans:
    """Tests for WordDiff with span position tracking."""
    
    def test_word_diff_with_spans_has_bbox(self):
        """Test WordDiff with spans computes correct bbox."""
        spans = [
            TextSpan("Hello", (10, 20, 50, 30)),
            TextSpan("World", (55, 20, 100, 30)),
        ]
        word_diff = WordDiff("HelloWorld", DiffType.MODIFIED, spans)
        
        bbox = word_diff.bbox
        assert bbox is not None
        assert bbox[0] == 10   # x0 min
        assert bbox[1] == 20   # y0 min
        assert bbox[2] == 100  # x1 max
        assert bbox[3] == 30   # y1 max
    
    def test_word_diff_without_spans_has_no_bbox(self):
        """Test WordDiff without spans returns None bbox."""
        word_diff = WordDiff("Hello", DiffType.EQUAL)
        
        assert word_diff.bbox is None
    
    def test_word_diff_spans_default_empty(self):
        """Test WordDiff spans default to empty list."""
        word_diff = WordDiff("Hello", DiffType.EQUAL)
        
        assert word_diff.spans == []
    
    def test_compare_words_with_line_objects_gets_spans(self):
        """Test _compare_words uses char_bboxes when line_obj provided."""
        # Create line objects with char_bboxes
        line_obj_a = TextLine(
            text="Hello World",
            bbox=(10, 20, 100, 30),
            spans=[],
            char_bboxes=[
                (10, 20, 18, 30),   # H
                (18, 20, 26, 30),   # e
                (26, 20, 34, 30),   # l
                (34, 20, 42, 30),   # l
                (42, 20, 50, 30),   # o
                (50, 20, 54, 30),   # (space)
                (54, 20, 62, 30),   # W
                (62, 20, 70, 30),   # o
                (70, 20, 78, 30),   # r
                (78, 20, 86, 30),   # l
                (86, 20, 100, 30),  # d
            ]
        )
        line_obj_b = TextLine(
            text="Hello Universe",
            bbox=(10, 20, 120, 30),
            spans=[],
            char_bboxes=[
                (10, 20, 18, 30),   # H
                (18, 20, 26, 30),   # e
                (26, 20, 34, 30),   # l
                (34, 20, 42, 30),   # l
                (42, 20, 50, 30),   # o
                (50, 20, 54, 30),   # (space)
                (54, 20, 62, 30),   # U
                (62, 20, 70, 30),   # n
                (70, 20, 78, 30),   # i
                (78, 20, 86, 30),   # v
                (86, 20, 94, 30),   # e
                (94, 20, 102, 30),  # r
                (102, 20, 110, 30), # s
                (110, 20, 120, 30), # e
            ]
        )
        
        comparator = TextComparator(
            ["Hello World"], ["Hello Universe"],
            line_objs_a=[line_obj_a],
            line_objs_b=[line_obj_b]
        )
        result = comparator.compare()
        
        modified = [d for d in result.line_diffs if d.diff_type == DiffType.MODIFIED][0]
        
        # Check that changed words have bbox info from char positions
        changed_a = [w for w in modified.word_diffs_a if w.diff_type == DiffType.MODIFIED]
        changed_b = [w for w in modified.word_diffs_b if w.diff_type == DiffType.MODIFIED]
        
        # Should have modified diffs
        assert len(changed_a) >= 1  # "World" was modified
        assert len(changed_b) >= 1  # "Universe" was modified
        
        # Check that bboxes are present (from char_bboxes)
        assert any(w.bbox is not None for w in changed_a)
        assert any(w.bbox is not None for w in changed_b)


class TestComparisonResult:
    """Tests for ComparisonResult class."""
    
    def test_stats_calculation(self):
        """Test statistics are calculated correctly."""
        line_diffs = [
            LineDiff("a", "a", DiffType.EQUAL),
            LineDiff("b", "c", DiffType.MODIFIED),
            LineDiff("d", None, DiffType.REMOVED),
            LineDiff(None, "e", DiffType.ADDED),
        ]
        
        result = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        stats = result.stats
        
        assert stats["equal"] == 1
        assert stats["modified"] == 1
        assert stats["removed"] == 1
        assert stats["added"] == 1
        assert stats["total"] == 4
    
    def test_has_differences_true(self):
        """Test has_differences returns True when there are differences."""
        line_diffs = [
            LineDiff("a", "a", DiffType.EQUAL),
            LineDiff(None, "b", DiffType.ADDED),
        ]
        
        result = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        assert result.has_differences is True
    
    def test_has_differences_false(self):
        """Test has_differences returns False when files are identical."""
        line_diffs = [
            LineDiff("a", "a", DiffType.EQUAL),
            LineDiff("b", "b", DiffType.EQUAL),
        ]
        
        result = ComparisonResult("a.pdf", "b.pdf", line_diffs)
        assert result.has_differences is False
