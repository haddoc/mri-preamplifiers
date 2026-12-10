#!/usr/bin/env python3
"""Extract text from a datasheet PDF, one '=== PAGE n ===' marker per page.

Usage: pdf_text.py <in.pdf> <out.txt>
"""

import sys

import pypdf


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    reader = pypdf.PdfReader(sys.argv[1])
    with open(sys.argv[2], "w") as out:
        for i, page in enumerate(reader.pages, start=1):
            out.write(f"=== PAGE {i} ===\n{page.extract_text() or ''}\n")
    print(f"{len(reader.pages)} pages -> {sys.argv[2]}")


if __name__ == "__main__":
    main()
