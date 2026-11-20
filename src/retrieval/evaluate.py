
import pandas as pd

from bm25 import BM25Retriever


def evaluate_bm25():
    test_path = "data/processed/document_corpus/retrieval_test_set.csv"

    test_df = pd.read_csv(test_path)
    retriever = BM25Retriever()

    results = []

    for _, row in test_df.iterrows():
        retrieved = retriever.search(row["query"], top_k=5)

        relevant_found = False
        relevant_rank = None

        for rank, chunk in enumerate(retrieved, start=1):
            if (
                chunk.get("document_id") == row["expected_document_id"]
                and chunk.get("pdf_page_number") == row["expected_page"]
            ):
                relevant_found = True
                relevant_rank = rank
                break

        results.append(
            {
                "test_id": row["test_id"],
                "query": row["query"],
                "expected_document": row["expected_document_id"],
                "expected_page": row["expected_page"],
                "relevant_found_at_top5": relevant_found,
                "relevant_rank": relevant_rank,
            }
        )

    results_df = pd.DataFrame(results)

    recall_at_5 = results_df["relevant_found_at_top5"].mean()

    reciprocal_ranks = [
    1 / rank if pd.notna(rank) else 0
    for rank in results_df["relevant_rank"]
    ]

    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)

    print("\nIndividual results:")
    print(results_df.to_string(index=False))

    print("\n" + "=" * 50)
    print(f"Recall@5: {recall_at_5:.4f}")
    print(f"MRR:      {mrr:.4f}")
    print("=" * 50)

    results_df.to_csv(
        "reports/bm25_initial_evaluation.csv",
        index=False,
    )


if __name__ == "__main__":
    evaluate_bm25()
