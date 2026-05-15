"""Cluster posts by embedding similarity (HDBSCAN or KMeans)."""
from __future__ import annotations

from typing import List, Tuple

import numpy as np
from loguru import logger


def cluster_embeddings(
    embeddings: List[np.ndarray], *, min_cluster_size: int = 4
) -> List[int]:
    """Return cluster label per row. -1 means noise / outlier.

    Falls back to KMeans (sklearn) if hdbscan import fails.
    """
    if not embeddings:
        return []
    X = np.vstack(embeddings)
    try:
        import hdbscan
        clusterer = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, metric="euclidean")
        return clusterer.fit_predict(X).tolist()
    except Exception as e:
        logger.warning(f"HDBSCAN failed, falling back to KMeans: {e}")
        from sklearn.cluster import KMeans
        n = min(max(2, len(X) // max(min_cluster_size, 1)), 12)
        km = KMeans(n_clusters=n, n_init="auto", random_state=42).fit(X)
        return km.labels_.tolist()


def top_keywords_per_cluster(
    texts: List[str], labels: List[int], *, top_k: int = 5
) -> dict[int, List[str]]:
    """Quick TF-IDF top words per cluster (sklearn)."""
    from sklearn.feature_extraction.text import TfidfVectorizer

    grouped: dict[int, List[str]] = {}
    for t, lbl in zip(texts, labels):
        grouped.setdefault(lbl, []).append(t)

    out: dict[int, List[str]] = {}
    for lbl, docs in grouped.items():
        if lbl == -1 or len(docs) < 2:
            continue
        try:
            v = TfidfVectorizer(max_features=2000, stop_words="english", ngram_range=(1, 2))
            mat = v.fit_transform(docs)
            scores = mat.mean(axis=0).A1
            feats = np.array(v.get_feature_names_out())
            order = scores.argsort()[::-1][:top_k]
            out[lbl] = feats[order].tolist()
        except Exception:
            out[lbl] = []
    return out
