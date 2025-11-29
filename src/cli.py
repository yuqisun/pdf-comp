"""Command Line Interface Module.

Parse command line arguments and orchestrate PDF comparison.
"""

import argparse
import sys
from pathlib import Path

from .comparator import compare_texts
from .extractor import extract_pdf
from .renderer import render_comparison


def create_parser() -> argparse.ArgumentParser:
    """Create command line argument parser.
    
    Returns:
        ArgumentParser object.
    """
    parser = argparse.ArgumentParser(
        prog="pdf_compare",
        description="Compare two PDF files and generate a side-by-side comparison PDF.",
        epilog="Example: python pdf_compare.py doc_v1.pdf doc_v2.pdf -o comparison.pdf"
    )
    
    parser.add_argument(
        "file_a",
        type=str,
        help="First PDF file to compare"
    )
    
    parser.add_argument(
        "file_b",
        type=str,
        help="Second PDF file to compare"
    )
    
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="comparison_result.pdf",
        help="Output PDF file path (default: comparison_result.pdf)"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed progress information"
    )
    
    return parser


def validate_input_file(filepath: str) -> Path:
    """Validate input file exists and is a PDF.
    
    Args:
        filepath: Path to validate.
        
    Returns:
        Path object if valid.
        
    Raises:
        SystemExit: If file is invalid.
    """
    path = Path(filepath)
    
    if not path.exists():
        print(f"Error: File '{filepath}' not found", file=sys.stderr)
        sys.exit(1)
    
    if path.suffix.lower() != ".pdf":
        print(f"Error: File '{filepath}' is not a PDF file", file=sys.stderr)
        sys.exit(1)
    
    return path


def run_comparison(file_a: str, file_b: str, output: str, verbose: bool = False) -> int:
    """Run the PDF comparison.
    
    Args:
        file_a: Path to first PDF file.
        file_b: Path to second PDF file.
        output: Path for output PDF file.
        verbose: Whether to show verbose output.
        
    Returns:
        Exit code (0 for success, non-zero for error).
    """
    try:
        # Validate input files
        path_a = validate_input_file(file_a)
        path_b = validate_input_file(file_b)
        
        if verbose:
            print(f"Comparing: {path_a.name} vs {path_b.name}")
        
        # Step 1: Extract text from PDFs with position information
        if verbose:
            print("Extracting text from PDFs...")
        
        content_a = extract_pdf(path_a)
        content_b = extract_pdf(path_b)
        
        if verbose:
            print(f"  {path_a.name}: {content_a.page_count} pages, {len(content_a.all_lines)} lines")
            print(f"  {path_b.name}: {content_b.page_count} pages, {len(content_b.all_lines)} lines")
        
        # Step 2: Build page index for each line
        page_indices_a = []
        page_indices_b = []
        
        for page in content_a.pages:
            for _ in page.lines:
                page_indices_a.append(page.page_number)
        
        for page in content_b.pages:
            for _ in page.lines:
                page_indices_b.append(page.page_number)
        
        # Step 3: Compare texts with position information
        if verbose:
            print("Comparing texts...")
        
        comparison = compare_texts(
            content_a.all_line_texts,
            content_b.all_line_texts,
            content_a.filename,
            content_b.filename,
            line_objs_a=content_a.all_lines,
            line_objs_b=content_b.all_lines,
            page_indices_a=page_indices_a,
            page_indices_b=page_indices_b
        )
        
        stats = comparison.stats
        if verbose:
            print(f"  Found {stats['added']} added, {stats['removed']} removed, "
                  f"{stats['modified']} modified, {stats['equal']} equal lines")
        
        # Step 4: Generate output PDF with highlighted original pages
        if verbose:
            print(f"Generating comparison PDF: {output}")
        
        output_path = render_comparison(content_a, content_b, comparison, output)
        
        print(f"Comparison complete! Output saved to: {output_path}")
        
        if comparison.has_differences:
            print(f"Differences found: {stats['added']} added, {stats['removed']} removed, "
                  f"{stats['modified']} modified")
        else:
            print("No differences found - files are identical.")
        
        return 0
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 2


def main() -> int:
    """Main entry point for CLI.
    
    Returns:
        Exit code.
    """
    parser = create_parser()
    args = parser.parse_args()
    
    return run_comparison(args.file_a, args.file_b, args.output, args.verbose)


if __name__ == "__main__":
    sys.exit(main())
