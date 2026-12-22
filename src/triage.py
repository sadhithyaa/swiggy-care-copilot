"""Local ticket inference. Only load trusted project artifacts."""
import json
from functools import lru_cache

import joblib

from .data import ROOT
from .text import clean_text, preprocess

MODELS = ROOT / "models"
REVIEW_BELOW = .60


@lru_cache(maxsize=1)
def selected():
    name = json.loads((MODELS / "ticket_selection.json").read_text())["selected"]
    if name not in {"tfidf", "mlp"}:
        raise ValueError("Unknown ticket classifier")
    return name


@lru_cache(maxsize=1)
def linear_model():
    return joblib.load(MODELS / "ticket_tfidf_v1.pkl")


@lru_cache(maxsize=1)
def deep_model():
    import torch
    from .minilm import REVISION
    from .ticket_model import network
    state = torch.load(MODELS / "ticket_mlp_v1.pt", map_location="cpu", weights_only=True)
    if state["revision"] != REVISION:
        raise ValueError("MiniLM revision mismatch")
    model = network()
    model.load_state_dict(state["weights"])
    return model.eval(), state["classes"], state["loss"]


def classify_ticket(text):
    if not clean_text(text) or not preprocess(text):
        raise ValueError("Provide a nonempty support message")
    if selected() == "tfidf":
        pipe = linear_model()
        probs = pipe.predict_proba([text])[0]
        classes = pipe.classes_
    else:
        import torch
        from .ticket_model import embed
        model, classes, _ = deep_model()
        with torch.inference_mode():
            probs = model(torch.from_numpy(embed([text]))).softmax(1)[0].numpy()
    idx = int(probs.argmax())
    confidence = float(probs[idx])
    return {"category": str(classes[idx]), "confidence": confidence,
            "human_review": confidence < REVIEW_BELOW}
