from pathlib import Path
import json

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.retrieval.filters import matches_filters


class TFIDFRetriever:
    def __init__(self, corpus_path=None):
        # Resolve project root
        project_root = Path(__file__).resolve().parents[2]

        # Default corpus path
        if corpus_path is None:
            corpus_path = (
                project_root
                / "data"
                / "processed"
                / "document_corpus"
                / "chunks.jsonl"
            )

        self.corpus_path = Path(corpus_path)

        # Load corpus
        self.chunks = self._load_chunks()

        # Extract text from chunks
        self.documents = [
            chunk["chunk_text"] for chunk in self.chunks
        ]

        # Convert documents into TF-IDF vectors
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2)
        )

        self.document_vectors = self.vectorizer.fit_transform(
            self.documents
        )

    def _load_chunks(self):
        chunks = []

        with open(self.corpus_path, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    chunks.append(json.loads(line))

        return chunks

    def search(self, query, top_k=5, filters=None):
        # Convert query into the same vector space
        query_vector = self.vectorizer.transform([query])

        # Calculate cosine similarity against every chunk
        scores = cosine_similarity(
            query_vector,
            self.document_vectors
        ).flatten()

        # Restrict candidates using metadata filters
        filtered_indices = [
            index
            for index, chunk in enumerate(self.chunks)
            if matches_filters(chunk, filters)
        ]

        # Rank only filtered candidates
        ranked_indices = sorted(
            filtered_indices,
            key=lambda i: scores[i],
            reverse=True,
        )[:top_k]

        results = []

        for index in ranked_indices:
            # Skip zero-score matches
            if scores[index] <= 0:
                continue

            result = self.chunks[index].copy()
            result["retrieval_score"] = float(scores[index])

            results.append(result)

        return results