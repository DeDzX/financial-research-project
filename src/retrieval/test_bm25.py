
from bm25 import BM25Retriever


retriever = BM25Retriever()

query = "How many Board members did Tongaat Hulett have in 2021?"

results = retriever.search(query, top_k=30)

for rank, result in enumerate(results, start=1):
    print(
        f"Rank: {rank} | "
        f"Page: {result['pdf_page_number']} | "
        f"Score: {result['retrieval_score']:.4f} | "
        f"Chunk: {result['chunk_id']}"
    )
