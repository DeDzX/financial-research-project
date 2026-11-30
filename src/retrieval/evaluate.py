
import pandas as pd
from pathlib import Path

from src.retrieval.bm25 import BM25Retriever
from src.retrieval.tfidf import TFIDFRetriever
from src.retrieval.hybrid import HybridRetriever
from src.retrieval.expanded_hybrid import ExpandedHybridRetriever
from src.retrieval.dense import DenseRetriever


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
    print(f"Questions evaluated: {len(results_df)}")
    print(f"Recall@5: {recall_at_5:.4f}")
    print(f"MRR:      {mrr:.4f}")

    return {
        "retriever": name,
        "recall_at_5": recall_at_5,
        "mrr": mrr,
        "details": results_df,
    }


def close_retriever(retriever):
    if retriever is None:
        return

    if hasattr(retriever, "client"):
        retriever.client.close()

    elif hasattr(retriever, "retriever"):
        inner_retriever = retriever.retriever

        if hasattr(inner_retriever, "dense_retriever"):
            inner_retriever.dense_retriever.client.close()

        elif hasattr(inner_retriever, "client"):
            inner_retriever.client.close()

    elif hasattr(retriever, "dense_retriever"):
        retriever.dense_retriever.client.close()


def run_evaluation(
    name,
    retriever_class,
    test_df,
    reports_dir,
    evaluation_results,
    filtered=False,
):
    retriever = None

    try:
        retriever = retriever_class()

        # Unfiltered evaluation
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
            reports_dir
            / f"{name.lower().replace(' ', '_')}_evaluation.csv",
            index=False,
        )

        # Oracle-filtered evaluation, if requested
        if filtered:
            filtered_result = evaluate_retriever(
                f"{name} (Filtered)",
                retriever,
                test_df,
                use_metadata_filter=True,
            )

            evaluation_results.append(
                {
                    "retriever": filtered_result["retriever"],
                    "recall_at_5": filtered_result["recall_at_5"],
                    "mrr": filtered_result["mrr"],
                }
            )

            filtered_filename = (
                f"{name.lower().replace(' ', '_')}_filtered_evaluation.csv"
            )

            filtered_result["details"].to_csv(
                reports_dir / filtered_filename,
                index=False,
            )

    finally:
        close_retriever(retriever)


def main():
    project_root = Path(__file__).resolve().parents[2]

    test_path = (
        project_root
        / "data"
        / "processed"
        / "document_corpus"
        / "expanded_retrieval_test_set.csv"
    )

    reports_dir = project_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    test_df = pd.read_csv(test_path)

    evaluation_results = []

    # Evaluate lexical retrievers
    run_evaluation(
        "BM25",
        BM25Retriever,
        test_df,
        reports_dir,
        evaluation_results,
    )

    run_evaluation(
        "TF-IDF",
        TFIDFRetriever,
        test_df,
        reports_dir,
        evaluation_results,
    )

    # Evaluate BM25 + Dense Hybrid
    run_evaluation(
        "Hybrid",
        HybridRetriever,
        test_df,
        reports_dir,
        evaluation_results,
        filtered=True,
    )

    # Evaluate Expanded Hybrid (BM25 + Dense + query expansion)
    run_evaluation(
        "Expanded Hybrid",
        ExpandedHybridRetriever,
        test_df,
        reports_dir,
        evaluation_results,
        filtered=True,
    )

    # Evaluate Dense retrieval
    run_evaluation(
        "Dense",
        DenseRetriever,
        test_df,
        reports_dir,
        evaluation_results,
        filtered=True,
    )

    # Compare all evaluated retrieval systems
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
