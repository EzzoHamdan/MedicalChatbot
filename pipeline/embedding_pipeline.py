import json
import os
import sys
import asyncio
import aiofiles
import hashlib
from altibbi_qwan_embed import get_altibbi_embeddings
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance, PointStruct

MILVUS_COLLECTION = "altibbi_articles"
QDRANT_COLLECTION = "altibbi_articles"
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
MILVUS_HOST = os.getenv("MILVUS_HOST", "localhost")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")

# Altibbi Qwan config
ALTIBBI_QWAN_URL = os.getenv("ALTIBBI_URL")
ALTIBBI_QWAN_KEY = os.getenv("ALTIBBI_TOKEN")

async def process_articles(scraped_file="data/scraped_articles.jsonl"):
    # --- Setup Milvus ---
    connections.connect(alias="default", host=MILVUS_HOST, port=MILVUS_PORT)
    if not utility.has_collection(MILVUS_COLLECTION):
        schema = CollectionSchema(
            fields=[
                FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=64),
                FieldSchema(name="original_article_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=512),
                FieldSchema(name="body", dtype=DataType.VARCHAR, max_length=32768),  
                FieldSchema(name="body_vector", dtype=DataType.FLOAT_VECTOR, dim=768),  
            ],
            description="Altibbi articles"
        )
        Collection(name=MILVUS_COLLECTION, schema=schema)

    collection = Collection(MILVUS_COLLECTION)
    
    # Create index if it doesn't exist
    try:
        collection.create_index(
            "body_vector", 
            {"index_type": "IVF_FLAT", "metric_type": "COSINE", "params": {"nlist": 128}}
        )
    except Exception as e:
        print(f"Index might already exist: {e}")

    # --- Setup Qdrant ---
    qdrant = QdrantClient(QDRANT_URL)
    try:
        qdrant.get_collection(QDRANT_COLLECTION)
    except Exception:
        qdrant.recreate_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE),
        )

    # --- Read scraped file ---
    async with aiofiles.open(scraped_file, "r", encoding="utf-8") as f:
        async for line in f:
            try:
                article = json.loads(line)
                if not article.get("content"):
                    continue
                # 1. Embed using Qwan
                embedding_resp = get_altibbi_embeddings(
                    url=ALTIBBI_QWAN_URL,
                    api_key=ALTIBBI_QWAN_KEY,
                    docs=[article["content"]],
                    dense_weight=1.0,
                    sparse_weight=0.0,
                    convert_to_float32=True,
                    normalize_vectors=True
                )

                vector = embedding_resp["embeddings"][0]  # assuming API returns {"embeddings": [...]}

                # 2. Insert into Milvus
                collection.insert([
                    [article["id"]],
                    [article.get("original_article_id", article.get("article_id", ""))],  # original_article_id
                    [article["title"]],
                    [article["content"]],  # body
                    [vector]  # body_vector
                ])
                collection.flush()  # Ensure data is written to storage

                # 3. Insert into Qdrant
                # Convert string ID to integer hash for Qdrant compatibility
                article_id_hash = int(hashlib.md5(article["id"].encode()).hexdigest()[:8], 16)
                
                qdrant.upsert(
                    collection_name=QDRANT_COLLECTION,
                    points=[
                        PointStruct(
                            id=article_id_hash,
                            vector=vector,
                            payload={
                                "title": article["title"],
                                "body": article["content"],  # Store content as body
                                "original_id": article["id"],  # Keep chunk ID in payload
                                "original_article_id": article.get("original_article_id", article.get("article_id", ""))  # Keep original article ID
                            }
                        )
                    ]
                )

                print(f"✅ Stored article: {article['title'][:50]}...")

            except Exception as e:
                print(f"⚠️ Error processing line: {e}")


if __name__ == "__main__":
    asyncio.run(process_articles())
