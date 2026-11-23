import pandas as pd
from pathlib import Path

from src.retrieval.bm25 import BM25Retriever
from src.retrieval.tfidf import TFIDFRetriever
from src.retrieval.hybrid import HybridRetriever
from src.retrieval.expanded_hybrid import ExpandedHybridRetriever


def evaluate_retriever(name, retriever, test_df, use_metadata_filter=False):
    results = []

    for _, row in test_df.iterrows():

        filters = None

        if use_metadata_filter:
            filters = {
                "document_id": row["expected_document_id"]
            }

        retrieved = retriever.search(
            row["query"],
            top_k=5,
            filters=filters,
        )

        relevant_rank = None

        for rank, chunk in enumerate(retrieved, start=1):
            if (
                chunk.get("document_id") == row["expected_document_id"]
                and chunk.get("pdf_page_number") == row["expected_page"]
            ):
                relevant_rank = rank
                break

        results.append(
            {
                "test_id": row["test_id"],
                "query": row["query"],
                "expected_document": row["expected_document_id"],
                "expected_page": row["expected_page"],
                "relevant_rank": relevant_rank,
                "found_at_top5": relevant_rank is not None,
            }
        )

    results_df = pd.DataFrame(results)

    recall_at_5 = results_df["found_at_top5"].mean()

    reciprocal_ranks = [
        1 / rank if pd.notna(rank) else 0
        for rank in results_df["relevant_rank"]
    ]

    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)

    print(f"\n{'=' * 60}")
    print(f"Evaluation: {name}")
    print(f"{'=' * 60}")
    print(results_df.to_string(index=False))
    print(f"\nRecall@5: {recall_at_5:.4f}")
    print(f"MRR:      {mrr:.4f}")

    return {
        "retriever": name,
        "recall_at_5": recall_at_5,
        "mrr": mrr,
        "details": results_df,
    }


def main():
    project_root = Path(__file__).resolve().parents[2]

    test_path = (
        project_root
        / "data"
        / "processed"
        / "document_corpus"
        / "retrieval_test_set.csv"
    )

    reports_dir = project_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    test_df = pd.read_csv(test_path)

    retrievers = {
        "BM25": BM25Retriever(),
        "TF-IDF": TFIDFRetriever(),
        "Hybrid": HybridRetriever(),
    }

    evaluation_results = []

    # Evaluate existing unfiltered retrievers
    for name, retriever in retrievers.items():

        result = evaluate_retriever(
            name,
            retriever,
            test_df,
        )

        evaluation_results.append(
            {
                "retriever": result["retriever"],
                "recall_at_5": result["recall_at_5"],
                "mrr": result["mrr"],
            }
        )

        result["details"].to_csv(
            reports_dir / f"{name.lower().replace('-', '_')}_evaluation.csv",
            index=False,
        )

    # Evaluate Hybrid with metadata filtering
    filtered_hybrid = evaluate_retriever(
        "Hybrid (Filtered)",
        retrievers["Hybrid"],
        test_df,
        use_metadata_filter=True,
    )

    evaluation_results.append(
        {
            "retriever": filtered_hybrid["retriever"],
            "recall_at_5": filtered_hybrid["recall_at_5"],
            "mrr": filtered_hybrid["mrr"],
        }
    )

    filtered_hybrid["details"].to_csv(
        reports_dir / "hybrid_filtered_evaluation.csv",
        index=False,
    )

    # Evaluate Expanded Hybrid with metadata filtering
    expanded_hybrid = evaluate_retriever(
        "Expanded Hybrid (Filtered)",
        ExpandedHybridRetriever(),
        test_df,
        use_metadata_filter=True,
    )

    evaluation_results.append(
        {
            "retriever": expanded_hybrid["retriever"],
            "recall_at_5": expanded_hybrid["recall_at_5"],
            "mrr": expanded_hybrid["mrr"],
        }
    )

    expanded_hybrid["details"].to_csv(
        reports_dir / "expanded_hybrid_filtered_evaluation.csv",
        index=False,
    )
        # Evaluate Expanded Hybrid without metadata filtering
    expanded_hybrid_unfiltered = evaluate_retriever(
        "Expanded Hybrid",
        ExpandedHybridRetriever(),
        test_df,
    )

    evaluation_results.append(
        {
            "retriever": expanded_hybrid_unfiltered["retriever"],
            "recall_at_5": expanded_hybrid_unfiltered["recall_at_5"],
            "mrr": expanded_hybrid_unfiltered["mrr"],
        }
    )

    expanded_hybrid_unfiltered["details"].to_csv(
        reports_dir / "expanded_hybrid_evaluation.csv",
        index=False,
    )

    # Compare all retrievers
    comparison_df = pd.DataFrame(evaluation_results)

    comparison_df = comparison_df.sort_values(
        by="mrr",
        ascending=False,
    )

    comparison_df.to_csv(
        reports_dir / "retrieval_comparison.csv",
        index=False,
    )

    print("\n" + "=" * 60)
    print("FINAL RETRIEVAL COMPARISON")
    print("=" * 60)
    print(comparison_df.to_string(index=False))


if __name__ == "__main__":
    main()