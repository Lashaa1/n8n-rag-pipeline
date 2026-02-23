#!/usr/bin/env python3
"""
Standalone text chunker — CLI + importable library.

Splits text files into overlapping chunks using recursive character splitting.
Compatible with the n8n Text Splitter node's output format.

Usage:
    python chunker.py --input document.txt --chunk-size 2000 --overlap 200
    python chunker.py --input document.txt --output chunks.json
    cat document.txt | python chunker.py --chunk-size 1000
"""

import argparse
import json
import sys
from pathlib import Path


def recursive_split(
    text: str,
    chunk_size: int = 2000,
    overlap: int = 200,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", " ", ""),
) -> list[dict]:
    """Split text into overlapping chunks using recursive separator strategy.

    Tries to split on semantically meaningful boundaries first (paragraphs,
    then sentences, then words), falling back to character splits only when
    necessary. This produces higher-quality chunks for RAG.

    Args:
        text: Input text to split.
        chunk_size: Maximum characters per chunk.
        overlap: Number of overlapping characters between consecutive chunks.
        separators: Separator hierarchy for recursive splitting.

    Returns:
        List of chunk dictionaries with text, size, and position metadata.
    """
    if not text or not text.strip():
        return []

    raw_chunks = _split_recursive(text, chunk_size, list(separators))
    merged = _merge_with_overlap(raw_chunks, chunk_size, overlap)

    return [
        {
            "chunk": chunk,
            "chunk_size": len(chunk),
            "start_index": i * max(1, chunk_size - overlap),
            "chunk_id": i,
        }
        for i, chunk in enumerate(merged)
        if chunk.strip()
    ]


def _split_recursive(text: str, chunk_size: int, separators: list[str]) -> list[str]:
    """Recursively split text using hierarchical separators."""
    if len(text) <= chunk_size:
        return [text]

    if not separators:
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]

    sep = separators[0]
    remaining = separators[1:]

    if sep == "":
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]

    parts = text.split(sep)
    result: list[str] = []
    current = ""

    for part in parts:
        candidate = f"{current}{sep}{part}" if current else part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                result.append(current)
            if len(part) > chunk_size:
                result.extend(_split_recursive(part, chunk_size, remaining))
                current = ""
            else:
                current = part

    if current:
        result.append(current)
    return result


def _merge_with_overlap(chunks: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Apply overlap between consecutive chunks."""
    if not chunks or overlap == 0:
        return chunks

    result: list[str] = []
    for i, chunk in enumerate(chunks):
        if i > 0 and overlap > 0:
            prev_tail = chunks[i - 1][-overlap:]
            chunk = prev_tail + chunk
            if len(chunk) > chunk_size:
                chunk = chunk[:chunk_size]
        result.append(chunk)
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Split text into overlapping chunks for RAG pipelines.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  python chunker.py --input doc.txt\n"
        "  python chunker.py --input doc.txt --chunk-size 1000 --overlap 100\n"
        "  python chunker.py --input doc.txt --output chunks.json\n"
        "  cat doc.txt | python chunker.py",
    )
    parser.add_argument("--input", "-i", type=str, help="Input text file (reads stdin if omitted)")
    parser.add_argument("--output", "-o", type=str, help="Output JSON file (prints to stdout if omitted)")
    parser.add_argument("--chunk-size", "-s", type=int, default=2000, help="Characters per chunk (default: 2000)")
    parser.add_argument("--overlap", type=int, default=200, help="Overlap between chunks (default: 200)")
    parser.add_argument("--format", choices=["json", "text"], default="json", help="Output format (default: json)")

    args = parser.parse_args()

    # Read input
    if args.input:
        text = Path(args.input).read_text(encoding="utf-8")
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        parser.error("Provide --input FILE or pipe text via stdin")

    # Process
    chunks = recursive_split(text, args.chunk_size, args.overlap)

    # Output
    if args.format == "json":
        output = {
            "total_chunks": len(chunks),
            "chunk_size": args.chunk_size,
            "overlap": args.overlap,
            "chunks": chunks,
        }
        result = json.dumps(output, ensure_ascii=False, indent=2)
    else:
        result = "\n---\n".join(c["chunk"] for c in chunks)

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
        print(f"✓ Wrote {len(chunks)} chunks to {args.output}")
    else:
        print(result)


if __name__ == "__main__":
    main()
