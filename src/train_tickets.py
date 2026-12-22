"""Train both ticket classifiers on one reproducible split."""
import json

import joblib
import numpy as np
import torch
from scipy.sparse import save_npz
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from .data import PROCESSED, RAW, ROOT, read_tickets
from .minilm import REVISION
from .text import vectorizer
from .ticket_model import embed, fit_head

MODELS = ROOT / "models"


def dataset():
    t = read_tickets(RAW / "tickets.csv")
    labels = LabelEncoder().fit(t.category)
    y = labels.transform(t.category)
    train, test = train_test_split(np.arange(len(t)), random_state=42, stratify=y, test_size=.2)
    return t, labels, y, train, test


def train_models():
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    t, labels, y, train, test = dataset()
    texts = t.ticket_text
    pipe = Pipeline([("vectorizer", vectorizer("tfidf")),
                     ("classifier", LogisticRegression(max_iter=1000, random_state=42))])
    pipe.fit(texts.iloc[train], t.category.iloc[train])
    joblib.dump(pipe, MODELS / "ticket_tfidf_v1.pkl")
    bow = vectorizer("bow").fit(texts.iloc[train])
    assert np.array_equal(bow.get_feature_names_out(), pipe[0].get_feature_names_out())
    for name, vec in [("bow", bow), ("tfidf", pipe[0])]:
        save_npz(PROCESSED / f"ticket_{name}.npz", vec.transform(texts))
    print("Training vocabulary", len(bow.vocabulary_), flush=True)
    embeddings = embed(texts)
    print("Embeddings", embeddings.shape, flush=True)
    np.save(PROCESSED / "ticket_embeddings.npy", embeddings)
    model, loss = fit_head(embeddings[train], y[train])
    torch.save(dict(weights=model.state_dict(), classes=labels.classes_.tolist(), loss=loss,
                    revision=REVISION), MODELS / "ticket_mlp_v1.pt")
    with torch.inference_mode():
        deep = model(torch.from_numpy(embeddings[test])).argmax(1).numpy()
    linear = labels.transform(pipe.predict(texts.iloc[test]))
    scores = {name: float(f1_score(y[test], pred, average="macro"))
              for name, pred in [("tfidf", linear), ("mlp", deep)]}
    selection = {"selected": max(scores, key=scores.get), "macro_f1": scores}
    (MODELS / "ticket_selection.json").write_text(json.dumps(selection, indent=2) + "\n")
    print(selection, loss)
    for name, pred in [("tfidf", linear), ("mlp", deep)]:
        print(name)
        for idx, guess in zip(test[pred != y[test]][:10], pred[pred != y[test]][:10]):
            print(t.ticket_id[idx], t.category[idx], labels.classes_[guess], texts[idx])


if __name__ == "__main__":
    train_models()
