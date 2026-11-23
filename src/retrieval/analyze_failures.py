from src.retrieval.bm25 import BM25Retriever
from src.retrieval.tfidf import TFIDFRetriever
from src.retrieval.hybrid import HybridRetriever

queries = {
    "Q03": {
        "query": "What carbon emission information was disclosed by Tongaat Hulett?",
        "document_id": "2021ESG",
    },
    "Q05": {
        "query": "What was Tongaat Hulett's business model?",
        "document_id": "2021ESG",
    },
    "Q07": {
        "query": "What energy consumption data was disclosed in the Absa ESG data sheet?",
        "document_id": "2022-Absa-Group-limited-Environmental-Social-and-Governance-Data-sheet",
    },
}

retrievers = {
    "BM25": BM25Retriever(),
    "TF-IDF": TFIDFRetriever(),
    "Hybrid": HybridRetriever(),
}

for test_id, query_data in queries.items():
    query = query_data["query"]
    document_id = query_data["document_id"]

    print("\n" + "#" * 100)
    print(f"{test_id}: {query}")
    print("#" * 100)

    # BM25 and TF-IDF unfiltered
    for name in ["BM25", "TF-IDF"]:
        retriever = retrievers[name]

        print(f"\n{'-' * 80}")
        print(f"RETRIEVER: {name} (Unfiltered)")
        print("-" * 80)

        results = retriever.search(query, top_k=5)

        for rank, result in enumerate(results, start=1):
            print(f"\nRank: {rank}")
            print(f"Document: {result['document_name']}")
            print(f"Page: {result['pdf_page_number']}")
            print(f"Chunk ID: {result['chunk_id']}")
            print(f"Score: {result.get('retrieval_score')}")
            print(f"Text: {result['chunk_text'][:400]}")

    # Hybrid unfiltered
    hybrid = retrievers["Hybrid"]

    print(f"\n{'-' * 80}")
    print("RETRIEVER: Hybrid (Unfiltered)")
    print("-" * 80)

    results = hybrid.search(query, top_k=5)

    for rank, result in enumerate(results, start=1):
        print(f"\nRank: {rank}")
        print(f"Document: {result['document_name']}")
        print(f"Page: {result['pdf_page_number']}")
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Score: {result.get('rrf_score')}")
        print(f"Text: {result['chunk_text'][:400]}")

    # Hybrid filtered
    print(f"\n{'-' * 80}")
    print("RETRIEVER: Hybrid (Filtered)")
    print("-" * 80)

    results = hybrid.search(
        query,
        top_k=5,
        filters={"document_id": document_id},
    )

    for rank, result in enumerate(results, start=1):
        print(f"\nRank: {rank}")
        print(f"Document: {result['document_name']}")
        print(f"Page: {result['pdf_page_number']}")
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Score: {result.get('rrf_score')}")
        print(f"Text: {result['chunk_text'][:400]}")