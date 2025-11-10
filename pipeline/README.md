# Data Pipeline

This directory contains the complete data pipeline for scraping, processing, and embedding medical articles from Altibbi.

## 📁 Pipeline Components

### 1. `altibbi_scraper.py`
**Purpose**: Web scraping medical articles from Altibbi website

**Features**:
- Asynchronous scraping with configurable concurrency
- Intelligent article partitioning into semantic chunks
- Pagination detection and traversal
- Checkpoint/resume capability
- Handles both regular articles and news articles

**Key Configuration**:
```python
CONCURRENCY = 6              # Parallel requests
MAX_CHUNK_SIZE = 800        # Characters per chunk
MIN_CHUNK_SIZE = 200        # Minimum chunk size
CHUNK_OVERLAP = 100         # Context overlap between chunks
```

**Usage**:
```bash
# Scrape unlimited articles
python altibbi_scraper.py

# Scrape specific number of articles
python altibbi_scraper.py 1000
```

**Output**: `data/scraped_articles.jsonl` - JSONL file with chunked articles

### 2. `embedding_pipeline.py`
**Purpose**: Basic embedding pipeline for processing scraped articles

**Features**:
- Embeds article content using custom embedding API
- Stores in both Milvus and Qdrant vector databases
- Simple streaming processing

**Usage**:
```bash
python embedding_pipeline.py
```

### 3. `production_embedding_pipeline.py`
**Purpose**: Production-grade embedding pipeline for large-scale processing

**Features**:
- Processes 100k+ articles efficiently
- Batch processing with configurable sizes
- Automatic checkpointing and resume
- Retry logic with exponential backoff
- Real-time progress monitoring
- Memory optimization
- Fault-tolerant design

**Configuration**:
```python
BATCH_SIZE = 50             # Articles per batch
EMBEDDING_BATCH_SIZE = 10   # Concurrent embeddings
CHECKPOINT_INTERVAL = 100   # Save progress every N articles
MAX_RETRIES = 3            # Embedding retry attempts
```

**Usage**:
```bash
# Default paths
python production_embedding_pipeline.py

# Custom paths
python production_embedding_pipeline.py \
  --scraped-file /path/to/scraped_articles.jsonl \
  --checkpoint-file /path/to/checkpoint.json
```

**Progress Tracking**:
```
📊 Progress: 15,234/103,153 (14.8%) | Rate: 98.5/min | 
    Elapsed: 2h 34m | ETA: 14h 52m | Failed: 23
```

### 4. `altibbi_qwan_embed.py`
**Purpose**: Client library for the custom embedding API

**Features**:
- Dense and sparse embedding support
- Vector normalization
- Float32 conversion
- Error handling

## 🚀 Complete Workflow

### Step 1: Web Scraping
```bash
# Set the number of articles to scrape (or omit for unlimited)
python altibbi_scraper.py 15000
```

This will:
- Scrape articles from Altibbi
- Partition content into semantic chunks
- Save to `data/scraped_articles.jsonl`
- Create checkpoint at `data/visited_urls.json`

### Step 2: Environment Setup
Create a `.env` file in the project root:
```bash
# Embedding API
ALTIBBI_URL=http://your-embedding-server/embedding
ALTIBBI_TOKEN=your_api_token

# Vector Databases
QDRANT_URL=http://your-qdrant-server:6333
QDRANT_API_KEY=your_qdrant_key

MILVUS_HOST=your-milvus-host
MILVUS_PORT=19530
MILVUS_USERNAME=admin
MILVUS_PASSWORD=your_milvus_password
```

### Step 3: Process & Embed
```bash
# For production (large datasets)
python production_embedding_pipeline.py \
  --scraped-file data/scraped_articles.jsonl \
  --checkpoint-file data/embedding_checkpoint.json

# For smaller datasets
python embedding_pipeline.py
```

This will:
- Generate embeddings for each article chunk
- Store in Milvus and Qdrant
- Save progress checkpoints
- Display real-time statistics

## 📊 Data Flow

```
┌─────────────────────┐
│  Altibbi Website    │
│  (Medical Articles) │
└──────────┬──────────┘
           │
           │ altibbi_scraper.py
           ↓
┌─────────────────────────┐
│ scraped_articles.jsonl  │
│ (Chunked JSON Lines)    │
└──────────┬──────────────┘
           │
           │ production_embedding_pipeline.py
           ↓
┌──────────────────────────────────────┐
│     Custom Embedding API             │
│  (altibbi_qwan_embed.py)            │
└──────────┬───────────────────────────┘
           │
           ├─────────────┬──────────────┐
           ↓             ↓              ↓
    ┌──────────┐  ┌──────────┐  ┌─────────────┐
    │  Milvus  │  │  Qdrant  │  │  Checkpoint │
    │ Database │  │ Database │  │     File    │
    └──────────┘  └──────────┘  └─────────────┘
           │             │
           └──────┬──────┘
                  ↓
         ┌─────────────────┐
         │  RAG Chatbot    │
         │  (app.py)       │
         └─────────────────┘
```

## 📈 Performance Metrics

### Scraping Performance
- **Rate**: ~6-10 articles/second (with CONCURRENCY=6)
- **15,000 articles**: ~25-40 minutes
- **Checkpoint**: Every article (fault-tolerant)

### Embedding Performance
- **Rate**: ~50-100 articles/minute
- **15,000 articles**: ~2.5-5 hours
- **Checkpoint**: Every 100 articles

## 🔧 Troubleshooting

### Scraper Issues

**Problem**: No articles found
```bash
# Check if website structure changed
# Inspect the START_PAGES URLs in altibbi_scraper.py
```

**Problem**: Scraper stops unexpectedly
```bash
# Resume from checkpoint (automatically)
python altibbi_scraper.py 15000
```

### Embedding Issues

**Problem**: API rate limits
```python
# Reduce batch sizes in production_embedding_pipeline.py
BATCH_SIZE = 25
EMBEDDING_BATCH_SIZE = 5
```

**Problem**: Out of memory
```python
# Reduce batch sizes
BATCH_SIZE = 10
EMBEDDING_BATCH_SIZE = 2
```

**Problem**: Database connection errors
```bash
# Check database services are running
docker ps | grep -E "milvus|qdrant"

# Restart if needed
docker-compose restart
```

### Resume from Checkpoint

Both pipelines support checkpointing:

```bash
# Scraper checkpoint
ls data/visited_urls.json

# Embedding checkpoint
ls data/embedding_checkpoint.json

# To reset and start fresh, delete the checkpoint files
```

## 📦 Dependencies

```bash
pip install aiohttp beautifulsoup4 pymilvus qdrant-client aiofiles
```

See `requirements.txt` in the project root for complete dependencies.

## 🎯 Output Schema

### Scraped Article (JSONL)
```json
{
  "id": "12345_chunk_0",
  "original_article_id": "12345",
  "title": "Article Title",
  "category": "Category Name",
  "content": "Chunk content...",
  "chunk_index": 0,
  "total_chunks": 3,
  "url": "https://altibbi.com/article-url",
  "article_id": "12345"
}
```

### Vector Database Entry
```json
{
  "id": "12345_chunk_0",
  "original_article_id": "12345",
  "title": "Article Title",
  "body": "Chunk content...",
  "body_vector": [0.123, 0.456, ...], // 768-dim vector
  "url": "https://altibbi.com/article-url",
  "created_at": "2025-11-10T12:34:56"
}
```

## 🔐 Security Notes

- Never commit `.env` files with credentials
- Use environment variables for all sensitive data
- Sanitize URLs before sharing
- Keep API keys secure

## 📝 Future Improvements

- [ ] Multi-language support beyond Arabic
- [ ] Image extraction and processing
- [ ] Metadata enrichment (author, date, etc.)
- [ ] Incremental updates (delta scraping)
- [ ] Distributed processing for faster throughput
- [ ] Quality scoring for articles

---

**Note**: This pipeline was designed for educational purposes and may require adaptation for production use cases.
