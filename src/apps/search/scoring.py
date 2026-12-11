import math


def rrf(rankings: list[list[int]], k: int) -> list[int]:
    """Reciprocal Rank Fusion: score = Σ 1 / (k + rank). Ball emas, faqat o'rin muhim."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda item: -scores[item])


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x)) if x >= 0 else math.exp(x) / (1 + math.exp(x))


def logit_percent(logit: float) -> int:
    """Reranker bahosi → foiz."""
    return round(100 * sigmoid(logit))


def cosine_percent(cosine: float) -> int:
    """Reranker o'chirilganda taxminiy foiz: e5 cosine qiymatlari 0.70–0.95 oralig'ida to'planadi."""
    return round(100 * min(max((cosine - 0.70) / 0.25, 0.0), 1.0))
