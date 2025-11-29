"""Text Difference Comparator Module.

Compare two texts and identify differences at line and word level,
with support for position-aware comparison.
"""

import difflib
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .extractor import TextLine


class DiffType(Enum):
    """Type of difference."""
    
    EQUAL = "equal"       # No change
    ADDED = "added"       # Added in file B
    REMOVED = "removed"   # Removed from file A
    MODIFIED = "modified" # Changed between A and B


@dataclass
class WordDiff:
    """Represents a word-level difference."""
    
    text: str
    diff_type: DiffType


@dataclass
class LineDiff:
    """Represents a line-level difference with optional position info."""
    
    line_a: Optional[str]  # Line text from file A (None if added)
    line_b: Optional[str]  # Line text from file B (None if removed)
    diff_type: DiffType
    word_diffs_a: List[WordDiff] = field(default_factory=list)
    word_diffs_b: List[WordDiff] = field(default_factory=list)
    # Position information from original PDF
    line_obj_a: Optional["TextLine"] = None  # Original TextLine object from file A
    line_obj_b: Optional["TextLine"] = None  # Original TextLine object from file B
    page_a: int = 0  # Page number in file A (1-based)
    page_b: int = 0  # Page number in file B (1-based)


@dataclass
class ComparisonResult:
    """Result of comparing two texts."""
    
    filename_a: str
    filename_b: str
    line_diffs: List[LineDiff]
    
    @property
    def has_differences(self) -> bool:
        """Check if there are any differences."""
        return any(d.diff_type != DiffType.EQUAL for d in self.line_diffs)
    
    @property
    def stats(self) -> dict:
        """Get statistics about the differences."""
        added = sum(1 for d in self.line_diffs if d.diff_type == DiffType.ADDED)
        removed = sum(1 for d in self.line_diffs if d.diff_type == DiffType.REMOVED)
        modified = sum(1 for d in self.line_diffs if d.diff_type == DiffType.MODIFIED)
        equal = sum(1 for d in self.line_diffs if d.diff_type == DiffType.EQUAL)
        
        return {
            "added": added,
            "removed": removed,
            "modified": modified,
            "equal": equal,
            "total": len(self.line_diffs)
        }
    
    def get_diffs_for_page_a(self, page_num: int) -> List[LineDiff]:
        """Get all diffs that affect a specific page in file A."""
        return [d for d in self.line_diffs 
                if d.page_a == page_num and d.diff_type in (DiffType.REMOVED, DiffType.MODIFIED)]
    
    def get_diffs_for_page_b(self, page_num: int) -> List[LineDiff]:
        """Get all diffs that affect a specific page in file B."""
        return [d for d in self.line_diffs 
                if d.page_b == page_num and d.diff_type in (DiffType.ADDED, DiffType.MODIFIED)]


class TextComparator:
    """Compare two texts and identify differences."""
    
    def __init__(self, lines_a: List[str], lines_b: List[str], 
                 filename_a: str = "File A", filename_b: str = "File B",
                 line_objs_a: Optional[List["TextLine"]] = None,
                 line_objs_b: Optional[List["TextLine"]] = None,
                 page_indices_a: Optional[List[int]] = None,
                 page_indices_b: Optional[List[int]] = None):
        """Initialize comparator with two lists of lines.
        
        Args:
            lines_a: Lines from file A.
            lines_b: Lines from file B.
            filename_a: Name of file A.
            filename_b: Name of file B.
            line_objs_a: Optional TextLine objects from file A (for position info).
            line_objs_b: Optional TextLine objects from file B (for position info).
            page_indices_a: Page number for each line in file A.
            page_indices_b: Page number for each line in file B.
        """
        self.lines_a = lines_a
        self.lines_b = lines_b
        self.filename_a = filename_a
        self.filename_b = filename_b
        self.line_objs_a = line_objs_a or []
        self.line_objs_b = line_objs_b or []
        self.page_indices_a = page_indices_a or []
        self.page_indices_b = page_indices_b or []
    
    def _get_line_obj_a(self, idx: int) -> Optional["TextLine"]:
        """Get TextLine object for file A at index."""
        if idx < len(self.line_objs_a):
            return self.line_objs_a[idx]
        return None
    
    def _get_line_obj_b(self, idx: int) -> Optional["TextLine"]:
        """Get TextLine object for file B at index."""
        if idx < len(self.line_objs_b):
            return self.line_objs_b[idx]
        return None
    
    def _get_page_a(self, idx: int) -> int:
        """Get page number for file A at index."""
        if idx < len(self.page_indices_a):
            return self.page_indices_a[idx]
        return 0
    
    def _get_page_b(self, idx: int) -> int:
        """Get page number for file B at index."""
        if idx < len(self.page_indices_b):
            return self.page_indices_b[idx]
        return 0
    
    def compare(self) -> ComparisonResult:
        """Compare the two texts and return differences.
        
        Returns:
            ComparisonResult containing all line differences.
        """
        line_diffs = []
        
        # Use SequenceMatcher for line-level comparison
        matcher = difflib.SequenceMatcher(None, self.lines_a, self.lines_b)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                # Lines are equal
                for i in range(i1, i2):
                    j = j1 + (i - i1)
                    line_diffs.append(LineDiff(
                        line_a=self.lines_a[i],
                        line_b=self.lines_b[j],
                        diff_type=DiffType.EQUAL,
                        line_obj_a=self._get_line_obj_a(i),
                        line_obj_b=self._get_line_obj_b(j),
                        page_a=self._get_page_a(i),
                        page_b=self._get_page_b(j)
                    ))
            
            elif tag == "replace":
                # Lines are modified - pair them up for side-by-side display
                lines_from_a = list(range(i1, i2))
                lines_from_b = list(range(j1, j2))
                
                # Pair up lines, with word-level diff for modified lines
                max_len = max(len(lines_from_a), len(lines_from_b))
                
                for idx in range(max_len):
                    idx_a = lines_from_a[idx] if idx < len(lines_from_a) else None
                    idx_b = lines_from_b[idx] if idx < len(lines_from_b) else None
                    
                    line_a = self.lines_a[idx_a] if idx_a is not None else None
                    line_b = self.lines_b[idx_b] if idx_b is not None else None
                    
                    if line_a and line_b:
                        # Both lines exist - this is a modification
                        word_diffs_a, word_diffs_b = self._compare_words(line_a, line_b)
                        line_diffs.append(LineDiff(
                            line_a=line_a,
                            line_b=line_b,
                            diff_type=DiffType.MODIFIED,
                            word_diffs_a=word_diffs_a,
                            word_diffs_b=word_diffs_b,
                            line_obj_a=self._get_line_obj_a(idx_a),
                            line_obj_b=self._get_line_obj_b(idx_b),
                            page_a=self._get_page_a(idx_a),
                            page_b=self._get_page_b(idx_b)
                        ))
                    elif line_a:
                        # Only A has this line - it was removed
                        line_diffs.append(LineDiff(
                            line_a=line_a,
                            line_b=None,
                            diff_type=DiffType.REMOVED,
                            word_diffs_a=[WordDiff(line_a, DiffType.REMOVED)],
                            line_obj_a=self._get_line_obj_a(idx_a),
                            page_a=self._get_page_a(idx_a)
                        ))
                    else:
                        # Only B has this line - it was added
                        line_diffs.append(LineDiff(
                            line_a=None,
                            line_b=line_b,
                            diff_type=DiffType.ADDED,
                            word_diffs_b=[WordDiff(line_b, DiffType.ADDED)],
                            line_obj_b=self._get_line_obj_b(idx_b),
                            page_b=self._get_page_b(idx_b)
                        ))
            
            elif tag == "delete":
                # Lines removed from A
                for i in range(i1, i2):
                    line_diffs.append(LineDiff(
                        line_a=self.lines_a[i],
                        line_b=None,
                        diff_type=DiffType.REMOVED,
                        word_diffs_a=[WordDiff(self.lines_a[i], DiffType.REMOVED)],
                        line_obj_a=self._get_line_obj_a(i),
                        page_a=self._get_page_a(i)
                    ))
            
            elif tag == "insert":
                # Lines added in B
                for j in range(j1, j2):
                    line_diffs.append(LineDiff(
                        line_a=None,
                        line_b=self.lines_b[j],
                        diff_type=DiffType.ADDED,
                        word_diffs_b=[WordDiff(self.lines_b[j], DiffType.ADDED)],
                        line_obj_b=self._get_line_obj_b(j),
                        page_b=self._get_page_b(j)
                    ))
        
        return ComparisonResult(
            filename_a=self.filename_a,
            filename_b=self.filename_b,
            line_diffs=line_diffs
        )
    
    def _compare_words(self, line_a: str, line_b: str) -> Tuple[List[WordDiff], List[WordDiff]]:
        """Compare two lines at word level.
        
        Args:
            line_a: Line from file A.
            line_b: Line from file B.
            
        Returns:
            Tuple of (word_diffs_a, word_diffs_b).
        """
        words_a = line_a.split()
        words_b = line_b.split()
        
        word_diffs_a = []
        word_diffs_b = []
        
        matcher = difflib.SequenceMatcher(None, words_a, words_b)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for i in range(i1, i2):
                    word_diffs_a.append(WordDiff(words_a[i], DiffType.EQUAL))
                for j in range(j1, j2):
                    word_diffs_b.append(WordDiff(words_b[j], DiffType.EQUAL))
            
            elif tag == "replace":
                for i in range(i1, i2):
                    word_diffs_a.append(WordDiff(words_a[i], DiffType.MODIFIED))
                for j in range(j1, j2):
                    word_diffs_b.append(WordDiff(words_b[j], DiffType.MODIFIED))
            
            elif tag == "delete":
                for i in range(i1, i2):
                    word_diffs_a.append(WordDiff(words_a[i], DiffType.REMOVED))
            
            elif tag == "insert":
                for j in range(j1, j2):
                    word_diffs_b.append(WordDiff(words_b[j], DiffType.ADDED))
        
        return word_diffs_a, word_diffs_b


def compare_texts(lines_a: List[str], lines_b: List[str],
                  filename_a: str = "File A", filename_b: str = "File B",
                  line_objs_a: Optional[List["TextLine"]] = None,
                  line_objs_b: Optional[List["TextLine"]] = None,
                  page_indices_a: Optional[List[int]] = None,
                  page_indices_b: Optional[List[int]] = None) -> ComparisonResult:
    """Convenience function to compare two texts.
    
    Args:
        lines_a: Lines from file A.
        lines_b: Lines from file B.
        filename_a: Name of file A.
        filename_b: Name of file B.
        line_objs_a: Optional TextLine objects from file A.
        line_objs_b: Optional TextLine objects from file B.
        page_indices_a: Page number for each line in file A.
        page_indices_b: Page number for each line in file B.
        
    Returns:
        ComparisonResult containing all differences.
    """
    comparator = TextComparator(
        lines_a, lines_b, filename_a, filename_b,
        line_objs_a, line_objs_b, page_indices_a, page_indices_b
    )
    return comparator.compare()
