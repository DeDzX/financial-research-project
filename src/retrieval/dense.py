from pathlib import Path

from sentence_transformers import SentenceTransformer
from qdrant_client import models
from src.vector_db.local_client import get_local_qdrant_client


class DenseRetriever:
    def __init__(self, model_name=None, collection_name="esg_document_chunks"):
        self.collection_name = collection_name

        if model_name is None:
            model_name = "sentence-transformers/all-MiniLM-L6-v2"

        project_root = Path(__file__).resolve().parents[2]

        qdrant_path = project_root / "data" / "vector_db" / "qdrant"

        self.model = SentenceTransformer(model_name)
        self.client = get_local_qdrant_client(qdrant_path)

        if not self.client.collection_exists(self.collection_name):
            raise ValueError(
                f"Qdrant collection '{self.collection_name}' does not exist."
            )

    def search(self, query, top_k=5, filters=None):

        query_vector = self.model.encode(
            query,
            convert_to_numpy=True,
        ).tolist()

        qdrant_filter = None

        if filters:
            conditions = [
                models.FieldCondition(
                    key=key,
                    match=models.MatchValue(value=value),
                )
                for key, value in filters.items()
            ]

            qdrant_filter = models.Filter(must=conditions)

        search_result = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k,
            query_filter=qdrant_filter,
            with_payload=True,
        )

        points = search_result.points

        results = []

        for point in points:
            chunk = point.payload.copy()
            chunk["retrieval_score"] = float(point.score)
            results.append(chunk)

        return results