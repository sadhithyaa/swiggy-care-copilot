"""Session-owned memory. Turn numbers identify exchanges, not message offsets."""
import re

from .policy_store import embed
from .rag import cosine_sim

MAX_CONTEXT_TOKENS = 150
ID_TOKEN = re.compile(r"\bORD[0-9]{6}\b(?!-\w)")
NAME = re.compile(r"\b(?i:my name is|i am|i'm)\s+([A-Z][a-z'-]+)\b")
CITY = re.compile(r"\b(?i:i am|i'm|my name is)(?:\s+[A-Z][a-z'-]+)?\s+(?i:from)\s+([A-Z][a-z'-]+(?: [A-Z][a-z'-]+)?)\b")


class Memory:
    """One in-process conversation. Only user text can provide facts or vectors."""

    def __init__(self) -> None:
        self.history: list[dict] = []
        self.facts: dict[str, str] = {}
        self.vectors: list[dict] = []
        self.order_blocked = False

    def get(self, key: str, default: object = None) -> object:
        """Look up an explicit fact or return the caller's default."""
        return self.facts.get(key, default)

    def add_user(self, text: str, *, extract_order: bool = True) -> None:
        """Append a user message. The agent confirms IDs separately after lookup."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty user message")
        vector = embed([text])[0]
        turn = dict(turn=len(self.vectors)+1, role="user", text=text)
        self.vectors.append(dict(**turn, embedding=vector))
        self.history.append(turn)
        for key, pattern in [("name", NAME), ("city", CITY)]:
            match = pattern.search(text)
            if match and match[1].lower() not in {"from", "waiting", "late", "sorry", "not", "very"}:
                self.facts[key] = match[1]
        ids = ID_TOKEN.findall(text)
        if extract_order and ids:
            self.facts["order_id"] = ids[-1]

    def add_assistant(self, text: str) -> None:
        """Keep the agent reply without indexing it as customer evidence."""
        self.history.append(dict(turn=len(self.vectors), role="assistant", text=text))

    def recall(self, query: str, k: int = 2) -> list[dict]:
        """Rank prior user turns only. Call before adding the incoming question."""
        if not isinstance(query, str) or not query.strip() or type(k) is not int or k < 1:
            raise ValueError("Expected text and positive k")
        if not self.vectors:
            return []
        q = embed([query])[0]
        ranked = [dict(turn=v["turn"], text=v["text"], score=cosine_sim(q, v["embedding"]))
                  for v in self.vectors]
        return sorted(ranked, key=lambda item: -item["score"])[:k]

    def history_for_prompt(self) -> list[dict]:
        """Newest contiguous complete messages, chronological, up to 150 text words."""
        recent, used = [], 0
        for message in reversed(self.history):
            size = len(message["text"].split())
            if used + size > MAX_CONTEXT_TOKENS:
                break
            recent.append(message.copy())
            used += size
        return recent[::-1]

    def context(self, recalled: list[dict]) -> dict:
        """Budget recalled text, explicit facts and recent text together."""
        facts = self.facts.copy()
        room = MAX_CONTEXT_TOKENS - sum(len(s.split()) for s in facts.values())
        extra, recent = [], []
        for row in recalled:
            size = len(row["text"].split())
            if size <= room:
                extra.append(row)
                room -= size
        used = {r["turn"] for r in extra}
        for row in reversed(self.history_for_prompt()):
            if row["role"] == "user" and row["turn"] in used:
                continue
            size = len(row["text"].split())
            if size > room:
                break
            recent.append(row)
            room -= size
        return dict(facts=facts, recalled=extra, recent=recent[::-1])
