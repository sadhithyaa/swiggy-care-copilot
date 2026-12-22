"""Local cosine retrieval and deterministic extractive mock. No generative model."""
import json
from functools import lru_cache
from pathlib import Path
from string import Template
from typing import Sequence

import numpy as np
from numpy.typing import ArrayLike

from .data import ROOT
from .policy_store import STORE, Chunk, embed, load_store, section_chunks, source

MIN_SCORE = .25
REFUSAL = "No policy found for this question."
TEMPLATE = ROOT / "prompts/system_prompt.md"


def cosine_sim(a: ArrayLike, b: ArrayLike) -> float:
    """Compute cosine for equal-length finite vectors, returning zero for zero norm."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or not x.size:
        raise ValueError("Expected nonempty vectors of matching length")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite vector")
    # Rescale to avoid overflow for unusually large inputs.
    left, right = np.max(np.abs(x)), np.max(np.abs(y))
    if left == 0 or right == 0:
        return 0.0
    x, y = x / left, y / right
    return float(np.clip((x @ y) / (np.linalg.norm(x) * np.linalg.norm(y)), -1, 1))


def _query(query: str) -> str:
    if not isinstance(query, str) or not any(ch.isalnum() for ch in query):
        raise ValueError("Provide a non-empty policy question")
    return query.strip()


@lru_cache(maxsize=64)
def _vector(query: str) -> np.ndarray:
    return embed([query])[0]


def retrieve(query: str, k: int = 3, store: Path | list[Chunk] = STORE) -> list[Chunk]:
    """Rank by cosine. Stable source order breaks ties. Offsets exclude end."""
    query = _query(query)
    rows = load_store(store) if isinstance(store, Path) else store
    if type(k) is not int or not 1 <= k <= len(rows):
        raise ValueError("k must be an integer between 1 and the number of chunks")
    vector = _vector(query)
    ranked = []
    for row in rows:
        result = {key: value for key, value in row.items() if key != "embedding"}
        result["score"] = cosine_sim(vector, row["embedding"])
        ranked.append(result)
    return sorted(ranked, key=lambda row: -row["score"])[:k]


def build_prompt(query: str, chunks: Sequence[Chunk], history: object = None) -> str:
    """Serialize untrusted text on separate JSON lines so it cannot create policy rows."""
    passages = []
    for chunk in chunks:
        row = {key: chunk.get(key) for key in ("policy_id", "text", "score")}
        passages.append("[POLICY] " + json.dumps(row, allow_nan=False))
    memory = "" if history is None else "[MEMORY] " + json.dumps(history)
    example = "<verified body> [<source ID>]"
    if chunks:
        first = chunks[0]
        for policy in section_chunks(source()):
            if first.get("policy_id") == policy["policy_id"] and first.get("text") == policy["text"]:
                body = policy["text"].partition("\n")[2].strip()
                example = f"{body} [{policy['policy_id']}]"
                break
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        context="\n".join(passages), question=json.dumps(_query(query)),
        memory=memory, threshold=MIN_SCORE, example=example)


def mock_llm(prompt: str) -> str:
    """Quote only a verified first section. Ignore subsequent chunks and memory."""
    if not isinstance(prompt, str):
        return REFUSAL
    _, sep, context = prompt.partition("\n# Context\n")
    if not sep or not context.startswith("[POLICY] ") or "\n[QUESTION] " not in context:
        return REFUSAL
    try:
        first = json.loads(context.partition("\n")[0][len("[POLICY] "):])
        score = first["score"]
        if type(score) not in (float, int) or not MIN_SCORE <= score <= 1:
            return REFUSAL
        for original in section_chunks(source()):
            if original["policy_id"] == first["policy_id"] and original["text"] == first["text"]:
                body = first["text"].partition("\n")[2].strip()
                return f"{body} [{first['policy_id']}]"
    except (KeyError, TypeError, ValueError):
        return REFUSAL
    return REFUSAL


def answer(query: str, history: object = None) -> dict:
    """Return extractive text, top-three evidence, top cosine and optional source ID."""
    rows = retrieve(query)
    best = rows[0]
    eligible = rows if best["score"] >= MIN_SCORE else []
    response = mock_llm(build_prompt(query, eligible, history))
    return dict(answer=response, evidence=rows, score=best["score"],
                citation=None if response == REFUSAL else best["policy_id"])
