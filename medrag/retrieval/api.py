# -*- coding: utf-8 -*-
"""High-level retrieval API: one object that owns BM25, the dense matrix and the encoder."""
import json
from functools import cached_property

import numpy as np
from rank_bm25 import BM25Okapi

from medrag.config import path
from medrag.normalize import stem
from medrag.retrieval import search as core

DENSE_MODEL = "intfloat/multilingual-e5-small"


class Retriever:
    """Hybrid retriever over label passages.

    use_dense=False gives the lexical-only path, which needs no encoder download.
    """

    def __init__(self, use_dense: bool = True, rerank: bool = False, passages=None,
                 max_per_drug: int = 2):
        self.passages = passages or core.load_passages()
        self.use_dense = use_dense
        self.rerank = rerank
        self.max_per_drug = max_per_drug

    @cached_property
    def bm25(self):
        return BM25Okapi([stem(p["indexed"]).split() for p in self.passages])

    @cached_property
    def dense(self):
        if not self.use_dense:
            return None
        f = path("dense_v2.npy")
        return np.load(f)

    @cached_property
    def model(self):
        if not self.use_dense:
            return None
        from sentence_transformers import SentenceTransformer

        m = SentenceTransformer(DENSE_MODEL, device="cpu")
        m.max_seq_length = 256
        return m

    def search(self, query: str, top_k: int = 5):
        """Return [(passage, score)] with the drug/section the query names ranked first."""
        return core.search_v2(query, self.bm25, self.model, self.dense,
                              ps=self.passages, top_k=top_k, rerank=self.rerank,
                              max_per_drug_linked=self.max_per_drug)


def citation(p: dict) -> str:
    """Human-readable provenance for one passage: regulator, product, route, date, link."""
    return (f"{p.get('source_label', p.get('source', ''))} | product: {p.get('product', '')} | "
            f"{p.get('source_url', '')}")
