"""Vector store abstraction — uses FAISS locally or Pinecone in production."""
from __future__ import annotations

import os
import pickle
from pathlib import Path
from typing import List, Tuple

import faiss
import numpy as np
from loguru import logger
from sentence_transformers import SentenceTransformer

from core.config import settings

_model: SentenceTransformer | None = None
_index: faiss.IndexFlatIP | None = None
_metadata: list[dict] = []


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Loaded SentenceTransformer: all-MiniLM-L6-v2")
    return _model


def _get_index() -> faiss.IndexFlatIP:
    global _index, _metadata
    if _index is None:
        index_path = Path(settings.FAISS_INDEX_PATH)
        meta_path = index_path.with_suffix(".pkl")
        if index_path.exists():
            _index = faiss.read_index(str(index_path))
            with open(meta_path, "rb") as f:
                _metadata = pickle.load(f)
            logger.info(f"Loaded FAISS index with {_index.ntotal} vectors")
        else:
            _index = faiss.IndexFlatIP(settings.EMBEDDING_DIM)
            _metadata = []
            logger.info("Created new FAISS IndexFlatIP")
    return _index


def embed_text(text: str) -> np.ndarray:
    """Return a normalised embedding vector for the given text."""
    model = _get_model()
    vec = model.encode(text, normalize_embeddings=True)
    return vec.astype("float32")


def embed_batch(texts: List[str]) -> np.ndarray:
    model = _get_model()
    vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vecs.astype("float32")


def upsert(doc_id: str, text: str, meta: dict) -> None:
    """Add or update a document in the vector store."""
    idx = _get_index()
    vec = embed_text(text).reshape(1, -1)

    # Remove existing entry for this doc_id if present
    for i, m in enumerate(_metadata):
        if m.get("id") == doc_id:
            _metadata.pop(i)
            # FAISS IndexFlatIP doesn't support deletion; rebuild is needed at scale
            break

    idx.add(vec)
    _metadata.append({"id": doc_id, **meta})
    _save_index()


def search(query: str, top_k: int = 10) -> List[Tuple[dict, float]]:
    """Return (metadata, score) tuples for the closest vectors."""
    idx = _get_index()
    if idx.ntotal == 0:
        return []
    vec = embed_text(query).reshape(1, -1)
    scores, indices = idx.search(vec, min(top_k, idx.ntotal))
    results = []
    for score, i in zip(scores[0], indices[0]):
        if i == -1:
            continue
        results.append((_metadata[i], float(score)))
    return results


def cosine_similarity(text_a: str, text_b: str) -> float:
    """Fast cosine similarity between two texts (already normalised → dot product)."""
    va = embed_text(text_a)
    vb = embed_text(text_b)
    return float(np.dot(va, vb))


def _save_index() -> None:
    path = Path(settings.FAISS_INDEX_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(_get_index(), str(path))
    with open(path.with_suffix(".pkl"), "wb") as f:
        pickle.dump(_metadata, f)
