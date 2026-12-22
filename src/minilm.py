"""Verified local copy of the official sentence-transformers snapshot."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from time import sleep

REPO = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIGEST = "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
CACHE = Path(__file__).resolve().parents[1] / "models" / "minilm" / REVISION
FILES = ("model.safetensors", "config.json", "modules.json", "1_Pooling/config.json",
         "config_sentence_transformers.json", "sentence_bert_config.json",
         "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json", "vocab.txt")


def download():
    for name in FILES:
        path = CACHE / name
        if path.exists():
            if name == FILES[0] and sha256(path.read_bytes()).hexdigest() != DIGEST:
                raise ValueError("Invalid cached weights")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):
            try:
                url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}"
                with urlopen(url + ("?download=true" if attempt else ""), timeout=90) as response:
                    data = response.read()
                if name == FILES[0] and sha256(data).hexdigest() != DIGEST:
                    raise ValueError("MiniLM weight checksum mismatch")
                path.write_bytes(data)
                print(name, len(data), flush=True)
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(2)


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    if sha256((CACHE / FILES[0]).read_bytes()).hexdigest() != DIGEST:
        raise ValueError("MiniLM checksum mismatch")
    return SentenceTransformer(str(CACHE), device="cpu", local_files_only=True)


if __name__ == "__main__":
    download()
