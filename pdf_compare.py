#!/usr/bin/env python3
"""PDF Compare - Compare two PDF files and generate a side-by-side comparison PDF.

Usage:
    python pdf_compare.py file_a.pdf file_b.pdf [-o output.pdf] [-v]

Example:
    python pdf_compare.py doc_v1.pdf doc_v2.pdf -o comparison.pdf -v
"""

import sys
from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
