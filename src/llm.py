"""Readiness checks for Part D's deterministic mock. No network or text generation."""
from .rag import REFUSAL, build_prompt, mock_llm, retrieve


def check_grounding() -> bool:
    """Exercise the local encoder, stored vectors, source verification and abstention."""
    query = "How long does a card refund take?"
    chunks = retrieve(query)
    reply = mock_llm(build_prompt(query, chunks))
    return (chunks[0]["policy_id"] == "P02" and reply.endswith("[P02]")
            and mock_llm(build_prompt(query, [])) == REFUSAL)
