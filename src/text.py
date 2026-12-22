"""Token and matrix utilities for Part C."""
import math
import re

from nltk.stem import SnowballStemmer
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS, TfidfVectorizer

STEM = SnowballStemmer("english")
NOISE = re.compile(r"(?:https?://|www\.)\S+|\b(?:order\s*)?#?ord\d+\b|[@#]\w+")


def clean_text(s):
    if not isinstance(s, str):
        raise ValueError("Expected ticket text")
    return re.findall(r"[a-z]+", NOISE.sub(" ", s.lower()))


def preprocess(s):
    return [STEM.stem(token) for token in clean_text(s) if token not in ENGLISH_STOP_WORDS]


def vectorizer(kind):
    factory = {"bow": CountVectorizer, "tfidf": TfidfVectorizer}[kind]
    return factory(tokenizer=preprocess, lowercase=False, token_pattern=None)


def tfidf_manual(corpus, doc_index, term):
    """Natural log, unsmoothed, for a single token in the processed vocabulary."""
    docs = [preprocess(s) if isinstance(s, str) else s for s in corpus]
    doc = docs[doc_index]
    if not doc or term not in doc:
        return 0.0
    df = sum(term in d for d in docs)
    return doc.count(term) / len(doc) * math.log(len(docs) / df)
