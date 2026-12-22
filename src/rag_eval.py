"""Evaluate retrieval independently of generation with the supplied case labels."""
from itertools import combinations
import re

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

from .policy_cases import ASSIGNMENT, LOCAL_OUT_OF_SCOPE
from .policy_store import Chunk, FIXED, load_store
from .rag import answer, cosine_sim, retrieve


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower())) - ENGLISH_STOP_WORDS


def keyword(query: str, rows: list[Chunk]) -> list[Chunk]:
    """Jaccard overlap of unique English content words, ties in source order."""
    tokens = words(query)
    ranked = []
    for row in rows:
        terms = words(row["text"])
        score = len(tokens & terms) / len(tokens | terms)
        ranked.append(dict(policy_id=row["policy_id"], score=score))
    return sorted(ranked, key=lambda item: -item["score"])[:3]


def cosine_check(rows: list[Chunk]) -> tuple[int, float]:
    """All unordered section pairs, float64 for both implementations."""
    vectors = np.array([r["embedding"] for r in rows])
    reference = cosine_similarity(vectors)
    errors = [abs(cosine_sim(vectors[i], vectors[j]) - reference[i, j])
              for i, j in combinations(range(len(vectors)), 2)]
    return len(errors), float(max(errors))


def evaluate() -> list[dict]:
    """Return measured rankings without substituting expected IDs."""
    sections, fixed = load_store(), load_store(FIXED)
    results = []
    for query, expected in ASSIGNMENT:
        response = answer(query)
        results.append(dict(query=query, expected=expected, section=response["evidence"],
                            fixed=retrieve(query, store=fixed), keyword=keyword(query, sections),
                            response=response))
    return results


def hits(results: list[dict], method: str, k: int) -> int:
    return sum(r["expected"] in [c["policy_id"] for c in r[method][:k]] for r in results)


if __name__ == "__main__":
    results = evaluate()
    print(cosine_check(load_store()))
    for method in ["section", "fixed", "keyword"]:
        print(method, hits(results, method, 1), hits(results, method, 3))
        for row in results:
            print(row["expected"], [x["policy_id"] for x in row[method]],
                  round(row[method][0]["score"], 6))
    for q in LOCAL_OUT_OF_SCOPE:
        response = answer(q)
        print(q, response["score"], response["answer"])
