from src.retrieval.hybrid import HybridRetriever
from src.retrieval.query_expansion import expand_query


class ExpandedHybridRetriever:

    def __init__(self):
        self.retriever = HybridRetriever()

    def search(self, query, top_k=5, candidate_k=20, filters=None):
        expanded_query = expand_query(query)

        return self.retriever.search(
            expanded_query,
            top_k=top_k,
            candidate_k=candidate_k,
            filters=filters,
        )
    