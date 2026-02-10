"""
Hybrid Search Engine — BM25 + FAISS with Reciprocal Rank Fusion
================================================================
Combines sparse (BM25) and dense (FAISS) retrieval for robust search
over sales data text chunks.

Architecture:
  Query → [BM25 Scoring] → top-K sparse results
  Query → [Embedding → FAISS ANN] → top-K dense results
  → Reciprocal Rank Fusion → merged ranked results
"""

import logging
import re
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


class HybridSearchEngine:
    """
    Hybrid BM25 + FAISS search engine.

    - BM25 captures exact keyword matches and statistical term relevance.
    - FAISS captures semantic similarity via dense embeddings.
    - RRF merges both rankings into a single, robust ranked list.
    """

    def __init__(self, embedding_model_name: str = "all-MiniLM-L6-v2"):
        self.embedding_model_name = embedding_model_name
        self._embedder = None
        self._bm25 = None
        self._faiss_index = None
        self._chunks: list[str] = []
        self._chunk_embeddings: Optional[np.ndarray] = None
        self._is_built = False

    # ------------------------------------------------------------------
    # Lazy loading of heavy models
    # ------------------------------------------------------------------

    def _get_embedder(self):
        if self._embedder is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._embedder = SentenceTransformer(self.embedding_model_name)
                logger.info(f"Loaded embedding model: {self.embedding_model_name}")
            except ImportError:
                logger.warning(
                    "sentence-transformers not installed. "
                    "Install with: pip install sentence-transformers"
                )
                raise
        return self._embedder

    # ------------------------------------------------------------------
    # Index building
    # ------------------------------------------------------------------

    def build_index(self, chunks: list[str]) -> None:
        """
        Build both BM25 and FAISS indices from text chunks.

        Args:
            chunks: List of text documents to index.
        """
        if not chunks:
            logger.warning("No chunks to index")
            return

        self._chunks = chunks
        logger.info(f"Building hybrid index over {len(chunks)} chunks...")

        # --- BM25 index ---
        self._build_bm25(chunks)

        # --- FAISS index ---
        self._build_faiss(chunks)

        self._is_built = True
        logger.info("Hybrid index built successfully")

    def _build_bm25(self, chunks: list[str]) -> None:
        """Build BM25 index from tokenized chunks."""
        from rank_bm25 import BM25Okapi

        tokenized = [self._tokenize(doc) for doc in chunks]
        self._bm25 = BM25Okapi(tokenized)
        logger.info(f"BM25 index built: {len(tokenized)} documents")

    def _build_faiss(self, chunks: list[str]) -> None:
        """Build FAISS index from chunk embeddings."""
        import faiss

        embedder = self._get_embedder()

        # Encode all chunks
        self._chunk_embeddings = embedder.encode(
            chunks,
            show_progress_bar=True,
            batch_size=64,
            normalize_embeddings=True,
        )

        # Build L2 index (with normalized vectors, L2 ≈ cosine)
        dim = self._chunk_embeddings.shape[1]
        self._faiss_index = faiss.IndexFlatIP(dim)  # Inner Product for cosine sim
        self._faiss_index.add(self._chunk_embeddings.astype(np.float32))

        logger.info(
            f"FAISS index built: {self._faiss_index.ntotal} vectors, dim={dim}"
        )

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        top_k: int = 10,
        bm25_weight: float = 0.4,
        faiss_weight: float = 0.6,
        rrf_k: int = 60,
    ) -> list[dict]:
        """
        Perform hybrid search with Reciprocal Rank Fusion.

        Args:
            query: Search query string.
            top_k: Number of results to return.
            bm25_weight: Weight for BM25 scores in RRF.
            faiss_weight: Weight for FAISS scores in RRF.
            rrf_k: RRF constant (higher = smoother blending).

        Returns:
            List of dicts with keys: chunk, score, bm25_rank, faiss_rank.
        """
        if not self._is_built:
            logger.warning("Index not built yet")
            return []

        n_results = min(top_k * 3, len(self._chunks))  # Fetch more for fusion

        # --- BM25 search ---
        bm25_results = self._search_bm25(query, n_results)

        # --- FAISS search ---
        faiss_results = self._search_faiss(query, n_results)

        # --- Reciprocal Rank Fusion ---
        fused = self._reciprocal_rank_fusion(
            bm25_results, faiss_results,
            bm25_weight=bm25_weight,
            faiss_weight=faiss_weight,
            k=rrf_k,
        )

        # Return top-k
        results = []
        for idx, score in fused[:top_k]:
            results.append({
                "chunk": self._chunks[idx],
                "score": round(score, 4),
                "index": idx,
                "bm25_rank": next(
                    (r for r, (i, _) in enumerate(bm25_results) if i == idx), -1
                ),
                "faiss_rank": next(
                    (r for r, (i, _) in enumerate(faiss_results) if i == idx), -1
                ),
            })

        return results

    def _search_bm25(self, query: str, top_k: int) -> list[tuple[int, float]]:
        """Search BM25 index, return (chunk_index, score) pairs."""
        tokens = self._tokenize(query)
        scores = self._bm25.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [(int(i), float(scores[i])) for i in top_indices if scores[i] > 0]

    def _search_faiss(self, query: str, top_k: int) -> list[tuple[int, float]]:
        """Search FAISS index, return (chunk_index, score) pairs."""
        embedder = self._get_embedder()
        query_vec = embedder.encode(
            [query], normalize_embeddings=True
        ).astype(np.float32)

        scores, indices = self._faiss_index.search(query_vec, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:
                results.append((int(idx), float(score)))
        return results

    def _reciprocal_rank_fusion(
        self,
        bm25_results: list[tuple[int, float]],
        faiss_results: list[tuple[int, float]],
        bm25_weight: float = 0.4,
        faiss_weight: float = 0.6,
        k: int = 60,
    ) -> list[tuple[int, float]]:
        """
        Combine BM25 and FAISS rankings using weighted Reciprocal Rank Fusion.

        RRF score for document d:
            score(d) = w_bm25 / (k + rank_bm25(d)) + w_faiss / (k + rank_faiss(d))
        """
        scores: dict[int, float] = {}

        # BM25 contribution
        for rank, (idx, _) in enumerate(bm25_results):
            scores[idx] = scores.get(idx, 0.0) + bm25_weight / (k + rank + 1)

        # FAISS contribution
        for rank, (idx, _) in enumerate(faiss_results):
            scores[idx] = scores.get(idx, 0.0) + faiss_weight / (k + rank + 1)

        # Sort by fused score descending
        fused = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return fused

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """Simple whitespace + punctuation tokenizer."""
        text = text.lower()
        text = re.sub(r"[^\w\s]", " ", text)
        tokens = text.split()
        # Remove very short tokens
        return [t for t in tokens if len(t) > 1]

    @property
    def is_built(self) -> bool:
        return self._is_built

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)
