from src.retrieval.bm25 import BM25Retriever
from src.retrieval.tfidf import TFIDFRetriever


class HybridRetriever:
    def __init__(self, corpus_path=None, rrf_k=60):
        self.bm25_retriever = BM25Retriever(corpus_path)
        self.tfidf_retriever = TFIDFRetriever(corpus_path)

        self.rrf_k = rrf_k

    def search(self, query, top_k=5, candidate_k=20, filters=None):
        # Retrieve candidates from both systems
        bm25_results = self.bm25_retriever.search(
            query,
            top_k=candidate_k,
            filters=filters,
        )

        tfidf_results = self.tfidf_retriever.search(
            query,
            top_k=candidate_k,
            filters=filters,
        )

        # Store fusion scores and retrieval ranks
        fused_results = {}

        # Process BM25 rankings
        for rank, result in enumerate(bm25_results, start=1):
            chunk_id = result["chunk_id"]

            fused_results[chunk_id] = result.copy()
            fused_results[chunk_id]["rrf_score"] = (
                1 / (self.rrf_k + rank)
            )
            fused_results[chunk_id]["bm25_rank"] = rank
            fused_results[chunk_id]["tfidf_rank"] = None

        # Process TF-IDF rankings
        for rank, result in enumerate(tfidf_results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = result.copy()
                fused_results[chunk_id]["rrf_score"] = 0
                fused_results[chunk_id]["bm25_rank"] = None
                fused_results[chunk_id]["tfidf_rank"] = rank

            else:
                fused_results[chunk_id]["tfidf_rank"] = rank

            # Add TF-IDF rank contribution
            fused_results[chunk_id]["rrf_score"] += (
                1 / (self.rrf_k + rank)
            )

        # Sort by fused RRF score
        ranked_results = sorted(
            fused_results.values(),
            key=lambda result: result["rrf_score"],
            reverse=True,
        )

        return ranked_results[:top_k]