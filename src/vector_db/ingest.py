import uuid
import json
from pathlib import Path

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_PATH = PROJECT_ROOT / "data" / "processed" / "document_corpus" / "chunks.jsonl"
QDRANT_PATH = PROJECT_ROOT / "data" / "vector_db" / "qdrant"

COLLECTION_NAME = "esg_document_chunks"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

VECTOR_SIZE = 384
BATCH_SIZE = 32
INSERT_BATCH_SIZE = 100

def load_chunks():
    chunks = []

    with open(CHUNKS_PATH, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks

def load_embedding_model():
    print(f"Loading embedding model: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    return model

def connect_qdrant():
    client = QdrantClient(path=str(QDRANT_PATH))
    return client

def ensure_collection(client):
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )
        print(f"Created collection: {COLLECTION_NAME}")
    else:
        print(f"Collection already exists: {COLLECTION_NAME}")

def generate_embeddings(model, chunks):
    texts = [chunk["chunk_text"] for chunk in chunks]

    print(f"Generating embeddings for {len(texts)} chunks...")

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
    )

    print(f"Embedding matrix shape: {embeddings.shape}")

    return embeddings


def build_points(chunks, embeddings):
    points = []

    for chunk, embedding in zip(chunks, embeddings):
        payload = chunk.copy()

        point_id = str(
            uuid.uuid5(uuid.NAMESPACE_URL, chunk["chunk_id"])
        )

        points.append(
            models.PointStruct(
                id=point_id,
                vector=embedding.tolist(),
                payload=payload,
            )
        )

    return points


def insert_points(client, points):
    total_points = len(points)

    print(f"Inserting {total_points} points into Qdrant...")

    for start in range(0, total_points, INSERT_BATCH_SIZE):
        batch = points[start:start + INSERT_BATCH_SIZE]

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=batch,
            wait=True,
        )

        print(f"Inserted {min(start + len(batch), total_points)}/{total_points}")

    print("Insertion complete.")


def main():
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks.")

    model = load_embedding_model()

    client = connect_qdrant()

    try:
        ensure_collection(client)

        embeddings = generate_embeddings(model, chunks)

        points = build_points(chunks, embeddings)

        print(f"Built {len(points)} Qdrant points.")

        insert_points(client, points)

        result = client.count(
            collection_name=COLLECTION_NAME,
            exact=True,
        )

        print(f"Total points in collection: {result.count}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
