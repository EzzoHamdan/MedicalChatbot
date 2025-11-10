# Altibbi RAG Chatbot

A medical question-answering chatbot that uses Retrieval-Augmented Generation (RAG) to provide accurate medical information based on Altibbi's knowledge base.

## 🚀 Key Features

- **RAG-Powered**: Combines vector search with GPT-4 mini for accurate, source-based answers
- **Medical Focus**: Specialized for medical questions with strict guidelines
- **Arabic Support**: Full Arabic language support with RTL display
- **Dual Vector DBs**: Compares Milvus and Qdrant databases side-by-side
- **Chat History**: MongoDB-backed conversation persistence
- **Modern UI**: Professional Streamlit interface with dark mode

## 📁 Project Structure

```
altibbi_chatbot/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── auth/
│   └── authentication.py           # User authentication
├── config/
│   ├── constants.py                # System prompts and constants
│   └── settings.py                 # Configuration management
├── core/
│   └── session_manager.py          # Session state management
├── src/
│   ├── chatbot_refactored.py       # Main chatbot orchestrator
│   ├── medical_classifier.py       # Medical query classification
│   ├── query_processor.py          # Query refinement engine
│   └── response_generator.py       # RAG response generation
├── ui/
│   ├── styles.py                   # UI styling
│   ├── components.py               # Reusable components
│   └── message_renderer.py         # Message display
└── utils/
    ├── vector_search_refactored.py # Vector search orchestrator
    ├── milvus_client.py            # Milvus operations
    ├── qdrant_client.py            # Qdrant operations
    └── mongodb_client.py           # Chat persistence
```

**Architecture:** Clean modular design with separation of concerns for maintainability and testing.

## 🛠️ Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   Create a `.env` file with:
   ```
   OPENAI_API_KEY=your_openai_key
   ALTIBBI_URL=http://your-embedding-server/embedding
   ALTIBBI_TOKEN=your_token
   MONGODB_URI=mongodb://localhost:27017/
   QDRANT_URL=http://your-qdrant-server:6333
   MILVUS_HOST=your-milvus-server
   MILVUS_PORT=19530
   APP_USERNAME=admin
   APP_PASSWORD=your_secure_password
   ```

3. **Run the application:**
   ```bash
   streamlit run app.py
   ```

Access at `http://localhost:8501`

## 🧠 How It Works

### 3-Layer Processing Pipeline

1. **Layer A - Medical Classification** (`medical_classifier.py`)
   - Validates if query is medical
   - Confidence scoring
   - Early rejection of non-medical queries

2. **Layer B - Query Refinement** (`query_processor.py`)
   - Refines vague queries with conversation context
   - Optimizes for better vector search
   - Maintains original intent

3. **Layer C - RAG Response** (`response_generator.py`)
   - Retrieves relevant documents from vector DBs
   - Generates contextual responses
   - Cites sources for transparency

### Database Comparison Mode
- Side-by-side comparison of Qdrant vs Milvus
- Independent context for each database
- Performance metrics and relevance scores

## 🎯 Key Features

### Medical Chatbot Rules
- ✅ Answers only medical questions
- ✅ Uses only information from provided documents
- ✅ Cites sources from Altibbi platform
- ✅ Advises consulting doctors for serious conditions
- ❌ Refuses non-medical questions
- ❌ Won't provide information not in the knowledge base

### UI Features
- Arabic RTL text support with proper formatting
- Real-time chat with smooth scrolling
- Database comparison view
- Chat history with MongoDB persistence
- Source document display with relevance scores
- Response statistics (tokens, time, documents)
- Dark mode optimized interface

## � Technical Stack

- **Frontend**: Streamlit with custom CSS
- **LLM**: OpenAI GPT-4 mini (temperature: 0.1)
- **Vector DBs**: Milvus & Qdrant
- **Embeddings**: Altibbi custom embedding API
- **Storage**: MongoDB for chat persistence
- **Language**: Python 3.10+

## � Documentation

- `README.md` - This file (quick reference)
- `MODULAR_ARCHITECTURE.md` - Detailed architecture documentation
- `.env.example` - Environment configuration template