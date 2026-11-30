from src.retrieval.hybrid import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker


class RerankedHybridRetriever:

    def __init__(self, candidate_k=20):

        self.candidate_k = candidate_k

        self.hybrid_retriever = HybridRetriever()

        self.reranker = CrossEncoderReranker()

    def search(self, query, top_k=5, filters=None):

        candidates = self.hybrid_retriever.search(
            query,
            top_k=self.candidate_k,
            candidate_k=self.candidate_k,
            filters=filters,
        )

        reranked_results = self.reranker.rerank(
            query,
            candidates,
            top_k=top_k,
        )

        return reranked_results