"""CPU encoder and classification head."""
import numpy as np
import torch
from torch import nn

from .minilm import encoder
from .text import clean_text


def embed(texts):
    light = [" ".join(clean_text(text)) for text in texts]
    matrix = encoder().encode(light, batch_size=32, device="cpu", normalize_embeddings=True,
                              convert_to_numpy=True, show_progress_bar=False)
    if matrix.shape != (len(light), 384) or not np.isfinite(matrix).all():
        raise ValueError("Unexpected MiniLM output")
    return matrix


def network():
    return nn.Sequential(nn.Linear(384, 128), nn.ReLU(), nn.Dropout(.25), nn.Linear(128, 6))


def fit_head(x, y):
    torch.manual_seed(42)
    model = network()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.002, weight_decay=.01)
    criterion = nn.CrossEntropyLoss()
    inputs = torch.from_numpy(x)
    targets = torch.as_tensor(y, dtype=torch.long)
    history = {}
    for epoch in range(1, 101):
        model.train()
        total = 0.
        for idx in torch.randperm(len(x)).split(32):
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(inputs[idx]), targets[idx])
            loss.backward()
            optimizer.step()
            total += loss.item() * len(idx)
        if epoch % 10 == 0:
            history[epoch] = total / len(x)
    return model.eval(), history
