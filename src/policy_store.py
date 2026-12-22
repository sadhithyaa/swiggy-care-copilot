"""Lossless policy chunking and local MiniLM vector stores."""
import json
import re
from pathlib import Path

import numpy as np

from .data import RAW, PROCESSED
from .minilm import REVISION, encoder

HANDBOOK = RAW / "policies.md"
STORE = PROCESSED / "policy_sections.json"
FIXED = PROCESSED / "policy_fixed.json"
HEADER = re.compile(r"^## (P\d+) - ([^\r\n]+)", re.MULTILINE)
Chunk = dict[str, object]


def source() -> str:
    """Read without platform newline translation."""
    return HANDBOOK.read_bytes().decode("utf-8")


def section_chunks(text: str) -> list[Chunk]:
    """Keep each exact Markdown section, including its line endings."""
    headings = list(HEADER.finditer(text))
    ids = [h[1] for h in headings]
    if sorted(ids) != [f"P{i:02d}" for i in range(1, 13)]:
        raise ValueError("Expected each policy P01 through P12 exactly once")
    chunks = []
    for i, h in enumerate(headings):
        end = headings[i+1].start() if i+1 < len(headings) else len(text)
        if not text[h.end():end].strip():
            raise ValueError(f"Empty policy {h[1]}")
        chunks.append(dict(chunk_id=f"section-{h[1]}", policy_id=h[1], heading=h[2],
                           text=text[h.start():end], start=h.start(), end=end, strategy="section"))
    return chunks


def fixed_chunks(text: str) -> list[Chunk]:
    """Slice the entire handbook at 200-character offsets, with a short tail."""
    sections = section_chunks(text)
    chunks = []
    for start in range(0, len(text), 200):
        end = min(start + 200, len(text))
        overlaps = {s["policy_id"]: min(end, s["end"]) - max(start, s["start"])
                    for s in sections if start < s["end"] and end > s["start"]}
        primary = max(overlaps, key=overlaps.get) if overlaps else None
        heading = next((s["heading"] for s in sections if s["policy_id"] == primary), None)
        chunks.append(dict(chunk_id=f"fixed-{start:04d}", policy_id=primary, heading=heading,
                           text=text[start:end], start=start, end=end, overlap=overlaps,
                           strategy="fixed-200"))
    return chunks


def validate(vectors: np.ndarray, count: int) -> None:
    """Reject invalid dimensions, nonfinite numbers and unnormalized vectors."""
    if (vectors.shape != (count, 384) or not np.isfinite(vectors).all()
            or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)):
        raise ValueError("Invalid normalized MiniLM vectors")


def embed(texts: list[str]) -> np.ndarray:
    """Use the shared Part C CPU encoder with complete policy prose."""
    result = encoder().encode(texts, batch_size=16, device="cpu", show_progress_bar=False,
                              normalize_embeddings=True, convert_to_numpy=True)
    validate(result, len(texts))
    return result


def save_store(path: Path, chunks: list[Chunk]) -> None:
    """Persist a readable array of self-contained records."""
    vectors = embed([c["text"] for c in chunks])
    rows = [dict(c, revision=REVISION, embedding=v.tolist()) for c, v in zip(chunks, vectors)]
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def load_store(path: Path = STORE) -> list[Chunk]:
    """Reload without encoding. Reject stale or misattributed source records."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty policy index")
    expected = (section_chunks if rows[0]["strategy"] == "section" else fixed_chunks)(source())
    if len(rows) != len(expected) or any(
        row["revision"] != REVISION or any(row[k] != v for k, v in chunk.items())
        for row, chunk in zip(rows, expected)
    ):
        raise ValueError("Policy source or revision changed. Rebuild index.")
    validate(np.asarray([r["embedding"] for r in rows], dtype=float), len(rows))
    return rows


if __name__ == "__main__":
    for dest, chunker in [(STORE, section_chunks), (FIXED, fixed_chunks)]:
        save_store(dest, chunker(source()))
        print(dest.name, len(load_store(dest)))
