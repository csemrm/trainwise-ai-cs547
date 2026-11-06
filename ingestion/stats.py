"""Dry run: extract + clean + chunk every PDF in corpus/raw and print statistics.
Usage: python -m ingestion.stats [raw_dir]"""
import sys
from pathlib import Path

from ingestion.chunk import chunk_pages
from ingestion.extract import clean_pages, extract_raw_pages


def main(raw_dir: str = "corpus/raw") -> None:
    total_pages = total_chunks = 0
    for pdf in sorted(Path(raw_dir).glob("*.pdf")):
        raw = extract_raw_pages(pdf)
        pages = clean_pages(raw)
        chunks = chunk_pages(pages, pdf.stem)
        tokens = [c.token_count for c in chunks]
        with_section = sum(1 for c in chunks if c.section_label)
        print(
            f"{pdf.name:58s} pdf_pages={len(raw):3d} kept={len(pages):3d} chunks={len(chunks):4d} "
            f"tok avg={sum(tokens) // max(len(tokens), 1):3d} max={max(tokens, default=0):3d} "
            f"section={with_section * 100 // max(len(chunks), 1):3d}%"
        )
        total_pages += len(raw)
        total_chunks += len(chunks)
    print(f"TOTAL pdf_pages={total_pages} chunks={total_chunks}")


if __name__ == "__main__":
    main(*sys.argv[1:])
