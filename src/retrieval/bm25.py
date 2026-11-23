import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi
from src.retrieval.filters import matches_filters


class BM25Retriever:
    def __init__(self, corpus_path=None):
        if corpus_path is None:
            project_root = Path(__file__).resolve().parents[2]
            corpus_path = (
                project_root
                / "data"
                / "processed"
                / "document_corpus"
                / "chunks.jsonl"
            )

        self.corpus_path = Path(corpus_path)
        self.chunks = self._load_chunks()
        self.tokenized_corpus = [
            self._tokenize(chunk["chunk_text"])
            for chunk in self.chunks
        ]

        self.bm25 = BM25Okapi(self.tokenized_corpus)

    @staticmethod
    def _tokenize(text):
        return re.findall(r"\b\w+\b", text.lower())

    def _load_chunks(self):
        chunks = []

        with self.corpus_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    chunks.append(json.loads(line))

        if not chunks:
            raise ValueError("The document corpus is empty.")

        return chunks

    def search(self, query, top_k=5, filters=None):
        query_tokens = self._tokenize(query)

        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)

        filtered_indices = [
            index
            for index, chunk in enumerate(self.chunks)
            if matches_filters(chunk, filters)
        ]

        ranked_indices = sorted(
            filtered_indices,
            key=lambda i: scores[i],
            reverse=True,
        )[:top_k]

        results = []

        for index in ranked_indices:
            chunk = self.chunks[index].copy()
            chunk["retrieval_score"] = float(scores[index])
            results.append(chunk)

        return results