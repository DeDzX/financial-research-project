
from src.retrieval.hybrid import HybridRetriever


def main():
    retriever = HybridRetriever()

    queries = [
        "carbon emissions reduction",
        "board members and governance",
        "water consumption and usage",
    ]

    for query in queries:
        print("\n" + "=" * 80)
        print(f"QUERY: {query}")
        print("=" * 80)

        results = retriever.search(query, top_k=5)

        for rank, result in enumerate(results, start=1):
            print(f"\nRank: {rank}")
            print(f"RRF Score: {result['rrf_score']:.6f}")
            print(f"BM25 Rank: {result['bm25_rank']}")
            print(f"TF-IDF Rank: {result['tfidf_rank']}")
            print(f"Company: {result['company']}")
            print(f"Document: {result['document_name']}")
            print(f"Page: {result['pdf_page_number']}")
            print(f"Chunk ID: {result['chunk_id']}")
            print(f"Text: {result['chunk_text'][:500]}")


if __name__ == "__main__":
    main()
