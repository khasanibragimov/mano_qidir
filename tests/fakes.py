"""Og'ir ML modellar o'rniga tez va barqaror soxta modellar."""

import zlib

import numpy as np

from apps.documents.services.normalize import tokenize

# Sinonimlar bitta o'lchamga tushadi: "ma'noviy yaqinlik"ni taqlid qiladi
SYNONYMS = {"maosh": "ish", "maoshni": "ish", "haqi": "ish"}


def encode(texts):
    matrix = np.zeros((len(texts), 256), dtype=np.float32)
    for row, text in enumerate(texts):
        for token in tokenize(text):
            matrix[row, zlib.crc32(SYNONYMS.get(token, token).encode()) % 256] += 1
    return matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9)


def encode_passages(texts, on_progress=None):
    if on_progress:
        on_progress(len(texts), len(texts))
    return encode(texts)


def encode_query(text):
    return encode([text])[0]


def rerank_logits(query, passages):
    return (encode(passages) @ encode([query])[0]) * 10 - 5
