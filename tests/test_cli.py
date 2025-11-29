"""Tests for command line interface module."""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.cli import create_parser, validate_input_file, run_comparison, main


class TestCLIParser:
    """Tests for CLI argument parser."""
    
    def test_parser_requires_two_files(self):
        """Test that parser requires two file arguments."""
        parser = create_parser()
        
        with pytest.raises(SystemExit):
            parser.parse_args([])
        
        with pytest.raises(SystemExit):
            parser.parse_args(["file1.pdf"])
    
    def test_parser_accepts_two_files(self):
        """Test that parser accepts two file arguments."""
        parser = create_parser()
        args = parser.parse_args(["file1.pdf", "file2.pdf"])
        
        assert args.file_a == "file1.pdf"
        assert args.file_b == "file2.pdf"
    
    def test_parser_default_output(self):
        """Test default output filename."""
        parser = create_parser()
        args = parser.parse_args(["a.pdf", "b.pdf"])
        
        assert args.output == "comparison_result.pdf"
    
    def test_parser_custom_output(self):
        """Test custom output filename with -o flag."""
        parser = create_parser()
        args = parser.parse_args(["a.pdf", "b.pdf", "-o", "custom.pdf"])
        
        assert args.output == "custom.pdf"
    
    def test_parser_verbose_flag(self):
        """Test verbose flag."""
        parser = create_parser()
        
        args = parser.parse_args(["a.pdf", "b.pdf"])
        assert args.verbose is False
        
        args = parser.parse_args(["a.pdf", "b.pdf", "-v"])
        assert args.verbose is True


class TestValidateInputFile:
    """Tests for input file validation."""
    
    def test_validate_existing_pdf(self, tmp_path):
        """Test validating an existing PDF file."""
        pdf_file = tmp_path / "test.pdf"
        pdf_file.write_bytes(b"%PDF-1.4")
        
        result = validate_input_file(str(pdf_file))
        assert result == pdf_file
    
    def test_validate_nonexistent_file(self):
        """Test that nonexistent file causes exit."""
        with pytest.raises(SystemExit) as exc_info:
            validate_input_file("nonexistent.pdf")
        assert exc_info.value.code == 1
    
    def test_validate_non_pdf_file(self, tmp_path):
        """Test that non-PDF file causes exit."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("Hello")
        
        with pytest.raises(SystemExit) as exc_info:
            validate_input_file(str(txt_file))
        assert exc_info.value.code == 1


class TestRunComparison:
    """Tests for run_comparison function."""
    
    @patch("src.cli.extract_pdf")
    @patch("src.cli.compare_texts")
    @patch("src.cli.render_comparison")
    def test_run_comparison_success(self, mock_render, mock_compare, mock_extract, tmp_path):
        """Test successful comparison run."""
        # Setup
        pdf_a = tmp_path / "a.pdf"
        pdf_b = tmp_path / "b.pdf"
        pdf_a.write_bytes(b"%PDF-1.4")
        pdf_b.write_bytes(b"%PDF-1.4")
        
        mock_content = MagicMock()
        mock_content.pages = []
        mock_content.all_lines = ["line"]
        mock_content.filename = "test.pdf"
        mock_extract.return_value = mock_content
        
        mock_result = MagicMock()
        mock_result.has_differences = False
        mock_result.stats = {"added": 0, "removed": 0, "modified": 0, "equal": 1, "total": 1}
        mock_compare.return_value = mock_result
        
        mock_render.return_value = tmp_path / "output.pdf"
        
        # Run
        exit_code = run_comparison(str(pdf_a), str(pdf_b), str(tmp_path / "out.pdf"))
        
        assert exit_code == 0
    
    def test_run_comparison_file_not_found(self):
        """Test comparison with missing file."""
        with pytest.raises(SystemExit) as exc_info:
            run_comparison("missing.pdf", "also_missing.pdf", "out.pdf")
        assert exc_info.value.code == 1
