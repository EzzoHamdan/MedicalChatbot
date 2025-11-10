#!/usr/bin/env python3
"""
Production Embedding Pipeline for Processing Scraped Articles
Handles 100k+ articles with batch processing, progress tracking, and fault tolerance
"""

import json
import os
import sys
import asyncio
import hashlib
import time
from typing import List, Dict, Any
from datetime import datetime
import traceback

from altibbi_qwan_embed import get_altibbi_embeddings
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance, PointStruct

# Configuration
MILVUS_COLLECTION = "altibbi_articles"
QDRANT_COLLECTION = "altibbi_articles"
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
MILVUS_HOST = os.getenv("MILVUS_HOST", "localhost")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")
MILVUS_USERNAME = os.getenv("MILVUS_USERNAME", "admin")
MILVUS_PASSWORD = os.getenv("MILVUS_PASSWORD")

# Altibbi Qwan config - use environment variables for security
ALTIBBI_QWAN_URL = os.getenv("ALTIBBI_URL")
ALTIBBI_QWAN_KEY = os.getenv("ALTIBBI_TOKEN")

# Processing configuration
BATCH_SIZE = 50  # Process articles in batches for better memory management
EMBEDDING_BATCH_SIZE = 10  # Embed articles in smaller batches to avoid API limits
CHECKPOINT_INTERVAL = 100  # Save progress every N articles
MAX_RETRIES = 3  # Retry failed embeddings
RETRY_DELAY = 5  # Seconds to wait between retries

class ProductionEmbeddingPipeline:
    def __init__(self, scraped_file="/root/data/scraped_articles.jsonl", 
                 checkpoint_file="/root/data/embedding_checkpoint.json"):
        self.scraped_file = scraped_file
        self.checkpoint_file = checkpoint_file
        self.processed_count = 0
        self.failed_count = 0
        self.start_time = time.time()
        self.last_checkpoint_time = time.time()
        
        # Load checkpoint if exists
        self.processed_ids = set()
        self.load_checkpoint()
        
    def load_checkpoint(self):
        """Load processing checkpoint to resume from where we left off"""
        if os.path.exists(self.checkpoint_file):
            try:
                with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                    checkpoint_data = json.load(f)
                    self.processed_ids = set(checkpoint_data.get('processed_ids', []))
                    self.processed_count = len(self.processed_ids)
                    print(f"📍 Resuming from checkpoint: {self.processed_count} articles already processed")
            except Exception as e:
                print(f"⚠️ Could not load checkpoint: {e}")
                
    def save_checkpoint(self):
        """Save current progress to checkpoint file"""
        try:
            checkpoint_data = {
                'processed_ids': list(self.processed_ids),
                'processed_count': self.processed_count,
                'failed_count': self.failed_count,
                'timestamp': datetime.now().isoformat()
            }
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.checkpoint_file), exist_ok=True)
            
            with open(self.checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f)
                
            self.last_checkpoint_time = time.time()
            print(f"💾 Checkpoint saved: {self.processed_count} processed, {self.failed_count} failed")
            
        except Exception as e:
            print(f"⚠️ Could not save checkpoint: {e}")
    
    def setup_databases(self):
        """Initialize Milvus and Qdrant databases"""
        print("🔧 Setting up vector databases...")
        
        # Setup Milvus
        try:
            connections.connect(
                alias="default", 
                host=MILVUS_HOST, 
                port=MILVUS_PORT,
                user=MILVUS_USERNAME,
                password=MILVUS_PASSWORD
            )
            
            if not utility.has_collection(MILVUS_COLLECTION):
                print(f"📊 Creating new Milvus collection: {MILVUS_COLLECTION}")
                schema = CollectionSchema(
                    fields=[
                        FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=64),
                        FieldSchema(name="original_article_id", dtype=DataType.VARCHAR, max_length=64),
                        FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=1024),
                        FieldSchema(name="body", dtype=DataType.VARCHAR, max_length=65535),  # Increased for longer articles
                        FieldSchema(name="body_vector", dtype=DataType.FLOAT_VECTOR, dim=768),
                        FieldSchema(name="url", dtype=DataType.VARCHAR, max_length=1024),
                        FieldSchema(name="created_at", dtype=DataType.VARCHAR, max_length=32),
                    ],
                    description="Altibbi articles with embeddings"
                )
                Collection(name=MILVUS_COLLECTION, schema=schema)
            
            self.milvus_collection = Collection(MILVUS_COLLECTION)
            
            # Create index if it doesn't exist
            try:
                index_params = {
                    "index_type": "IVF_FLAT",
                    "metric_type": "COSINE", 
                    "params": {"nlist": 1024}  # Increased for better performance with large dataset
                }
                self.milvus_collection.create_index("body_vector", index_params)
                print("✅ Milvus index created/verified")
            except Exception as e:
                if "index already exist" in str(e).lower():
                    print("✅ Milvus index already exists")
                else:
                    print(f"⚠️ Milvus index creation warning: {e}")
            
        except Exception as e:
            print(f"❌ Milvus setup failed: {e}")
            raise
        
        # Setup Qdrant
        try:
            self.qdrant_client = QdrantClient(
                url=QDRANT_URL,
                api_key=QDRANT_API_KEY
            )
            
            try:
                self.qdrant_client.get_collection(QDRANT_COLLECTION)
                print("✅ Qdrant collection already exists")
            except Exception:
                print(f"📊 Creating new Qdrant collection: {QDRANT_COLLECTION}")
                self.qdrant_client.recreate_collection(
                    collection_name=QDRANT_COLLECTION,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
                )
                print("✅ Qdrant collection created")
                
        except Exception as e:
            print(f"❌ Qdrant setup failed: {e}")
            raise
        
        print("✅ Vector databases ready")
    
    def get_embedding_with_retry(self, content: str, article_id: str) -> List[float]:
        """Get embedding for content with retry logic"""
        for attempt in range(MAX_RETRIES):
            try:
                response = get_altibbi_embeddings(
                    url=ALTIBBI_QWAN_URL,
                    api_key=ALTIBBI_QWAN_KEY,
                    docs=[content],
                    dense_weight=1.0,
                    sparse_weight=0.0,
                    convert_to_float32=True,
                    normalize_vectors=True
                )
                
                if 'embeddings' in response and response['embeddings']:
                    return response['embeddings'][0]
                else:
                    raise ValueError("No embeddings in response")
                    
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    print(f"🔄 Embedding retry {attempt + 1}/{MAX_RETRIES} for article {article_id}: {e}")
                    time.sleep(RETRY_DELAY * (attempt + 1))  # Exponential backoff
                else:
                    raise e
    
    def process_batch_embeddings(self, articles: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Process embeddings for a batch of articles"""
        embeddings = {}
        
        # Group articles into smaller embedding batches
        for i in range(0, len(articles), EMBEDDING_BATCH_SIZE):
            batch = articles[i:i + EMBEDDING_BATCH_SIZE]
            
            try:
                # Prepare content for batch embedding
                contents = []
                article_ids = []
                
                for article in batch:
                    if article.get("content"):
                        contents.append(article["content"])
                        article_ids.append(article["id"])
                
                if not contents:
                    continue
                
                # Get batch embeddings
                response = get_altibbi_embeddings(
                    url=ALTIBBI_QWAN_URL,
                    api_key=ALTIBBI_QWAN_KEY,
                    docs=contents,
                    dense_weight=1.0,
                    sparse_weight=0.0,
                    convert_to_float32=True,
                    normalize_vectors=True
                )
                
                if 'embeddings' in response:
                    for article_id, embedding in zip(article_ids, response['embeddings']):
                        embeddings[article_id] = embedding
                        
            except Exception as e:
                print(f"⚠️ Batch embedding failed, falling back to individual processing: {e}")
                
                # Fallback to individual embeddings
                for article in batch:
                    if not article.get("content"):
                        continue
                        
                    try:
                        embedding = self.get_embedding_with_retry(article["content"], article["id"])
                        embeddings[article["id"]] = embedding
                    except Exception as individual_e:
                        print(f"❌ Failed to embed article {article['id']}: {individual_e}")
                        self.failed_count += 1
        
        return embeddings
    
    def store_in_databases(self, articles: List[Dict[str, Any]], embeddings: Dict[str, List[float]]):
        """Store articles and embeddings in both Milvus and Qdrant"""
        
        # Prepare data for Milvus
        milvus_data = {
            "id": [],
            "original_article_id": [],
            "title": [],
            "body": [],
            "body_vector": [],
            "url": [],
            "created_at": []
        }
        
        qdrant_points = []
        
        for article in articles:
            article_id = article["id"]
            
            if article_id not in embeddings:
                continue  # Skip if embedding failed
            
            # Prepare Milvus data
            milvus_data["id"].append(article_id)
            milvus_data["original_article_id"].append(
                article.get("original_article_id", article.get("article_id", ""))
            )
            milvus_data["title"].append(article.get("title", "")[:1023])  # Truncate if too long
            milvus_data["body"].append(article.get("content", "")[:65534])  # Truncate if too long
            milvus_data["body_vector"].append(embeddings[article_id])
            milvus_data["url"].append(article.get("url", "")[:1023])
            milvus_data["created_at"].append(datetime.now().isoformat()[:31])
            
            # Prepare Qdrant data
            article_id_hash = int(hashlib.md5(article_id.encode()).hexdigest()[:8], 16)
            qdrant_points.append(
                PointStruct(
                    id=article_id_hash,
                    vector=embeddings[article_id],
                    payload={
                        "title": article.get("title", ""),
                        "body": article.get("content", ""),
                        "original_id": article_id,
                        "original_article_id": article.get("original_article_id", article.get("article_id", "")),
                        "url": article.get("url", ""),
                        "created_at": datetime.now().isoformat()
                    }
                )
            )
        
        # Insert into Milvus
        if milvus_data["id"]:
            try:
                self.milvus_collection.insert(list(milvus_data.values()))
                self.milvus_collection.flush()
            except Exception as e:
                print(f"❌ Milvus insertion failed: {e}")
                raise
        
        # Insert into Qdrant
        if qdrant_points:
            try:
                self.qdrant_client.upsert(
                    collection_name=QDRANT_COLLECTION,
                    points=qdrant_points
                )
            except Exception as e:
                print(f"❌ Qdrant insertion failed: {e}")
                raise
    
    def count_total_articles(self) -> int:
        """Count total articles in the scraped file"""
        try:
            with open(self.scraped_file, 'r', encoding='utf-8') as f:
                return sum(1 for line in f)
        except Exception as e:
            print(f"⚠️ Could not count articles: {e}")
            return 0
    
    def print_progress(self, current: int, total: int):
        """Print progress information"""
        elapsed_time = time.time() - self.start_time
        
        if current > 0:
            rate = current / elapsed_time
            eta = (total - current) / rate if rate > 0 else 0
            
            hours_elapsed = int(elapsed_time // 3600)
            minutes_elapsed = int((elapsed_time % 3600) // 60)
            
            hours_eta = int(eta // 3600)
            minutes_eta = int((eta % 3600) // 60)
            
            progress_percent = (current / total * 100) if total > 0 else 0
            
            print(f"📊 Progress: {current:,}/{total:,} ({progress_percent:.1f}%) | "
                  f"Rate: {rate:.1f}/min | "
                  f"Elapsed: {hours_elapsed}h {minutes_elapsed}m | "
                  f"ETA: {hours_eta}h {minutes_eta}m | "
                  f"Failed: {self.failed_count}")
    
    async def process_articles(self):
        """Main processing function"""
        print("🚀 Starting production embedding pipeline...")
        print(f"📁 Source file: {self.scraped_file}")
        
        # Count total articles
        total_articles = self.count_total_articles()
        print(f"📊 Total articles to process: {total_articles:,}")
        
        if self.processed_count > 0:
            print(f"📍 Resuming from article {self.processed_count:,}")
        
        # Setup databases
        self.setup_databases()
        
        current_batch = []
        line_count = 0
        
        try:
            with open(self.scraped_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line_count += 1
                    
                    try:
                        article = json.loads(line.strip())
                        article_id = article.get("id")
                        
                        # Skip if already processed
                        if article_id in self.processed_ids:
                            continue
                        
                        # Skip if no content
                        if not article.get("content"):
                            print(f"⚠️ Skipping article {article_id}: no content")
                            continue
                        
                        current_batch.append(article)
                        
                        # Process batch when full
                        if len(current_batch) >= BATCH_SIZE:
                            await self.process_batch(current_batch, total_articles)
                            current_batch = []
                            
                    except json.JSONDecodeError as e:
                        print(f"⚠️ Invalid JSON at line {line_count}: {e}")
                        continue
                    except Exception as e:
                        print(f"⚠️ Error processing line {line_count}: {e}")
                        continue
                
                # Process remaining articles
                if current_batch:
                    await self.process_batch(current_batch, total_articles)
                    
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            raise
        
        # Final save
        self.save_checkpoint()
        
        elapsed_time = time.time() - self.start_time
        hours = int(elapsed_time // 3600)
        minutes = int((elapsed_time % 3600) // 60)
        
        print("=" * 60)
        print("🎉 Embedding pipeline completed!")
        print(f"✅ Successfully processed: {self.processed_count:,} articles")
        print(f"❌ Failed: {self.failed_count:,} articles")
        print(f"⏱️ Total time: {hours}h {minutes}m")
        print(f"📊 Average rate: {self.processed_count / elapsed_time * 60:.1f} articles/minute")
    
    async def process_batch(self, articles: List[Dict[str, Any]], total_articles: int):
        """Process a batch of articles"""
        
        # Get embeddings for the batch
        embeddings = self.process_batch_embeddings(articles)
        
        if embeddings:
            # Store in databases
            try:
                self.store_in_databases(articles, embeddings)
                
                # Update processed count and IDs
                for article in articles:
                    if article["id"] in embeddings:
                        self.processed_ids.add(article["id"])
                        self.processed_count += 1
                        
                # Print progress
                self.print_progress(self.processed_count, total_articles)
                
            except Exception as e:
                print(f"❌ Failed to store batch: {e}")
                # Don't mark as processed if storage failed
                raise
        
        # Save checkpoint periodically
        if self.processed_count % CHECKPOINT_INTERVAL == 0:
            self.save_checkpoint()


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Production Embedding Pipeline")
    parser.add_argument("--scraped-file", 
                       default="/root/data/scraped_articles.jsonl",
                       help="Path to scraped articles file")
    parser.add_argument("--checkpoint-file",
                       default="/root/data/embedding_checkpoint.json", 
                       help="Path to checkpoint file")
    
    args = parser.parse_args()
    
    # Verify input file exists
    if not os.path.exists(args.scraped_file):
        print(f"❌ Scraped articles file not found: {args.scraped_file}")
        sys.exit(1)
    
    # Verify environment variables
    if not ALTIBBI_QWAN_KEY or not ALTIBBI_QWAN_URL:
        print("❌ Missing required environment variables:")
        print("   ALTIBBI_URL - Embedding API URL")
        print("   ALTIBBI_TOKEN - Embedding API key")
        print("   QDRANT_API_KEY - Qdrant authentication")
        print("   MILVUS_USERNAME - Milvus username (default: admin)")
        print("   MILVUS_PASSWORD - Milvus password")
        sys.exit(1)
    
    pipeline = ProductionEmbeddingPipeline(
        scraped_file=args.scraped_file,
        checkpoint_file=args.checkpoint_file
    )
    
    try:
        asyncio.run(pipeline.process_articles())
    except KeyboardInterrupt:
        print("\n⏹️ Pipeline interrupted by user")
        pipeline.save_checkpoint()
        print("💾 Progress saved - you can resume later")
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        print(traceback.format_exc())
        pipeline.save_checkpoint()
        sys.exit(1)

if __name__ == "__main__":
    main()