"""Verify distributed data, saved models and the separately downloaded encoder."""
import json
from hashlib import sha256
from pathlib import Path

from .data import ROOT
from .minilm import CACHE, DIGEST

MANIFEST = ROOT / "docs/artifacts.sha256.json"


def digest(path: Path) -> str:
    """Keep raw bytes exact. Normalize Git-dependent line endings only in derived text."""
    data = path.read_bytes()
    if path.suffix in (".csv", ".json") and path.parent.name != "raw":
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def snapshot() -> dict[str, str]:
    files = [ROOT / "src/generate_data.py"]
    for directory in ("data/raw", "data/processed", "models"):
        files.extend(p for p in (ROOT / directory).iterdir() if p.is_file() and p.suffix != ".md")
    files.append(ROOT / "data/raw/policies.md")
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)}


def verify() -> None:
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))
    changed = [name for name, value in expected.items() if digest(ROOT / name) != value]
    if digest(CACHE / "model.safetensors") != DIGEST:
        changed.append("MiniLM weights")
    if changed:
        raise ValueError(f"Checksum mismatch: {changed}")
    print(f"Verified {len(expected)} repository artifacts and the cached MiniLM weights.")


if __name__ == "__main__":
    verify()
