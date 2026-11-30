from sentence_transformers import CrossEncoder


class CrossEncoderReranker:

    def __init__(self, model_name=None):

        if model_name is None:
            model_name = "cross-encoder/ms-marco-MiniLM-L-6-v2"

        self.model = CrossEncoder(
            model_name,
            device="cpu",
        )

    def rerank(self, query, documents, top_k=None):

        if not documents:
            return []

        pairs = [
            (query, document["chunk_text"])
            for document in documents
        ]

        scores = self.model.predict(
            pairs,
            batch_size=16,
            show_progress_bar=False,
        )

        reranked_documents = []

        for document, score in zip(documents, scores):

            result = document.copy()

            result["reranker_score"] = float(score)

            reranked_documents.append(result)

        reranked_documents.sort(
            key=lambda document: document["reranker_score"],
            reverse=True,
        )

        if top_k is not None:
            reranked_documents = reranked_documents[:top_k]

        return reranked_documents