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
        
        # "The" and "brown" should be EQUAL
        equal_words_a = [w.text for w in modified.word_diffs_a if w.diff_type == DiffType.EQUAL]
        assert "The" in equal_words_a
        assert "brown" in equal_words_a
    
    def test_empty_file_comparison(self):
        """Test comparing with empty files."""
        lines_a = []
        lines_b = ["New content"]
        
        result = compare_texts(lines_a, lines_b)
        
        assert result.has_differences
        assert len(result.line_diffs) == 1
        assert result.line_diffs[0].diff_type == DiffType.ADDED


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
