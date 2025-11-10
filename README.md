# Medical RAG Chatbot - My Internship Journey 🚀

> **From Zero to Production: Building an AI-Powered Medical Assistant**  
> *A personal portfolio piece documenting my internship project*

## 👋 About This Project

Hey! This is the project I built during my internship at a medical technology company. I was tasked with creating an intelligent medical chatbot system **from scratch**—and I mean truly from scratch. No pre-existing datasets, no ready-made solutions, just me, the problem, and a lot of learning ahead.

This README is my story of what I built, what I learned, and advice for anyone embarking on a similar journey.

---

## 🎯 The Challenge I Was Given

**The Mission**: Build a complete RAG (Retrieval-Augmented Generation) system that can:
- Answer medical questions accurately in Arabic
- Retrieve information from a real knowledge base
- Cite sources for transparency
- Work in production

**The Catch**: There was no existing dataset. I had to:
1. Find and collect the medical data myself
2. Process it into a usable format
3. Build the entire AI pipeline
4. Create a user-friendly interface

**The Timeline**: My internship period

---

## 💪 What I Actually Built

### Phase 1: Web Scraping Pipeline

**The Problem**: I needed 15,000+ medical articles. They didn't exist in any downloadable format.

**My Solution**: Built a production-grade web scraper
- Wrote an **asynchronous scraper** using Python's `asyncio` and `aiohttp`
- Scraped 15,000+ articles from Altibbi (a medical website)
- Implemented intelligent **content chunking** (~800 chars per chunk)
- Added **checkpoint/resume** functionality (so it could survive crashes)
- Handled rate limiting, retries, and error recovery

**What I Learned**:
- Async programming isn't as scary as it looks
- Production code needs to handle failures gracefully
- Always build with "what if this crashes at 3 AM?" in mind

📂 **Code**: `pipeline/altibbi_scraper.py`

---

### Phase 2: Vector Embedding Pipeline

**The Problem**: Raw text isn't searchable by AI. I needed to convert 15,000+ articles into vector embeddings.

**My Solution**: Built a batch processing pipeline
- Integrated with a custom embedding API (768-dimensional vectors)
- Processed articles in **batches** for efficiency
- Stored vectors in **two databases** (Milvus AND Qdrant) for comparison
- Built **progress tracking** with ETA calculations
- Implemented **checkpoint system** (resume from any point)

**What I Learned**:
- Scalability is crucial—what works for 100 items breaks at 10,000
- Batch processing + progress tracking = lifesaver
- Always have a backup plan (hence two databases)

📂 **Code**: `pipeline/production_embedding_pipeline.py`

---

### Phase 3: RAG Chatbot 

**The Problem**: Build an intelligent chatbot that actually works and users can trust.

**My Solution**: A 3-layer processing system
- **Layer 1**: Medical query classifier (is this even medical?)
- **Layer 2**: Query refinement (make vague questions clear)
- **Layer 3**: RAG generation (retrieve + generate response)

**Features I Implemented**:
- ✅ OpenAI GPT-4 integration for response generation
- ✅ Semantic search across 15,000+ articles
- ✅ Source citation system (every answer shows its sources)
- ✅ Arabic language support with RTL display
- ✅ Database comparison mode (Milvus vs Qdrant performance)
- ✅ Chat history with MongoDB
- ✅ Modern Streamlit UI with dark mode

**What I Learned**:
- RAG is more than just "retrieve and generate"
- Query refinement is CRITICAL for good results
- Users need to see sources to trust AI responses
- UI/UX matters as much as the AI

📂 **Code**: `altibbi_chatbot/` directory

---

## 🛠️ Technologies I Learned & Used

### AI/ML Stack
| Technology | What I Used It For | My Experience Level |
|------------|-------------------|---------------------|
| **OpenAI GPT-4** | Response generation | 🟢 Had previous experience with  |
| **Vector Embeddings** | Semantic search | 🔴 Learned from scratch |
| **Milvus** | Vector database #1 | 🔴 First time using |
| **Qdrant** | Vector database #2 | 🔴 First time using |

### Backend Stack
| Technology | What I Used It For | My Experience Level |
|------------|-------------------|---------------------|
| **Python 3.10** | Everything | 🟢 Had experience |
| **AsyncIO** | Concurrent scraping | 🔴 Learned during project |
| **MongoDB** | Chat persistence | 🟡 Basic knowledge before |
| **Docker** | Containerization | 🔴 Learned during internship |
| **Jenkins** | CI/CD pipeline | 🔴 Learned during internship |

### Frontend Stack
| Technology | What I Used It For | My Experience Level |
|------------|-------------------|---------------------|
| **Streamlit** | Full UI framework | 🟡 Basic knowledge |
| **CSS** | Custom styling | 🟢 Had experience |

### Key Libraries
- `beautifulsoup4` - Web scraping
- `aiohttp` - Async HTTP
- `pymilvus` - Milvus client  
- `qdrant-client` - Qdrant client
- `openai` - OpenAI API

---

## 📊 By The Numbers

| Metric | Value |
|--------|-------|
| **Articles Scraped** | 15,000+ |
| **Vector Dimensions** | 768 |
| **Lines of Code** | ~5,000+ |
| **Vector Databases** | 2 (Milvus + Qdrant) |
| **Languages Supported** | Arabic + English |
| **Processing Time** | ~8 hours (for all articles) |
| **Response Time** | <3 seconds average |

---

## 🎓 Key Learnings & Advice for Students

### 1. **Don't Be Afraid to Start From Zero**
I had never built a RAG system before. I had never worked with vector databases. I had barely used async Python. But I learned everything during this project. **You don't need to know everything upfront.**

### 2. **Production ≠ Tutorial Code**
Tutorial code crashes and burns in production. I learned to:
- Always add error handling
- Implement checkpoint/resume systems
- Add progress tracking
- Think about scale from day one

### 3. **Documentation Matters**
I documented everything as I went. It helped me debug, it helped my supervisors understand my work, and now it helps me showcase this project.

### 4. **Build, Break, Learn, Repeat**
My first scraper was terrible. My first embedding pipeline duplicated the vectors. My first UI looked so awful, my mentor was speechless. **That's okay.** Each failure taught me something.

### 5. **Real Projects > Tutorial Hell**
I learned more in this internship than in months of online tutorials. Real challenge force real learning.

---

## 📁 Project Structure

```
📦 pcp/
├── 📂 altibbi_chatbot/          # The RAG chatbot application
│   ├── app.py                   # Streamlit UI (main entry point)
│   ├── 📂 src/                  # Core business logic
│   │   ├── chatbot_refactored.py      # Main orchestrator
│   │   ├── medical_classifier.py      # Query classification
│   │   ├── query_processor.py         # Query refinement
│   │   └── response_generator.py      # RAG generation
│   ├── 📂 utils/                # Database clients
│   ├── 📂 ui/                   # UI components
│   └── 📂 config/               # Configuration
│
├── 📂 pipeline/                 # Data collection & processing
│   ├── altibbi_scraper.py      # Web scraper (15k+ articles)
│   ├── embedding_pipeline.py    # Basic embedding
│   └── production_embedding_pipeline.py  # Production pipeline
│
├── docker-compose.yml           # Docker setup
├── requirements.txt             # Python dependencies
└── README.md                    # You are here!
```

---

## 🚀 Quick Start

Want to run this project? Here's how:

### Prerequisites
- Python 3.10+
- Docker & Docker Compose
- OpenAI API key
- MongoDB, Milvus, Qdrant (via Docker)

### Setup
```bash
# 1. Clone the repo
git clone <your-repo-url>
cd pcp

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment variables
cd altibbi_chatbot
cp .env.example .env
# Edit .env with your API keys

# 4. Start databases with Docker
cd ..
docker-compose up -d

# 5. Run the chatbot
cd altibbi_chatbot
streamlit run app.py
```

Visit `http://localhost:8501` 🎉

### Optional: Run the Data Pipeline

```bash
# Scrape articles (warning: takes time!)
python pipeline/altibbi_scraper.py 1000  # Start with 1000

# Process and embed articles
python pipeline/production_embedding_pipeline.py
```

---

## 📚 Detailed Documentation

- **[Pipeline Documentation](pipeline/README.md)** - How the scraping and embedding works
- **[Chatbot Documentation](altibbi_chatbot/README.md)** - Architecture and features
- **[Prompts Guide](altibbi_chatbot/prompts/README.md)** - System prompts explained

---

## 🎯 What Makes This Special?

### It's End-to-End
Most RAG tutorials use pre-existing datasets. I built:
- ✅ The data collection pipeline
- ✅ The processing pipeline
- ✅ The AI system
- ✅ The user interface
- ✅ The deployment setup

### It's Production-Grade
This isn't tutorial code. It has:
- ✅ Error handling and retry logic
- ✅ Checkpoint/resume systems
- ✅ Progress tracking
- ✅ Batch processing for scale
- ✅ Docker containerization

### It Solves a Real Problem
This was built for actual use in a medical company, with:
- ✅ Arabic language support
- ✅ Source citations for trust
- ✅ Medical-specific validation
- ✅ Professional UI/UX

---

## 💭 Reflections

### What Went Well
- Successfully scraped 15,000+ articles without getting blocked
- Built a scalable pipeline that could handle thousands of articles
- Created a chatbot that actually gives useful, cited answers
- Learned a ton about production AI systems

### What Was Challenging
- Debugging async code (so many race conditions!)
- Handling Arabic text and RTL display
- Optimizing for speed vs accuracy
- Managing memory with large-scale processing

### What I'd Do Differently
- Start with better project structure (I refactored twice!)
- Write tests from the beginning (learned this the hard way)
- Document as I go, not after (did better as I acknowledged this fact)

---

## 🎓 For Students & Aspiring Developers

If you're reading this as a student or someone starting their journey:

**1. Real projects are messy** - and that's okay. My first commit was a mess. My final commit is still imperfect. Ship it anyway.

**2. Ask questions** - I wouldn't have finished without my mentors' help. Don't be afraid to ask "dumb" questions.

**3. Document everything** - Future you will thank present you. This README is proof.

**4. Break big problems into small wins** - I couldn't have built this in one go. I did it piece by piece.

**5. It's okay to not know** - I Googled everything. I used ChatGPT and claude. I read reddit posts. That's how you learn.

---

**Built with ☕, 💻, and a lot of learning**  
*If a random guy did it, so you can! ✨*
