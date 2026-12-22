"""Regenerate the Part D Markdown evidence from the local stores."""
from .data import ROOT
from .minilm import REVISION
from .policy_cases import LOCAL_OUT_OF_SCOPE
from .policy_store import FIXED, load_store, source
from .rag import MIN_SCORE, REFUSAL, answer
from .rag_eval import cosine_check, evaluate, hits

METHODS = ["section", "fixed", "keyword"]


def report() -> str:
    """Render top scores, all answer texts, refusals and actual wrong citations."""
    sections, fixed = load_store(), load_store(FIXED)
    pairs, error = cosine_check(sections)
    results = evaluate()
    outside = [(q, answer(q)) for q in LOCAL_OUT_OF_SCOPE]
    refused = [r["expected"] for r in results if r["response"]["answer"] == REFUSAL]
    correct = sum(r["response"]["citation"] == r["expected"] for r in results)
    n = len(results)
    lines = [f"""# Part D · Grounded policy answers

## Objective and architecture

Find relevant sections of the synthetic Care Policy Handbook and show a verifiable
source. The path is local CPU embedding → cosine ranking → common threshold →
structured prompt → deterministic Python extractive mock. No generative model,
paid service or API key participates. Expected IDs exist only in evaluation.

## Source and indexing

The original Markdown has {len(source()):,} characters including CRLF line endings.
The section parser excludes the handbook title and keeps each complete heading,
body and trailing whitespace. It validates exactly one of each ID P01–P12.
There are {len(sections)} section chunks and {len(fixed)} fixed chunks. The latter
cover the entire source without overlap in blocks of 200 characters, ending in
{len(fixed[-1]['text'])} characters. Zero-based offsets exclude the end.
Examples of exact word splits follow. The slash marks a boundary, not source text.
"""]
    for row in fixed[1:]:
        i = row["start"]
        text = source()
        if text[i-1].isalpha() and text[i].isalpha():
            lines.append(f"- Offset {i} splits {text[:i].split()[-1]} / {text[i:].split()[0]}")
    lines.append(f"""
Fixed chunks record every overlapping policy and its character count.
The primary ID owns the most characters, with earlier sections winning ties.
Hit@3 considers three chunks, without deduplicating repeated IDs. A partial
passage can therefore receive credit even when it lacks the answer.

## Vectors and persistence

The Part C cached all-MiniLM-L6-v2 revision `{REVISION}` runs on CPU.
Complete Markdown passages and unstemmed questions are encoded directly.
Batch size is 16. Validated finite unit vectors have dimensions
{len(sections)} × {len(sections[0]['embedding'])} and {len(fixed)} × {len(fixed[0]['embedding'])}.
data/processed/policy_sections.json and policy_fixed.json store readable
numeric arrays alongside chunk ID, policy ID, title, source text, offsets,
revision and strategy. Loading checks source alignment, revision, dimensions
and norms without re-encoding. Refresh with `python -m src.policy_store`
after a handbook change. Retrieval returns text and scores without vector payloads.

Custom cosine divides the dot product by both Euclidean lengths, using
rescaling for numerical stability. A zero vector scores zero. Across all
{pairs} unique section pairs the maximum absolute deviation from scikit-learn's
cosine_similarity was {error:.6e}, within 1e-6.

## Assignment evaluation · {n} original questions

The baseline uses Jaccard similarity on distinct lowercase English words after
stop-word removal. It uses complete sections. Rankings break ties in source order,
including zero-overlap ties. Jaccard and cosine scores have different meanings.
Hit@k counts questions whose expected ID appears in the first k results.

| Method | Hit@1 | Hit@3 |
|---|---:|---:|""")
    for method in METHODS:
        counts = [hits(results, method, k) for k in (1, 3)]
        lines.append("| " + method + " | " + " | ".join(f"{c}/{n} ({c/n:.2%})" for c in counts) + " |")
    lines.append("""
Top IDs and scores before thresholding. The final column describes the section mock.

| Question | Expected | Section | Fixed | Keyword | Outcome |
|---|---|---|---|---|---|""")
    for row in results:
        cells = [f"{row[m][0]['policy_id']} {row[m][0]['score']:.6f}" for m in METHODS]
        tag = row["response"]["citation"]
        outcome = "refused" if not tag else "correct ID" if tag == row["expected"] else "wrong policy"
        lines.append("| " + " | ".join([row["query"], row["expected"], *cells, outcome]) + " |")
    lines.append(f"""
## Common threshold and refusals

Use section rank one for answers. MIN_SCORE = {MIN_SCORE:.2f} was chosen after
examining this small evaluation set. The minimum in-scope score was
{min(r['response']['score'] for r in results):.6f} and maximum local negative score
was {max(a['score'] for _, a in outside):.6f}. Scores at the cutoff are accepted.
In-scope refusals were {len(refused)}/{n} ({', '.join(refused) or 'none'}).
Correct citations were {correct}/{n}. Passing the cutoff cannot establish relevance.

## Local out-of-scope evaluation cases

These three local probes are separate from the assignment questions.
{sum(a['answer'] == REFUSAL for _, a in outside)}/{len(outside)} returned the exact refusal.

| Local question | Nearest ID | Cosine | Actual output |
|---|---|---:|---|""")
    for query, result in outside:
        lines.append(f"| {query} | {result['evidence'][0]['policy_id']} | {result['score']:.6f} | {result['answer']} |")
    lines.append("""
## Failure analysis

- The wait question retrieved food quality first. The words food and hour also occur
  in that policy. Compensation came second. Arrival after an hour does not by itself
  establish minutes past the promised ETA.
- The unresolved issue question omitted ticket, escalation and senior executive.
  P12 missed all three top-three rankings. The section mock returned missing-item
  guidance. Both wrong answers quote authentic text that fails to address the issue.
- Fixed windows also missed the refund and cancellation questions at rank one.
  Boundary fragments mix topics or separate conditions and headings.
- The lexical baseline missed coupons versus promo codes and forgot versus missing.
  A zero-score tie happened to place P03 third for raita. Such hits are weak evidence.

## Prompt and exact mock outputs

The runtime template labels Goal, Context, Constraint, Format and Example.
[MEMORY] cannot supply policy evidence. Only the first qualifying section is
quoted after verifying the original ID and text. The examples below include failures.
""")
    for i, row in enumerate(results, 1):
        lines.append(f"**{i}. {row['query']}**\n\n> {row['response']['answer']}\n")
    lines.append("""## Retrieval versus fine-tuning

- Rebuilding an index updates policy knowledge without touching model weights.
- Fine-tuning typically requires revised examples and another optimization run.
- Retrieval exposes passages and stable IDs that reviewers can check.
- Fine-tuning alone gives no guarantee that a citation exists or is current.
- Extractive responses constrain invented provisions but can quote an irrelevant source.
- Fine-tuning may improve style and routing, with additional training and evaluation cost.
- A small CPU index is practical for frequent policy changes and simple audits.
- Retrieval adds query-time embedding work and needs ongoing ranking evaluation.

## Limitations and next steps

Only twelve positive and three unrelated negative cases were evaluated. These are
development results, not independent estimates. Try difficult near-domain negatives,
paraphrases and multilingual queries on a new split. Compare hybrid ranking and
reranking, and ask for clarification on ambiguous requests. No customer action
is taken by this simulation.
""")
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "docs/rag_report.md").write_text(report(), encoding="utf-8", newline="\n")
