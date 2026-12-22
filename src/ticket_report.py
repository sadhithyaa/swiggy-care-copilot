"""Replay held-out predictions and write the Part C report."""
import math

import numpy as np
import pandas as pd
import torch
from scipy.sparse import load_npz
from sklearn.metrics import classification_report, confusion_matrix

from .data import PROCESSED, ROOT
from .minilm import CACHE, DIGEST, REVISION
from .part_a import table
from .text import clean_text, preprocess, tfidf_manual
from .train_tickets import dataset, MODELS
from .triage import classify_ticket, deep_model, linear_model, selected


def report():
    torch.set_num_threads(2)
    tickets, labels, y, train, test = dataset()
    text = tickets.ticket_text
    docs = text.map(preprocess).tolist()
    examples = tickets.iloc[:5][["ticket_id", "ticket_text"]].copy()
    examples["Clean tokens"] = [" ".join(clean_text(s)) for s in text[:5]]
    examples["After stop words and stemming"] = [" ".join(doc) for doc in docs[:5]]
    pipe = linear_model()
    stats = []
    for name in ("bow", "tfidf"):
        x = load_npz(PROCESSED / f"ticket_{name}.npz")
        terms = pipe[0].get_feature_names_out()
        top = np.argsort(-np.asarray(x.sum(axis=0)).ravel())[:8]
        for split, m in [("training", x[train]), ("all", x)]:
            stats.append([name, split, str(m.shape), m.nnz, 100*(1-m.nnz/math.prod(m.shape)),
                          ", ".join(terms[top])])
    matrices = pd.DataFrame(stats, columns=["Type", "Rows", "Shape", "Nonzero", "Sparse %", "Top by full column sum"])
    terms = sorted(((w, tfidf_manual(docs, 0, w)) for w in set(docs[0])), key=lambda x: -x[1])[:5]
    term, score = terms[0]
    df = sum(term in d for d in docs)
    model, classes, loss = deep_model()
    emb = np.load(PROCESSED / "ticket_embeddings.npy")
    with torch.inference_mode():
        deep = model(torch.from_numpy(emb[test])).argmax(1).numpy()
    predictions = {"tfidf": labels.transform(pipe.predict(text.iloc[test])), "mlp": deep}
    summaries, sections, errors = [], [], []
    for name, pred in predictions.items():
        metrics = classification_report(y[test], pred, target_names=classes, output_dict=True)
        macro = metrics["macro avg"]
        path = MODELS / ("ticket_mlp_v1.pt" if name == "mlp" else "ticket_tfidf_v1.pkl")
        summaries.append([name, metrics["accuracy"], macro["precision"], macro["recall"],
                          macro["f1-score"], path.stat().st_size])
        detail = pd.DataFrame([metrics[c] for c in classes], index=classes)
        cm = pd.DataFrame(confusion_matrix(y[test], pred), index=classes, columns=classes)
        sections.extend([f"### {name}", table(detail.rename_axis("Category").reset_index()),
                         "Rows are true labels. Columns are predictions.",
                         table(cm.rename_axis("Actual").reset_index())])
        for idx, guess in zip(test, pred):
            if y[idx] != guess:
                errors.append([name, tickets.ticket_id[idx], tickets.category[idx], classes[guess], text[idx]])
    scores = pd.DataFrame(summaries, columns=["Model", "Accuracy", "Macro P", "Macro R", "Macro F1", "Bytes"])
    error_table = pd.DataFrame(errors, columns=["Model", "ID", "True", "Predicted", "Original ticket"])
    repeated = text.iloc[test].isin(text.iloc[train]).sum()
    normalized = text.map(lambda s: " ".join(preprocess(s)))
    overlap = normalized.iloc[test].isin(normalized.iloc[train]).sum()
    query = "my order has not arrived and it is late"
    result = classify_ticket(query)
    cache_bytes = sum(f.stat().st_size for f in CACHE.rglob("*") if f.is_file())
    output = f"""# Part C · Synthetic support ticket classification

## Data and split

{len(text)} tickets, {text.nunique()} distinct raw strings, six classes of 150.
A stratified 80/20 split (seed 42) gives 720 training and 180 test rows,
120 and 30 per category respectively. Both classifiers share these exact rows.
Only ticket text enters the estimators. Class indices follow the table order below.

## Processing

Lowercase and discard links, mentions, hashtags and ORD references. Extract English
letter runs, discarding numbers and punctuation. The lexical model removes
scikit-learn English stop words then uses NLTK English Snowball stemming.
This requires no corpus download. MiniLM keeps stop words and inflections.

{table(examples)}

Delayed becomes delay, connecting tense variants. Charged becomes charg, matching
charging but losing dictionary spelling. Delivered becomes deliv, combining verb
forms while leaving the related noun delivery distinct. Stop word removal can
discard negation. The encoder retains words such as not.

## Document-term matrices

Both sparse matrices use the same {len(pipe[0].vocabulary_)} unigrams fitted on the 720 training
rows. All-row exports preserve raw CSV order. Sparsity is the percentage of zero cells.

{table(matrices)}

### Manual calculation for {tickets.ticket_id[0]}

Use all 900 processed documents for this illustration only. For {term},
TF = {docs[0].count(term)}/{len(docs[0])}, IDF = ln({len(docs)}/{df}) = {math.log(len(docs)/df):.6f}.
The product is {score:.6f}. These are the five highest scores.

{table(pd.DataFrame(terms, columns=["Stem", "TF × IDF"]))}

The trained vectorizer instead uses raw counts, smoothed IDF
(1 + ln((1+N)/(1+df))) and L2 normalization on the training vocabulary.

## Training

- TF-IDF with multinomial Logistic Regression, lbfgs, L2, C=1, seed 42 and up to 1,000 iterations.
- Frozen [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/{REVISION})
  from revision {REVISION}. Run `python -m src.minilm` once to cache official files
  in models/minilm. Weight SHA-256 is `{DIGEST}`. Inference uses local files only.
  Mean pooling, normalized float32 output, batch size 32 on CPU, shape {emb.shape}.
- PyTorch Linear 384 → 128, ReLU, dropout 0.25, Linear 128 → 6.
  CrossEntropyLoss on raw logits and integer targets. AdamW with learning rate
  0.002 and weight decay 0.01, batch size 32, shuffled training rows, seed 42,
  two CPU threads, 100 epochs. Dropout is disabled at evaluation. Loss below is
  the sample-weighted training epoch mean.

{table(pd.DataFrame(loss.items(), columns=["Epoch", "Loss"]))}

## Held-out results

{table(scores)}

{chr(10).join(chr(10)+s for s in sections)}

## Error analysis

{table(error_table)}

The table shows all model errors, including shared errors. Likely explanations
are hypotheses based on wording, not proven causal mechanisms.

- T0514 describes a missing refund without using the word refund. A direct app crash complaint competes with it.
- T0646 leads with stale food but the longer second clause explicitly asks about a promised refund.
- T0091 uses stuck for delivery tracking, then describes two specific screen failures.
- T0756 starts with an address update problem. Wallet and missing money strongly signal payment failure.
- T0596 mentions cancellation and money indirectly, followed by the precise terms wrong item. The unigram classifier cannot model clause order.

## Selection and limits

Selected **{selected()}** by higher held-out macro F1. The lexical baseline exceeds 0.85
and is cheaper to deploy. The neural checkpoint also needs {cache_bytes:,} bytes of
encoder files and a transformer forward pass. Both inference paths cache models.
The required query “{query}” returned {result['category']} with softmax confidence
{result['confidence']:.6f}. Inputs without meaningful tokens raise ValueError.
Scores below 0.60 prompt review. This is an uncalibrated heuristic. Multiple
complaints should allow manual rerouting even at high confidence.

{repeated} of 180 test tickets exactly match a training message and {overlap}
match after lexical preprocessing. Synthetic template reuse and selecting on this
holdout can inflate expected performance. Validate on unseen template families,
multilingual requests and a separate test set before operational use.
"""
    (ROOT / "docs/text_report.md").write_text(output, encoding="utf-8", newline="\n")
    print(scores.to_string(index=False), result, repeated, overlap)


if __name__ == "__main__":
    report()
