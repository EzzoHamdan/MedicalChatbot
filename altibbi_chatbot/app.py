"""
Streamlit Frontend for Altibbi RAG Chatbot
User-friendly interface for medical question answering with database comparison
"""

import streamlit as st
import sys
import os
from typing import List, Dict, Any
import time
from datetime import datetime

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Manual .env loading as fallback
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

# Add paths for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

try:
    from src.chatbot_refactored import AltibbiChatBot
    from utils.vector_search_refactored import VectorSearch
    from utils.mongodb_client import MongoDBChatClient
    from utils.dashboard_stats import DashboardStats
    from utils.document_manager import DocumentManager
    from utils.document_processor import DocumentProcessor
    from utils.table_extractor import TableExtractor
except ImportError as e:
    st.error(f"Error importing modules: {e}")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Altibbi RAG System | Internal Demo",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced Custom CSS with dark mode and consistent soft color palette
st.markdown("""
<style>
    /* ========== Dark Mode Color Palette ========== */
    /* Primary: Soft Blue-Purple (#8B9CE6, #A8B5F5) */
    /* Secondary: Soft Teal (#7BC9C9, #9FE2E2) */
    /* Accent: Soft Coral (#F5A192, #FFB8A8) */
    /* Background: Dark Grays (#1A1D23, #2D3139) */
    /* Text: Light (#E2E8F0, #CBD5E0) */
    
    /* Global Styles - Dark Mode */
    .main {
        background-color: #1A1D23;
    }
    
    /* Streamlit specific overrides for dark mode */
    .stApp {
        background-color: #1A1D23;
    }
    
    /* Override default text colors */
    p, span, div, label {
        color: #E2E8F0 !important;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #F7FAFC !important;
    }
    
    /* Header Enhancement */
    .main-header {
        background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%);
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        box-shadow: 0 2px 8px rgba(139, 156, 230, 0.15);
    }
    
    .main-header h1 {
        color: #ffffff;
        margin: 0;
        font-size: 2rem;
        font-weight: 600;
    }
    
    .main-header p {
        color: rgba(255, 255, 255, 0.95);
        margin: 0.5rem 0 0 0;
        font-size: 1rem;
        font-weight: 400;
    }
    
    /* Chat Messages */
    .user-message {
        background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%);
        padding: 16px 20px;
        border-radius: 25px 25px 25px 5px;
        margin: 12px 0;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(139, 156, 230, 0.3);
        max-width: fit-content;
    }
    
    .user-message strong {
        display: block;
        font-size: 0.85rem;
        opacity: 0.95;
        margin-bottom: 6px;
        font-weight: 500;
        color: #ffffff !important;
        direction: rtl;
    }
    
    .user-message div {
        line-height: 1.6;
        color: #ffffff !important;
        direction: rtl;
        text-align: right;
        unicode-bidi: plaintext;
    }
    
    .bot-message {
        background: #2D3139;
        padding: 16px 20px;
        border-radius: 25px 5px 25px 25px;
        margin: 12px 0;
        border-right: 4px solid #7BC9C9;
        color: #E2E8F0;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }
    
    .bot-message strong {
        display: block;
        color: #7BC9C9 !important;
        font-size: 0.85rem;
        margin-bottom: 6px;
        font-weight: 600;
        direction: rtl;
    }
    
    .bot-message div {
        line-height: 1.7;
        color: #E2E8F0 !important;
        direction: rtl;
        text-align: right;
        unicode-bidi: plaintext;
    }
    
    /* Fix list items for RTL content */
    .bot-message ul {
        direction: rtl;
        text-align: right;
        padding-right: 2rem;
        padding-left: 0;
        margin: 0.8rem 0;
        list-style-position: inside;
    }
    
    .bot-message ol {
        direction: rtl;
        text-align: right;
        padding-right: 2rem;
        padding-left: 0;
        margin: 0.8rem 0;
        list-style-position: inside;
    }
    
    .bot-message li {
        direction: rtl;
        text-align: right;
        margin: 0.5rem 0;
        line-height: 1.8;
        color: #E2E8F0 !important;
    }
    
    .bot-message p {
        direction: rtl;
        text-align: right;
        margin: 0.5rem 0;
        line-height: 1.7;
        color: #E2E8F0 !important;
    }
    
    .user-message ul,
    .user-message ol {
        direction: rtl;
        text-align: right;
        padding-right: 2rem;
        padding-left: 0;
        margin: 0.8rem 0;
        list-style-position: inside;
    }
    
    .user-message li {
        direction: rtl;
        text-align: right;
        margin: 0.5rem 0;
        line-height: 1.8;
        color: #ffffff !important;
    }
    
    .user-message p {
        direction: rtl;
        text-align: right;
        margin: 0.5rem 0;
        line-height: 1.7;
        color: #ffffff !important;
    }
    
    /* Database Comparison Cards */
    .db-comparison-card {
        background: #2D3139;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        margin: 12px 0;
        border: 1px solid #3A3F4B;
        min-height: 400px;
    }
    
    .db-header-qdrant {
        background: linear-gradient(135deg, #FFB8A8 0%, #F5A192 100%);
        color: #ffffff;
        padding: 12px 16px;
        border-radius: 10px;
        margin-bottom: 16px;
        font-weight: 600;
        font-size: 0.95rem;
        box-shadow: 0 2px 4px rgba(245, 161, 146, 0.15);
    }
    
    .db-header-milvus {
        background: linear-gradient(135deg, #9FE2E2 0%, #7BC9C9 100%);
        color: #ffffff;
        padding: 12px 16px;
        border-radius: 10px;
        margin-bottom: 16px;
        font-weight: 600;
        font-size: 0.95rem;
        box-shadow: 0 2px 4px rgba(123, 201, 201, 0.15);
    }
    
    /* Stats Display */
    .stats-container {
        background: #1A1D23;
        border-radius: 10px;
        padding: 14px;
        margin-top: 12px;
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 12px;
        direction: rtl;
    }
    
    .stat-item {
        background: #2D3139;
        padding: 12px 14px;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
        border: 1px solid #3A3F4B;
        direction: rtl;
    }
    
    .stat-label {
        font-size: 0.75rem;
        color: #CBD5E0 !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-weight: 500;
        direction: ltr;
        text-align: center;
    }
    
    .stat-value {
        font-size: 1.25rem;
        font-weight: 600;
        color: #F7FAFC !important;
        margin-top: 5px;
        direction: ltr;
        text-align: center;
    }
    
    /* Source Cards */
    .source-card {
        background: #1A1D23;
        border-left: 3px solid #A8B5F5;
        padding: 14px;
        border-radius: 8px;
        margin: 10px 0;
        border: 1px solid #3A3F4B;
    }
    
    .source-card p {
        direction: rtl;
        text-align: right;
        unicode-bidi: plaintext;
    }
    
    .source-title {
        font-weight: 600;
        color: #F7FAFC !important;
        margin-bottom: 6px;
        font-size: 0.95rem;
    }
    
    .source-score {
        display: inline-block;
        background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%);
        color: #ffffff;
        padding: 4px 10px;
        border-radius: 14px;
        font-size: 0.8rem;
        margin-bottom: 6px;
        font-weight: 500;
    }
    
    /* Refinement Badge */
    .refinement-badge {
        background: linear-gradient(135deg, #FFD6A5 0%, #FFBE7B 100%);
        color: #664D03 !important;
        padding: 10px 16px;
        border-radius: 20px;
        font-size: 0.875rem;
        box-shadow: 0 2px 4px rgba(255, 190, 123, 0.2);
        font-weight: 500;
        max-width: fit-content;
    }
    
    /* Warning Badge */
    .warning-badge {
        background: #FFF4E6;
        color: #8B5A00;
        padding: 10px 16px;
        border-radius: 10px;
        margin: 10px 0;
        display: inline-block;
        border: 1px solid #FFE0B2;
        font-weight: 500;
        direction: rtl;
        text-align: right;
        unicode-bidi: plaintext;
    }
    
    /* Welcome Screen */
    .welcome-container {
        text-align: center;
        padding: 3rem 2rem;
        background: #2D3139;
        border-radius: 12px;
        margin: 2rem auto;
        max-width: 600px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        border: 1px solid #3A3F4B;
    }
    
    .welcome-container h3 {
        color: #F7FAFC !important;
        margin-bottom: 1rem;
    }
    
    .welcome-container p {
        color: #CBD5E0 !important;
        line-height: 1.6;
    }
    
    /* Sidebar Enhancement */
    .css-1d391kg {
        background-color: #2D3139;
    }
    
    [data-testid="stSidebar"] {
        background-color: #2D3139;
    }
    
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #E2E8F0 !important;
    }
    
    /* Button Styling */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.3s ease;
        border: 1px solid #3A3F4B;
        background-color: #2D3139;
        color: #E2E8F0 !important;
    }
    
    .stButton>button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(139, 156, 230, 0.3);
        border-color: #A8B5F5;
        background-color: #3A3F4B;
    }
    
    /* Input Styling */
    .stTextInput>div>div>input {
        border-radius: 8px;
        border: 2px solid #3A3F4B;
        padding: 12px;
        color: #E2E8F0 !important;
        background-color: #2D3139 !important;
    }
    
    .stTextInput>div>div>input:focus {
        border-color: #A8B5F5;
        box-shadow: 0 0 0 3px rgba(168, 181, 245, 0.2);
    }
    
    .stTextInput>div>div>input::placeholder {
        color: #718096 !important;
    }
    
    /* Text input labels */
    .stTextInput label {
        color: #E2E8F0 !important;
    }
    
    /* Expander Styling */
    .streamlit-expanderHeader {
        background-color: #2D3139;
        border-radius: 8px;
        color: #E2E8F0 !important;
    }
    
    /* Metric Styling */
    [data-testid="stMetricValue"] {
        color: #F7FAFC !important;
    }
    
    [data-testid="stMetricLabel"] {
        color: #CBD5E0 !important;
    }
    
    /* Caption Styling */
    .stCaption {
        color: #CBD5E0 !important;
    }
    
    /* Slider styling */
    .stSlider [data-baseweb="slider"] {
    }
    
    /* Checkbox styling */
    .stCheckbox label {
        color: #E2E8F0 !important;
    }
    
    /* ========== Chat Input Styling - Target Floating Container ========== */
    
    /* Main floating container - remove background, adjust padding */
    .stChatFloatingInputContainer {
        background-color: transparent !important;
        background: transparent !important;
        padding-bottom: 2rem !important;
        padding-top: 1rem !important;
        border-top: 1px solid #3A3F4B !important;
    }
    
    /* Alternative class names for the floating container */
    [class*="stChatFloatingInputContainer"],
    [class*="st-emotion-cache"][class*="e1d2x3se2"] {
        background-color: transparent !important;
        background: transparent !important;
    }
    
    /* Chat input inner container */
    .stChatInputContainer {
        background-color: #2D3139 !important;
        border: 2px solid #3A3F4B !important;
        border-radius: 12px !important;
    }
    
    /* Target emotion cache classes */
    [class*="stChatInputContainer"],
    [data-testid="stChatInput"] {
        background-color: #2D3139 !important;
    }
    
    /* Textarea styling */
    .stChatInput textarea,
    [data-testid="stChatInput"] {
        background-color: #2D3139 !important;
        color: #E2E8F0 !important;
        border: none !important;
        caret-color: #A8B5F5 !important;
    }
    
    .stChatInput textarea::placeholder,
    [data-testid="stChatInput"]::placeholder {
        color: #718096 !important;
    }
    
    /* Focus state for container */
    .stChatInputContainer:focus-within,
    [class*="stChatInputContainer"]:focus-within {
        border-color: #A8B5F5 !important;
        box-shadow: 0 0 0 3px rgba(168, 181, 245, 0.2) !important;
    }
    
    /* Base input div */
    [data-baseweb="base-input"] {
        background-color: #2D3139 !important;
    }
    
    /* Textarea wrapper */
    [data-baseweb="textarea"] {
        background-color: #2D3139 !important;
        border: none !important;
    }
    
    /* Send button styling */
    .stChatInput button,
    [class*="e1d2x3se3"] button {
        background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        transition: all 0.3s ease !important;
    }
    
    .stChatInput button:hover:not(:disabled),
    [class*="e1d2x3se3"] button:hover:not(:disabled) {
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 12px rgba(139, 156, 230, 0.4) !important;
    }
    
    .stChatInput button:active:not(:disabled),
    [class*="e1d2x3se3"] button:active:not(:disabled) {
        transform: translateY(0) !important;
    }
    
    /* Button disabled state */
    .stChatInput button:disabled,
    [class*="e1d2x3se3"] button:disabled {
        background: #3A3F4B !important;
        opacity: 0.5 !important;
    }
</style>
""", unsafe_allow_html=True)

def check_authentication():
    """Check if user is authenticated"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    return st.session_state.authenticated

def show_login_page():
    """Display professional login page"""
    # Center the login form
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style='background: #2D3139; padding: 3rem; border-radius: 12px; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4); border: 1px solid #3A3F4B;'>
            <div style='text-align: center; margin-bottom: 2rem;'>
                <h2 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.3rem; margin-top: 3rem;'>Altibbi RAG System</h2>
                <p style='color: #CBD5E0; font-size: 0.95rem;'>Internal Demo & Testing Platform</p>
            </div>
        """, unsafe_allow_html=True)
        
        # Custom styled inputs for login
        st.markdown("""
        <style>
            /* Login page specific input styling */
            div[data-testid="stForm"] .stTextInput label {
                color: #CBD5E0 !important;
                font-weight: 500;
            }
        </style>
        """, unsafe_allow_html=True)
        
        username = st.text_input("👤 Username", placeholder="Enter your username", key="login_username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter your password", key="login_password")
        
        col_a, col_b, col_c = st.columns([1, 2, 1])
        with col_b:
            if st.button("🚀 Login", use_container_width=True):
                stored_username = os.getenv('APP_USERNAME')
                stored_password = os.getenv('APP_PASSWORD')
                
                if stored_username and stored_password and username == stored_username and password == stored_password:
                    st.session_state.authenticated = True
                    st.success("✅ Login successful! Redirecting...")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials. Please try again.")
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("""
        <div style='text-align: center; margin-top: 2rem; color: #CBD5E0; font-size: 0.85rem;'>
            <p style='color: #CBD5E0 !important;'>For internal use only • Demo Environment</p>
        </div>
        """, unsafe_allow_html=True)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'chatbot' not in st.session_state:
    st.session_state.chatbot = None

if 'chatbot_qdrant' not in st.session_state:
    st.session_state.chatbot_qdrant = None

if 'chatbot_milvus' not in st.session_state:
    st.session_state.chatbot_milvus = None

if 'vector_search' not in st.session_state:
    st.session_state.vector_search = None

if 'initialized' not in st.session_state:
    st.session_state.initialized = False

if 'comparison_mode' not in st.session_state:
    st.session_state.comparison_mode = False

if 'processing_query' not in st.session_state:
    st.session_state.processing_query = False

if 'mongodb_client' not in st.session_state:
    st.session_state.mongodb_client = None

if 'current_chat_id' not in st.session_state:
    st.session_state.current_chat_id = None

if 'chat_list' not in st.session_state:
    st.session_state.chat_list = []

if 'current_page' not in st.session_state:
    st.session_state.current_page = 'homepage'

if 'document_manager' not in st.session_state:
    st.session_state.document_manager = None

if 'document_processor' not in st.session_state:
    st.session_state.document_processor = None

if 'current_document_id' not in st.session_state:
    st.session_state.current_document_id = None

if 'document_list' not in st.session_state:
    st.session_state.document_list = []

if 'table_extractor' not in st.session_state:
    st.session_state.table_extractor = None

if 'extracted_table_data' not in st.session_state:
    st.session_state.extracted_table_data = None

if 'extracted_table_headers' not in st.session_state:
    st.session_state.extracted_table_headers = None

if 'extracted_table_metadata' not in st.session_state:
    st.session_state.extracted_table_metadata = None

def initialize_components():
    """Initialize chatbot and vector search components"""
    try:
        with st.spinner('Initializing system...'):
            openai_key = os.getenv('OPENAI_API_KEY') or st.session_state.get('openai_key')
            altibbi_url = os.getenv('ALTIBBI_URL') or st.session_state.get('altibbi_url')
            altibbi_token = os.getenv('ALTIBBI_TOKEN') or st.session_state.get('altibbi_token')
            qdrant_api_key = os.getenv('QDRANT_API_KEY') or st.session_state.get('qdrant_api_key')
            mongodb_uri = os.getenv('MONGODB_URI') or st.session_state.get('mongodb_uri', 'mongodb://localhost:27017/')
            
            if not openai_key:
                st.error("OpenAI API key required")
                return False
            
            if not altibbi_url or not altibbi_token:
                st.warning("Embedding API not configured. Working without database search.")
            
            # Clear proxy environment variables
            proxy_vars = ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']
            for var in proxy_vars:
                if var in os.environ:
                    del os.environ[var]
            
            # Initialize MongoDB client
            try:
                st.session_state.mongodb_client = MongoDBChatClient(connection_string=mongodb_uri)
                if st.session_state.mongodb_client.is_connected():
                    # Auto-load chat list after MongoDB connection
                    load_chat_list()
                else:
                    st.warning("⚠️ MongoDB not available - chat history disabled")
            except Exception as e:
                st.warning(f"⚠️ MongoDB connection failed: {e}")
                st.session_state.mongodb_client = None
            
            # Initialize Document Manager
            try:
                st.session_state.document_manager = DocumentManager(connection_string=mongodb_uri)
                if not st.session_state.document_manager.is_connected():
                    st.warning("⚠️ Document manager not available")
            except Exception as e:
                st.warning(f"⚠️ Document manager initialization failed: {e}")
                st.session_state.document_manager = None
            
            # Initialize Document Processor and Table Extractor
            try:
                from openai import OpenAI
                # Initialize OpenAI client the same way as chatbot
                try:
                    import httpx
                    http_client = httpx.Client()
                    openai_client = OpenAI(api_key=openai_key, http_client=http_client)
                except Exception:
                    openai_client = OpenAI(api_key=openai_key)
                
                st.session_state.document_processor = DocumentProcessor(client=openai_client)
                st.session_state.table_extractor = TableExtractor(client=openai_client)
            except Exception as e:
                st.warning(f"⚠️ Document processor initialization failed: {e}")
                st.session_state.document_processor = None
                st.session_state.table_extractor = None
            
            # Initialize chatbot instances
            try:
                st.session_state.chatbot = AltibbiChatBot(api_key=openai_key)
                st.session_state.chatbot_qdrant = AltibbiChatBot(api_key=openai_key)
                st.session_state.chatbot_milvus = AltibbiChatBot(api_key=openai_key)
            except Exception as e:
                st.error(f"Chatbot initialization failed: {e}")
                return False
            
            # Initialize vector search
            if altibbi_url and altibbi_token:
                try:
                    st.session_state.vector_search = VectorSearch(
                        altibbi_url=altibbi_url,
                        altibbi_token=altibbi_token,
                        qdrant_api_key=qdrant_api_key
                    )
                except Exception as e:
                    st.error(f"Vector search initialization failed: {e}")
                    return False
            
            st.session_state.initialized = True
            return True
            
    except Exception as e:
        st.error(f"System initialization error: {e}")
        return False

def format_message_content(content: str) -> str:
    """
    Format message content to handle bullet points and line breaks properly
    Converts plain text bullets (•) to proper HTML structure
    """
    import re
    
    # Split content into lines
    lines = content.split('\n')
    formatted_lines = []
    in_list = False
    
    for line in lines:
        line = line.strip()
        
        # Check if line starts with bullet point
        if line.startswith('•'):
            if not in_list:
                # Start a list
                formatted_lines.append('<ul style="margin: 0.5rem 0; padding-right: 1.5rem; list-style-type: disc;">')
                in_list = True
            # Add list item (remove the • and add proper HTML)
            item_text = line[1:].strip()  # Remove the bullet
            formatted_lines.append(f'<li style="margin: 0.3rem 0; text-align: right; direction: rtl;">{item_text}</li>')
        else:
            # Close list if we were in one
            if in_list:
                formatted_lines.append('</ul>')
                in_list = False
            
            # Add regular paragraph
            if line:
                formatted_lines.append(f'<p style="margin: 0.5rem 0; line-height: 1.7;">{line}</p>')
            else:
                formatted_lines.append('<br>')
    
    # Close list if still open
    if in_list:
        formatted_lines.append('</ul>')
    
    return ''.join(formatted_lines)


def display_chat_message(message: Dict[str, Any], is_user: bool = True, db_type: str = None):
    """Display a chat message with enhanced professional styling"""
    
    if is_user:
        # Format user messages too (in case they use bullets)
        formatted_content = format_message_content(message['content'])
        
        st.markdown(f"""
        <div class="user-message">
            <div style="margin-top: 5px;">{formatted_content}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Determine database icon and name
        if db_type == "qdrant":
            db_icon = "🔴"
            db_name = "Qdrant DB"
        elif db_type == "milvus":
            db_icon = "🔵"
            db_name = "Milvus DB"
        else:
            db_icon = "🤖"
            db_name = "Assistant"
        
        # Format the content to handle bullets properly
        formatted_content = format_message_content(message['content'])
        
        st.markdown(f"""
        <div class="bot-message">
            <strong>{db_icon} {db_name}</strong>
            <div style="margin-top: 8px; line-height: 1.6;">{formatted_content}</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Show statistics if available
        if message.get('stats'):
            stats = message['stats']
            
            # Check if we have new enhanced stats format
            if isinstance(stats, dict) and 'tokens' in stats and 'cost' in stats:
                # New enhanced format - simplified to 3 stats
                tokens = stats.get('tokens', {})
                cost = stats.get('cost', {})
                
                st.markdown("""
                <div class="stats-container">
                    <div class="stat-item">
                        <div class="stat-label">Response Time</div>
                        <div class="stat-value">{:.2f}s</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Total Tokens</div>
                        <div class="stat-value">{:,}</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Total Cost</div>
                        <div class="stat-value">${:.6f}</div>
                    </div>
                </div>
                """.format(
                    stats.get('response_time', 0) if 'response_time' in stats else 0,
                    tokens.get('total_tokens', 0),
                    cost.get('total_cost', 0)
                ), unsafe_allow_html=True)
            else:
                # Old format - backward compatibility
                st.markdown("""
                <div class="stats-container">
                    <div class="stat-item">
                        <div class="stat-label">Response Time</div>
                        <div class="stat-value">{:.2f}s</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Tokens Used</div>
                        <div class="stat-value">{}</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Documents</div>
                        <div class="stat-value">{}</div>
                    </div>
                </div>
                """.format(
                    stats.get('response_time', 0),
                    stats.get('tokens_used', 0),
                    stats.get('documents_used', 0)
                ), unsafe_allow_html=True)
        
        # Show sources if available
        if message.get('sources'):
            with st.expander(f"📚 View {len(message['sources'])} Sources - {db_name}", expanded=False):
                for i, doc in enumerate(message['sources'], 1):
                    st.markdown(f"""
                    <div class="source-card">
                        <div class="source-title">📄 Source {i}: {doc.get('title', 'N/A')}</div>
                        <span class="source-score">Relevance: {doc.get('score', 0):.3f}</span>
                        <p style="margin-top: 8px; color: #CBD5E0 !important; font-size: 0.9rem;">
                            {doc.get('content', '')[:150]}...
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

def process_question_with_db_comparison(user_question: str, top_k: int = 10):
    """Process question and generate separate responses from each database with individual conversation contexts"""
    
    if not st.session_state.vector_search:
        st.error("Vector search not initialized")
        return None, None
    
    results = {}
    
    # Process each database separately with its own chatbot instance
    for db_name in ['qdrant', 'milvus']:
        try:
            # Get the appropriate chatbot instance
            if db_name == 'qdrant':
                chatbot_instance = st.session_state.chatbot_qdrant
            else:
                chatbot_instance = st.session_state.chatbot_milvus
            
            with st.spinner(f'Processing {db_name}...'):
                # Step 1: Check if query is medical and refine if needed
                # (Now optimized: checks medical status BEFORE refinement)
                refinement_result = chatbot_instance.get_refined_query(user_question)
                
                # Check if query is medical (detected before refinement in Layer A)
                if not refinement_result.get("is_medical", True):
                    results[db_name] = {
                        'role': 'assistant',
                        'content': "أنا مساعد طبي متخصص في الإجابة على الأسئلة الطبية فقط. سؤالك يبدو أنه غير متعلق بالمجال الطبي أو الصحي. من فضلك اسأل عن موضوع متعلق بالصحة أو الطب.",
                        'sources': [],
                        'refined_query_info': refinement_result,
                        'skipped_rag': True
                    }
                    continue
                
                # Extract the refined query string
                refined_query = refinement_result.get("refined_query", user_question)
                
                # Step 2: Get query vector using refined query
                query_vector = st.session_state.vector_search.get_user_query_vector(refined_query)
                
                if not query_vector:
                    st.error(f"Failed to convert question to vector for {db_name}")
                    continue
                
                # Step 3: Get documents from specific database
                if db_name == 'qdrant':
                    documents = st.session_state.vector_search.search_similar_documents_qdrant(query_vector, top_k)
                else:
                    documents = st.session_state.vector_search.search_similar_documents_milvus(query_vector, top_k)
                
                # Add source information to documents
                for doc in documents:
                    doc['source'] = db_name
                
                # Step 4: Generate response using documents from this database only
                if documents:
                    # Use skip_refinement since we already refined the query for search
                    response_data = chatbot_instance.generate_response(
                        user_question, 
                        documents,
                        skip_refinement=True
                    )
                    
                    if response_data['success']:
                        results[db_name] = {
                            'role': 'assistant',
                            'content': response_data['response'],
                            'sources': documents,
                            'refined_query_info': refinement_result,
                            'stats': response_data.get('stats', {
                                'response_time': response_data.get('response_time', 0),
                                'documents_used': len(documents),
                                'tokens': {'input_tokens': 0, 'output_tokens': 0, 'cached_tokens': 0, 'total_tokens': 0},
                                'cost': {'input_cost': 0, 'cached_cost': 0, 'output_cost': 0, 'total_cost': 0},
                                'total_calls': 0
                            })
                        }
                        
                        # Add response_time and documents_used if not in stats
                        if 'response_time' not in results[db_name]['stats']:
                            results[db_name]['stats']['response_time'] = response_data.get('response_time', 0)
                        if 'documents_used' not in results[db_name]['stats']:
                            results[db_name]['stats']['documents_used'] = len(documents)
                    else:
                        results[db_name] = {
                            'role': 'assistant',
                            'content': f"Error getting results from {db_name}: {response_data.get('error', 'Unknown error')}",
                            'sources': [],
                            'stats': {
                                'response_time': 0, 
                                'documents_used': 0,
                                'tokens': {'input_tokens': 0, 'output_tokens': 0, 'cached_tokens': 0, 'total_tokens': 0},
                                'cost': {'input_cost': 0, 'cached_cost': 0, 'output_cost': 0, 'total_cost': 0},
                                'total_calls': 0
                            }
                        }
                else:
                    results[db_name] = {
                        'role': 'assistant',
                        'content': f"No relevant results found in {db_name}",
                        'sources': [],
                        'stats': {
                            'response_time': 0, 
                            'documents_used': 0,
                            'tokens': {'input_tokens': 0, 'output_tokens': 0, 'cached_tokens': 0, 'total_tokens': 0},
                            'cost': {'input_cost': 0, 'cached_cost': 0, 'output_cost': 0, 'total_cost': 0},
                            'total_calls': 0
                        }
                    }
        
        except Exception as e:
            st.error(f"Error processing {db_name}: {str(e)}")
            results[db_name] = {
                'role': 'assistant',
                'content': f"Error processing {db_name}: {str(e)}",
                'sources': [],
                'stats': {'response_time': 0, 'tokens_used': 0, 'documents_used': 0}
            }
    
    return results.get('qdrant'), results.get('milvus')

def load_chat_list():
    """Load list of chats from MongoDB"""
    if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
        st.session_state.chat_list = st.session_state.mongodb_client.get_all_chats()
    else:
        st.session_state.chat_list = []

def create_new_chat(first_message: str = ""):
    """Create a new chat session - only if current chat is not empty"""
    # Check if current chat is empty
    if st.session_state.current_chat_id and len(st.session_state.chat_history) == 0:
        # Already in an empty chat, don't create a new one
        return st.session_state.current_chat_id
    
    if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
        chat_id = st.session_state.mongodb_client.create_chat(first_message)
        if chat_id:
            st.session_state.current_chat_id = chat_id
            st.session_state.chat_history = []
            # Reset all chatbot conversations
            if st.session_state.chatbot:
                st.session_state.chatbot.reset_conversation()
            if st.session_state.chatbot_qdrant:
                st.session_state.chatbot_qdrant.reset_conversation()
            if st.session_state.chatbot_milvus:
                st.session_state.chatbot_milvus.reset_conversation()
            load_chat_list()
            return chat_id
    return None

def load_chat(chat_id: str):
    """Load a specific chat from MongoDB"""
    if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
        chat = st.session_state.mongodb_client.get_chat(chat_id)
        if chat:
            st.session_state.current_chat_id = chat_id
            st.session_state.chat_history = chat.get('messages', [])
            
            # Reset all chatbot conversations
            if st.session_state.chatbot:
                st.session_state.chatbot.reset_conversation()
            if st.session_state.chatbot_qdrant:
                st.session_state.chatbot_qdrant.reset_conversation()
            if st.session_state.chatbot_milvus:
                st.session_state.chatbot_milvus.reset_conversation()
            
            # Rebuild conversation history for chatbots
            for message in st.session_state.chat_history:
                if message['role'] == 'user':
                    # Add user message to all chatbot instances
                    if st.session_state.chatbot:
                        st.session_state.chatbot.conversation_history.append({
                            "role": "user",
                            "content": message['content']
                        })
                    if st.session_state.chatbot_qdrant:
                        st.session_state.chatbot_qdrant.conversation_history.append({
                            "role": "user",
                            "content": message['content']
                        })
                    if st.session_state.chatbot_milvus:
                        st.session_state.chatbot_milvus.conversation_history.append({
                            "role": "user",
                            "content": message['content']
                        })
                elif message['role'] == 'assistant':
                    # Add assistant response to main chatbot
                    if st.session_state.chatbot:
                        st.session_state.chatbot.conversation_history.append({
                            "role": "assistant",
                            "content": message['content']
                        })
                elif message['role'] == 'comparison':
                    # Add comparison responses to respective chatbots
                    if st.session_state.chatbot_qdrant and 'qdrant' in message:
                        st.session_state.chatbot_qdrant.conversation_history.append({
                            "role": "assistant",
                            "content": message['qdrant']['content']
                        })
                    if st.session_state.chatbot_milvus and 'milvus' in message:
                        st.session_state.chatbot_milvus.conversation_history.append({
                            "role": "assistant",
                            "content": message['milvus']['content']
                        })
            
            return True
    return False

def save_message_to_db(message: Dict[str, Any]):
    """Save a message to the current chat in MongoDB"""
    if (st.session_state.mongodb_client and 
        st.session_state.mongodb_client.is_connected() and 
        st.session_state.current_chat_id):
        return st.session_state.mongodb_client.add_message(
            st.session_state.current_chat_id, 
            message
        )
    return False

def delete_chat(chat_id: str):
    """Soft delete a chat"""
    if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
        success = st.session_state.mongodb_client.soft_delete_chat(chat_id)
        if success:
            load_chat_list()
            # If deleted chat was current, clear it
            if st.session_state.current_chat_id == chat_id:
                st.session_state.current_chat_id = None
                st.session_state.chat_history = []
                if st.session_state.chatbot:
                    st.session_state.chatbot.reset_conversation()
                if st.session_state.chatbot_qdrant:
                    st.session_state.chatbot_qdrant.reset_conversation()
                if st.session_state.chatbot_milvus:
                    st.session_state.chatbot_milvus.reset_conversation()
            return True
    return False


def show_homepage():
    """Display the homepage with four main buttons"""
        
    # Create a centered container for the buttons
    col1, col2, col3 = st.columns([1, 3, 1])
    
    with col2:
        st.markdown("""
        <div style='text-align: center; margin-top: 3rem;'>
            <h1 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.5rem; padding: 0;'>Altibbi RAG System</h1>
            <p style='color: #CBD5E0; font-size: 1.1rem;'>Medical Information Management Platform</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Custom CSS for big buttons
        st.markdown("""
        <style>
            .big-button {
                background: linear-gradient(135deg, #2D3139 0%, #3A3F4B 100%);
                border: 2px solid #A8B5F5;
                border-radius: 16px;
                padding: 2.5rem;
                margin: 1rem 0;
                text-align: center;
                cursor: pointer;
                transition: all 0.3s ease;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
            }
            
            .big-button:hover {
                transform: translateY(-4px);
                box-shadow: 0 8px 24px rgba(168, 181, 245, 0.3);
                border-color: #8B9CE6;
                background: linear-gradient(135deg, #3A3F4B 0%, #2D3139 100%);
            }
            
            .big-button-icon {
                font-size: 3.5rem;
                margin-bottom: 1rem;
            }
            
            .big-button-title {
                font-size: 1.8rem;
                font-weight: 600;
                color: #F7FAFC !important;
                margin-bottom: 0.5rem;
            }
            
            .big-button-desc {
                font-size: 1rem;
                color: #CBD5E0 !important;
            }
            
            div.row-widget.stButton > button {
                width: 100%;
                height: auto;
                padding: 2.5rem;
                background: linear-gradient(135deg, #2D3139 0%, #3A3F4B 100%);
                border: 2px solid #A8B5F5;
                border-radius: 16px;
                font-size: 1.1rem;
            }
            
            div.row-widget.stButton > button:hover {
                transform: translateY(-4px);
                box-shadow: 0 8px 24px rgba(168, 181, 245, 0.3);
                border-color: #8B9CE6;
            }
        </style>
        """, unsafe_allow_html=True)
        
        # Create 2x2 grid for the buttons
        row1_col1, row1_col2 = st.columns(2)
        row2_col1, row2_col2 = st.columns(2)
        
        with row1_col1:
            if st.button("💬\n\n**Chat**\n\nInteractive Medical Q&A", use_container_width=True, key="btn_chat"):
                st.session_state.current_page = 'chat'
                st.rerun()
        
        with row1_col2:
            if st.button("📊\n\n**Dashboard**\n\nAnalytics & Insights", use_container_width=True, key="btn_dashboard"):
                st.session_state.current_page = 'dashboard'
                st.rerun()
        
        with row2_col1:
            if st.button("📤\n\n**Upload Content**\n\nAdd Medical Documents", use_container_width=True, key="btn_upload"):
                st.session_state.current_page = 'upload'
                st.rerun()
        
        with row2_col2:
            if st.button("🔍\n\n**Info Extraction**\n\nExtract Key Information", use_container_width=True, key="btn_extract"):
                st.session_state.current_page = 'extract'
                st.rerun()
        
        # Footer
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='text-align: center; color: #718096; font-size: 0.9rem;'>
            <p>Internal Demo v2.0 • For authorized users only</p>
        </div>
        """, unsafe_allow_html=True)


def show_chat_interface():
    """Display the chat interface (existing functionality)"""
    # Back button to homepage
    if st.button("⬅️ Back to Homepage", key="back_to_home"):
        st.session_state.current_page = 'homepage'
        st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Enhanced sidebar with better organization
    with st.sidebar:
        # MongoDB Chat History Section
        st.markdown("### 💬 Chat History")
        
        # MongoDB status
        if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
            stats = st.session_state.mongodb_client.get_statistics()
            st.success(f"✅ MongoDB ({stats['active_chats']} chats)")
            
            # New Chat Button (clears current conversation)
            if st.button("➕ New Chat", use_container_width=True):
                st.session_state.chat_history = []
                st.session_state.current_chat_id = None
                if st.session_state.chatbot:
                    st.session_state.chatbot.reset_conversation()
                if st.session_state.chatbot_qdrant:
                    st.session_state.chatbot_qdrant.reset_conversation()
                if st.session_state.chatbot_milvus:
                    st.session_state.chatbot_milvus.reset_conversation()
                st.rerun()
            
            # Load chat list if not loaded
            if not st.session_state.chat_list:
                load_chat_list()
            
            # Display chat list
            if st.session_state.chat_list:
                st.markdown("#### Recent Chats")
                
                for chat in st.session_state.chat_list:
                    chat_id = chat['_id']
                    is_current = chat_id == st.session_state.current_chat_id
                    
                    # Chat item container
                    with st.container():
                        col1, col2 = st.columns([4, 1])
                        
                        with col1:
                            # Chat button with highlight for current chat
                            button_label = f"{'🟢 ' if is_current else ''}{chat['title'][:40]}"
                            if st.button(
                                button_label,
                                key=f"chat_{chat_id}",
                                use_container_width=True,
                                type="primary" if is_current else "secondary"
                            ):
                                if load_chat(chat_id):
                                    st.rerun()
                        
                        with col2:
                            # Delete button
                            if st.button("🗑️", key=f"del_{chat_id}", use_container_width=True):
                                if delete_chat(chat_id):
                                    st.rerun()
                        
                        # Show chat info
                        st.caption(f"📅 {chat['updated_at'].strftime('%m/%d %H:%M') if 'updated_at' in chat else 'N/A'}")
            else:
                st.info("No chats yet. Start a new conversation!")
        else:
            st.warning("⚠️ MongoDB Disconnected")
            st.caption("Chat history not available")
        
        st.markdown("---")
        st.markdown("### ⚙️ Configuration")
        
        # Load configuration
        openai_key = os.getenv('OPENAI_API_KEY')
        altibbi_url = os.getenv('ALTIBBI_URL')
        altibbi_token = os.getenv('ALTIBBI_TOKEN')
        qdrant_api_key = os.getenv('QDRANT_API_KEY')
        
        # System status indicator
        if all([openai_key, altibbi_url, altibbi_token]):
            st.success("✅ All Services Connected")
        else:
            st.error("❌ Missing Configuration")
            if not openai_key:
                st.warning("⚠️ OpenAI API key missing")
            if not altibbi_url or not altibbi_token:
                st.warning("⚠️ Embedding API not configured")
        
        st.session_state.openai_key = openai_key
        st.session_state.altibbi_url = altibbi_url
        st.session_state.altibbi_token = altibbi_token
        st.session_state.qdrant_api_key = qdrant_api_key
        
        st.markdown("---")
        st.markdown("### 🎛️ Query Settings")
        
        comparison_mode = st.checkbox(
            "🔄 Compare Databases", 
            value=st.session_state.comparison_mode,
            help="Enable side-by-side comparison of Qdrant vs Milvus results"
        )
        st.session_state.comparison_mode = comparison_mode
        
        top_k = st.slider(
            "📊 Results per Database", 
            min_value=1, 
            max_value=20, 
            value=10,
            help="Number of documents to retrieve from each database"
        )
        st.session_state.top_k = top_k
        
        st.markdown("---")
        st.markdown("### 🚀 System Control")
        
        # System status (auto-initialized, no manual button needed)
        if st.session_state.initialized:
            st.success("🟢 System Active")
        else:
            st.warning("🟡 Initializing...")
        
        st.markdown("---")
        st.markdown("### 📊 Session Info")
        st.metric("Messages", len(st.session_state.chat_history))
        if st.session_state.current_chat_id:
            st.caption(f"Chat ID: {st.session_state.current_chat_id[:8]}...")
        st.caption("Internal Demo v2.0")
        
        # Logout button at the bottom
        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            st.session_state.authenticated = False
            st.rerun()
    
    # Display chat history
    for message in st.session_state.chat_history:
        if message['role'] == 'user':
            display_chat_message({'content': message['content']}, is_user=True)
        elif message['role'] == 'comparison':
            st.markdown("### 🔄 Database Comparison Results")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown('<div class="db-header-qdrant">🔴 Qdrant Database</div>', unsafe_allow_html=True)
                display_chat_message(message['qdrant'], is_user=False, db_type="qdrant")
                st.markdown('</div>', unsafe_allow_html=True)
            with col2:
                st.markdown('<div class="db-header-milvus">🔵 Milvus Database</div>', unsafe_allow_html=True)
                display_chat_message(message['milvus'], is_user=False, db_type="milvus")
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            display_chat_message(message, is_user=False)
    
    # Get comparison_mode and top_k from sidebar values
    comparison_mode = st.session_state.comparison_mode
    top_k = st.session_state.get('top_k', 10)
    
    # Chat input using Streamlit's native chat_input (automatically pinned at bottom)
    user_question = st.chat_input("💬 Ask your medical question here... (e.g., What are the symptoms of diabetes?)")
    
    # Process the question when user submits
    if user_question and user_question.strip():
        if not st.session_state.initialized:
            st.error("❌ Initialize system first")
            return
        
        # Create new chat if none exists
        if not st.session_state.current_chat_id:
            create_new_chat(user_question)
        
        # Set processing flag to hide header
        st.session_state.processing_query = True
        
        # Check if this is the first message in the chat (to update title)
        is_first_message = len(st.session_state.chat_history) == 0
        
        # Add user message to chat history (preserve conversation context)
        user_message = {
            'role': 'user',
            'content': user_question
        }
        st.session_state.chat_history.append(user_message)
        
        # Save user message to MongoDB
        save_message_to_db(user_message)
        
        # Update chat title with first user message
        if is_first_message and st.session_state.current_chat_id:
            if st.session_state.mongodb_client and st.session_state.mongodb_client.is_connected():
                # Create a concise title from the question (max 50 chars)
                title = user_question[:47] + "..." if len(user_question) > 50 else user_question
                st.session_state.mongodb_client.update_chat_title(st.session_state.current_chat_id, title)
                # Reload chat list to show updated title
                load_chat_list()
        
        # Display user message immediately
        display_chat_message({'content': user_question}, is_user=True)
        
        # Get refined query first to show badge before processing (for both modes)
        refined_query = user_question
        refinement_result = None
        
        # Use the appropriate chatbot for refinement
        chatbot_to_use = st.session_state.chatbot_qdrant if comparison_mode and st.session_state.chatbot_qdrant else st.session_state.chatbot
        
        if chatbot_to_use:
            try:
                refinement_result = chatbot_to_use.get_refined_query(user_question)
                refined_query = refinement_result.get("refined_query", user_question)
                is_medical = refinement_result.get("is_medical", True)
                
                # Show non-medical warning if detected
                if not is_medical:
                    st.warning("⚠️ Non-Medical Query Detected - Skipping RAG Search")
                # Show refinement badge if query was refined
                elif refined_query != user_question:
                    st.markdown(f"""
                    <div class="refinement-badge">
                        🔍 Refined Search: "{refined_query}"
                    </div>
                    """, unsafe_allow_html=True)
            except Exception as e:
                # If refinement fails, continue with original query
                st.warning(f"Debug: Refinement failed - {str(e)}")
        else:
            st.warning("Debug: No chatbot available")
        
        if comparison_mode:
            # Database comparison mode with enhanced display
            qdrant_result, milvus_result = process_question_with_db_comparison(user_question, top_k)
            
            if qdrant_result and milvus_result:
                comparison_message = {
                    'role': 'comparison',
                    'qdrant': qdrant_result,
                    'milvus': milvus_result
                }
                st.session_state.chat_history.append(comparison_message)
                
                # Save comparison message to MongoDB
                save_message_to_db(comparison_message)
                
                # Display comparison results immediately
                st.markdown("### 🔄 Database Comparison Results")
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown('<div class="db-header-qdrant">🔴 Qdrant Database</div>', unsafe_allow_html=True)
                    display_chat_message(qdrant_result, is_user=False, db_type="qdrant")
                    st.markdown('</div>', unsafe_allow_html=True)
                with col2:
                    st.markdown('<div class="db-header-milvus">🔵 Milvus Database</div>', unsafe_allow_html=True)
                    display_chat_message(milvus_result, is_user=False, db_type="milvus")
                    st.markdown('</div>', unsafe_allow_html=True)
        
        else:
            # Combined approach with progress indicator
            with st.spinner('🔍 Processing your question...'):
                try:
                    documents = []
                    is_medical = True
                    
                    if st.session_state.vector_search:
                        # Check if query is medical (already have refinement_result)
                        is_medical = refinement_result.get("is_medical", True) if refinement_result else True
                        
                        if not is_medical:
                            pass  # Non-medical warning already shown above
                        else:
                            # Step 2: Get query vector using refined query (already obtained above)
                            query_vector = st.session_state.vector_search.get_user_query_vector(refined_query)
                        
                            if query_vector:
                                qdrant_docs = st.session_state.vector_search.search_similar_documents_qdrant(query_vector, top_k)
                                milvus_docs = st.session_state.vector_search.search_similar_documents_milvus(query_vector, top_k)
                                
                                for doc in qdrant_docs:
                                    doc['source'] = 'qdrant'
                                for doc in milvus_docs:
                                    doc['source'] = 'milvus'
                                
                                combined_docs = qdrant_docs + milvus_docs
                                
                                seen_hashes = set()
                                for doc in combined_docs:
                                    content_hash = hash(doc.get('content', '')[:200])
                                    if content_hash not in seen_hashes:
                                        documents.append(doc)
                                        seen_hashes.add(content_hash)
                                
                                documents.sort(key=lambda x: x.get('score', 0), reverse=True)
                                documents = documents[:top_k]
                    
                    # Step 3: Generate response using original question but with documents found via refined query
                    response_data = st.session_state.chatbot.generate_response(user_question, documents, skip_refinement=True)
                    
                    if response_data['success']:
                        # Use the enhanced stats from response_data
                        stats = response_data.get('stats', {
                            'response_time': response_data.get('response_time', 0),
                            'documents_used': len(documents),
                            'tokens': {'input_tokens': 0, 'output_tokens': 0, 'cached_tokens': 0, 'total_tokens': 0},
                            'cost': {'input_cost': 0, 'cached_cost': 0, 'output_cost': 0, 'total_cost': 0},
                            'total_calls': 0
                        })
                        
                        # Ensure response_time and documents_used are in stats
                        if 'response_time' not in stats:
                            stats['response_time'] = response_data.get('response_time', 0)
                        if 'documents_used' not in stats:
                            stats['documents_used'] = len(documents)
                        
                        assistant_message = {
                            'role': 'assistant',
                            'content': response_data['response'],
                            'sources': documents,
                            'stats': stats,
                            'refined_query_info': {
                                'original_query': response_data.get('original_query', user_question),
                                'refined_query': refined_query,
                                'was_refined': refined_query != user_question
                            }
                        }
                        
                        st.session_state.chat_history.append(assistant_message)
                        
                        # Save assistant message to MongoDB
                        save_message_to_db(assistant_message)
                        
                        # Display assistant message immediately (no refinement badge here)
                        display_chat_message(assistant_message, is_user=False)
                        
                    else:
                        st.error(f"❌ Error: {response_data.get('error', 'Unknown error')}")
                
                except Exception as e:
                    st.error(f"❌ Processing Error: {str(e)}")
                    st.exception(e)


def show_dashboard():
    """Display the dashboard with token and cost statistics"""
    
    # Back button to homepage
    if st.button("⬅️ Back to Homepage", key="back_to_home_dashboard"):
        st.session_state.current_page = 'homepage'
        st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Page header
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.5rem;'>📊 Analytics Dashboard</h1>
        <p style='color: #CBD5E0; font-size: 1.1rem;'>Overall Token Usage & Cost Analysis</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Check MongoDB connection
    if not st.session_state.mongodb_client or not st.session_state.mongodb_client.is_connected():
        st.error("❌ MongoDB is not connected. Dashboard statistics are not available.")
        st.info("Please check your MongoDB connection in the configuration.")
        return
    
    # Get statistics
    dashboard = DashboardStats(st.session_state.mongodb_client)
    stats = dashboard.get_overall_stats()
    
    # Custom CSS for dashboard cards
    st.markdown("""
    <style>
        .dashboard-card {
            background: linear-gradient(135deg, #2D3139 0%, #3A3F4B 100%);
            border-radius: 16px;
            padding: 2rem;
            margin: 1rem 0;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
            border: 2px solid #A8B5F5;
        }
        
        .dashboard-card-title {
            font-size: 1.3rem;
            font-weight: 600;
            color: #A8B5F5 !important;
            text-align: center;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1.5rem;
            margin-top: 1rem;
        }
        
        @media (max-width: 768px) {
            .metric-grid {
                grid-template-columns: 1fr;
            }
        }
        
        .metric-box {
            background: #1A1D23;
            padding: 1.5rem;
            border-radius: 12px;
            text-align: center;
            border: 1px solid #3A3F4B;
            transition: all 0.3s ease;
        }
        
        .metric-box:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 16px rgba(168, 181, 245, 0.2);
            border-color: #A8B5F5;
        }
        
        .metric-label {
            font-size: 0.9rem;
            color: #CBD5E0 !important;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-weight: 500;
            margin-bottom: 0.5rem;
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: 700;
            color: #F7FAFC !important;
            margin: 0.5rem 0;
        }
        
        .metric-value.cost {
            color: #7BC9C9 !important;
        }
        
        .metric-value.tokens {
            color: #A8B5F5 !important;
        }
        
        .metric-subtitle {
            font-size: 0.8rem;
            color: #718096 !important;
            margin-top: 0.3rem;
        }
        
        .summary-section {
            background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%);
            padding: 2rem;
            border-radius: 16px;
            margin: 2rem 0;
            text-align: center;
            box-shadow: 0 4px 12px rgba(139, 156, 230, 0.3);
        }
        
        .summary-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: #ffffff !important;
            margin-bottom: 1rem;
        }
        
        .summary-stats {
            display: flex;
            justify-content: space-around;
            flex-wrap: wrap;
            gap: 2rem;
            margin-top: 1.5rem;
        }
        
        .summary-stat {
            flex: 1;
            min-width: 150px;
        }
        
        .summary-stat-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: #ffffff !important;
        }
        
        .summary-stat-label {
            font-size: 0.9rem;
            color: rgba(255, 255, 255, 0.9) !important;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-top: 0.5rem;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Overall Summary Section
    tokens = stats['tokens']
    cost = stats['cost']
    metadata = stats['metadata']
    
    st.markdown(f"""
    <div class="summary-section">
        <div class="summary-title">📈 Overall System Usage</div>
        <div class="summary-stats">
            <div class="summary-stat">
                <div class="summary-stat-value">{tokens['total_tokens']:,}</div>
                <div class="summary-stat-label">Total Tokens</div>
            </div>
            <div class="summary-stat">
                <div class="summary-stat-value">${cost['total_cost']:.4f}</div>
                <div class="summary-stat-label">Total Cost</div>
            </div>
            <div class="summary-stat">
                <div class="summary-stat-value">{metadata['total_messages_with_stats']}</div>
                <div class="summary-stat-label">Messages Analyzed</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Two columns for Token and Cost breakdowns
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="dashboard-card">
            <div class="dashboard-card-title">🎯 Token Usage Breakdown</div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-grid">
            <div class="metric-box">
                <div class="metric-label">Input Tokens</div>
                <div class="metric-value tokens">{tokens['input_tokens']:,}</div>
                <div class="metric-subtitle">{(tokens['input_tokens'] / tokens['total_tokens'] * 100) if tokens['total_tokens'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box">
                <div class="metric-label">Cached Tokens</div>
                <div class="metric-value tokens">{tokens['cached_tokens']:,}</div>
                <div class="metric-subtitle">{(tokens['cached_tokens'] / tokens['total_tokens'] * 100) if tokens['total_tokens'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box">
                <div class="metric-label">Output Tokens</div>
                <div class="metric-value tokens">{tokens['output_tokens']:,}</div>
                <div class="metric-subtitle">{(tokens['output_tokens'] / tokens['total_tokens'] * 100) if tokens['total_tokens'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box" style="grid-column: span 3;">
                <div class="metric-label">Total Tokens</div>
                <div class="metric-value tokens" style="font-size: 2.5rem;">{tokens['total_tokens']:,}</div>
                <div class="metric-subtitle">Across all conversations</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="dashboard-card">
            <div class="dashboard-card-title">💰 Cost Breakdown</div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-grid">
            <div class="metric-box">
                <div class="metric-label">Input Cost</div>
                <div class="metric-value cost">${cost['input_cost']:.6f}</div>
                <div class="metric-subtitle">{(cost['input_cost'] / cost['total_cost'] * 100) if cost['total_cost'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box">
                <div class="metric-label">Cached Cost</div>
                <div class="metric-value cost">${cost['cached_cost']:.6f}</div>
                <div class="metric-subtitle">{(cost['cached_cost'] / cost['total_cost'] * 100) if cost['total_cost'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box">
                <div class="metric-label">Output Cost</div>
                <div class="metric-value cost">${cost['output_cost']:.6f}</div>
                <div class="metric-subtitle">{(cost['output_cost'] / cost['total_cost'] * 100) if cost['total_cost'] > 0 else 0:.1f}% of total</div>
            </div>
            <div class="metric-box" style="grid-column: span 3;">
                <div class="metric-label">Total Cost</div>
                <div class="metric-value cost" style="font-size: 2.5rem;">${cost['total_cost']:.6f}</div>
                <div class="metric-subtitle">Across all conversations</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    # Additional Insights Section
    st.markdown("<br>", unsafe_allow_html=True)
    
    averages = stats['averages']
    
    st.markdown("""
    <div class="dashboard-card">
        <div class="dashboard-card-title">📊 Additional Insights</div>
    """, unsafe_allow_html=True)
    
    insight_col1, insight_col2, insight_col3 = st.columns(3)
    
    with insight_col1:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-label">Avg Response Time</div>
            <div class="metric-value" style="color: #FFB8A8 !important;">{averages['avg_response_time']:.2f}s</div>
            <div class="metric-subtitle">Per message</div>
        </div>
        """, unsafe_allow_html=True)
    
    with insight_col2:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-label">Avg Documents Used</div>
            <div class="metric-value" style="color: #9FE2E2 !important;">{averages['avg_documents_used']:.1f}</div>
            <div class="metric-subtitle">Per query</div>
        </div>
        """, unsafe_allow_html=True)
    
    with insight_col3:
        avg_cost_per_message = cost['total_cost'] / metadata['total_messages_with_stats'] if metadata['total_messages_with_stats'] > 0 else 0
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-label">Avg Cost Per Message</div>
            <div class="metric-value cost">${avg_cost_per_message:.6f}</div>
            <div class="metric-subtitle">Average spend</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Cache savings section (if cached tokens exist)
    if tokens['cached_tokens'] > 0:
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Calculate potential savings (assuming cached tokens would have been input tokens)
        # OpenAI pricing: input tokens are ~$0.00015/1K, cached are ~$0.000075/1K (50% discount)
        potential_savings = tokens['cached_tokens'] * 0.00015 / 1000 - cost['cached_cost']
        
        st.markdown(f"""
        <div class="dashboard-card" style="border-color: #7BC9C9;">
            <div class="dashboard-card-title" style="color: #7BC9C9 !important;">💎 Cache Savings</div>
            <div style="text-align: center; padding: 1rem;">
                <p style="color: #CBD5E0; font-size: 1.1rem; margin-bottom: 1rem;">
                    By utilizing prompt caching, you've saved approximately:
                </p>
                <div class="metric-value cost" style="font-size: 3rem; margin: 1rem 0;">
                    ${potential_savings:.6f}
                </div>
                <p style="color: #718096; font-size: 0.9rem;">
                    {tokens['cached_tokens']:,} cached tokens at reduced cost
                </p>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Footer with metadata
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"""
    <div style='text-align: center; color: #718096; font-size: 0.9rem; padding: 1rem;'>
        <p>Data aggregated from {metadata['total_sessions']} chat sessions • 
        {metadata['total_messages_with_stats']} messages with statistics • 
        Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    """, unsafe_allow_html=True)


def show_document_upload():
    """Display the document upload interface"""
    
    # Back button to homepage
    if st.button("⬅️ Back to Homepage", key="back_to_home_upload"):
        st.session_state.current_page = 'homepage'
        st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Page header
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.5rem;'>📄 Upload Medical Content</h1>
        <p style='color: #CBD5E0; font-size: 1.1rem;'>Upload documents for AI analysis and insights</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Check if document manager is initialized
    if not st.session_state.document_manager or not st.session_state.document_manager.is_connected():
        st.error("❌ Document manager not available. Please check MongoDB connection.")
        return
    
    if not st.session_state.document_processor:
        st.error("❌ Document processor not available. Please check system configuration.")
        return
    
    # Sidebar with document history
    with st.sidebar:
        st.markdown("### 📚 Document History")
        
        # Refresh document list button
        if st.button("🔄 Refresh", key="refresh_docs", use_container_width=True):
            st.session_state.document_list = st.session_state.document_manager.get_all_document_sessions()
            st.rerun()
        
        # Load document list if empty
        if not st.session_state.document_list:
            st.session_state.document_list = st.session_state.document_manager.get_all_document_sessions()
        
        # Display document stats
        stats = st.session_state.document_manager.get_statistics()
        st.markdown(f"""
        <div style='background: #2D3139; padding: 1rem; border-radius: 8px; margin-bottom: 1rem;'>
            <div style='color: #CBD5E0; font-size: 0.85rem;'>
                📊 Total: {stats['total_documents']}<br>
                ✅ Active: {stats['active_documents']}<br>
                🏥 Medical: {stats['medical_documents']}<br>
                💬 Messages: {stats['total_messages']}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Display document list
        if st.session_state.document_list:
            st.markdown("**Recent Documents:**")
            for doc in st.session_state.document_list[:10]:
                doc_id = doc['_id']
                title = doc.get('title', 'Untitled')
                doc_type = doc.get('document_type', 'unknown')
                is_medical = doc.get('is_medical', False)
                
                # Medical badge
                medical_badge = "🏥" if is_medical else "📄"
                
                col1, col2 = st.columns([4, 1])
                with col1:
                    if st.button(f"{medical_badge} {title[:30]}...", key=f"load_doc_{doc_id}", use_container_width=True):
                        st.session_state.current_document_id = doc_id
                        st.rerun()
                with col2:
                    if st.button("🗑️", key=f"del_doc_{doc_id}"):
                        if st.session_state.document_manager.soft_delete_document(doc_id):
                            st.success("Deleted!")
                            st.session_state.document_list = st.session_state.document_manager.get_all_document_sessions()
                            if st.session_state.current_document_id == doc_id:
                                st.session_state.current_document_id = None
                            st.rerun()
        else:
            st.info("No documents uploaded yet")
    
    # Main content area
    if st.session_state.current_document_id:
        # Display loaded document
        show_document_conversation()
    else:
        # Show upload interface
        show_upload_interface()


def show_table_extraction():
    """Display the table extraction interface for medical test results"""
    
    # Back button to homepage
    if st.button("⬅️ Back to Homepage", key="back_to_home_extract"):
        st.session_state.current_page = 'homepage'
        st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Page header
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.5rem;'>🔍 Medical Test Results Extraction</h1>
        <p style='color: #CBD5E0; font-size: 1.1rem;'>Extract table data from medical test result images</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Check if table extractor is initialized
    if not st.session_state.table_extractor:
        st.error("❌ Table extractor not available. Please check system configuration.")
        st.info("💡 Make sure OpenAI API key is configured properly.")
        return
    
    # Instructions
    st.markdown("""
    <div style='background: #2D3139; padding: 2rem; border-radius: 12px; border: 1px solid #3A3F4B; margin-bottom: 2rem;'>
        <h3 style='color: #A8B5F5; margin-top: 0;'>📋 How It Works</h3>
        <ol style='color: #CBD5E0; line-height: 1.8;'>
            <li>Upload an image of your medical test results (blood tests, lab reports, etc.)</li>
            <li>AI will automatically detect and extract the table data</li>
            <li>View the extracted data in a clean, organized table</li>
            <li>Download as Excel (.xlsx) or CSV file for your records</li>
        </ol>
        <p style='color: #718096; font-size: 0.9rem; margin-bottom: 0;'>
            ✅ Supported formats: JPG, PNG, GIF, BMP<br>
            ✅ Works with Arabic and English text<br>
            ✅ Extracts multiple columns: Test Name, Result, Unit, Normal Range, Status
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # File upload section
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "📤 Upload Medical Test Result Image",
            type=['jpg', 'jpeg', 'png', 'gif', 'bmp'],
            help="Upload a clear image of your medical test results table"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if uploaded_file and st.button("🔍 Extract Table Data", type="primary", use_container_width=True):
            with st.spinner("🔄 Analyzing image and extracting table data..."):
                try:
                    # Read file
                    file_content = uploaded_file.read()
                    file_extension = "." + uploaded_file.name.split(".")[-1]
                    
                    # Extract table
                    result = st.session_state.table_extractor.extract_table_from_image(
                        file_content,
                        file_extension
                    )
                    
                    if result['success']:
                        st.session_state.extracted_table_data = result['table_data']
                        st.session_state.extracted_table_headers = result['headers']
                        st.session_state.extracted_table_metadata = result.get('metadata', {})
                        st.success("✅ Table extracted successfully!")
                        st.rerun()
                    else:
                        st.error(f"❌ {result.get('error', 'Failed to extract table')}")
                        if result.get('raw_text'):
                            with st.expander("🔍 View Raw Response (Debug)"):
                                st.code(result['raw_text'], language='json')
                
                except Exception as e:
                    st.error(f"❌ Error processing image: {str(e)}")
    
    # Display extracted data
    if st.session_state.extracted_table_data and st.session_state.extracted_table_headers:
        st.markdown("---")
        st.markdown("### 📊 Extracted Data")
        
        # Display metadata if available
        if st.session_state.extracted_table_metadata:
            metadata = st.session_state.extracted_table_metadata
            
            meta_cols = st.columns(4)
            if metadata.get('patient_name'):
                with meta_cols[0]:
                    st.metric("👤 Patient", metadata['patient_name'])
            if metadata.get('test_date'):
                with meta_cols[1]:
                    st.metric("📅 Date", metadata['test_date'])
            if metadata.get('lab_name'):
                with meta_cols[2]:
                    st.metric("🏥 Lab", metadata['lab_name'])
            if metadata.get('total_rows'):
                with meta_cols[3]:
                    st.metric("📋 Total Tests", metadata['total_rows'])
            
            st.markdown("<br>", unsafe_allow_html=True)
        
        # Display table
        import pandas as pd
        df = pd.DataFrame(
            st.session_state.extracted_table_data,
            columns=st.session_state.extracted_table_headers
        )
        
        # Style the dataframe
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=400
        )
        
        # Download buttons
        st.markdown("### 💾 Download Options")
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            try:
                excel_data = st.session_state.table_extractor.export_to_excel(
                    st.session_state.extracted_table_data,
                    st.session_state.extracted_table_headers,
                    st.session_state.extracted_table_metadata
                )
                st.download_button(
                    label="📥 Download Excel (.xlsx)",
                    data=excel_data,
                    file_name="medical_test_results.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error creating Excel: {str(e)}")
        
        with col2:
            try:
                csv_data = st.session_state.table_extractor.export_to_csv(
                    st.session_state.extracted_table_data,
                    st.session_state.extracted_table_headers
                )
                st.download_button(
                    label="📥 Download CSV",
                    data=csv_data,
                    file_name="medical_test_results.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error creating CSV: {str(e)}")
        
        with col3:
            if st.button("🔄 Extract New Image", use_container_width=True):
                st.session_state.extracted_table_data = None
                st.session_state.extracted_table_headers = None
                st.session_state.extracted_table_metadata = None
                st.rerun()
        
        # Analysis insights (optional)
        st.markdown("---")
        st.markdown("### 💡 Quick Analysis")
        
        # Count abnormal results if Status column exists
        if 'Status' in st.session_state.extracted_table_headers or 'الحالة' in st.session_state.extracted_table_headers:
            status_col = 'Status' if 'Status' in st.session_state.extracted_table_headers else 'الحالة'
            
            abnormal_count = sum(
                1 for row in st.session_state.extracted_table_data
                if row.get(status_col, '').lower() not in ['normal', 'طبيعي', 'طبيعية', '']
            )
            
            total_tests = len(st.session_state.extracted_table_data)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Tests", total_tests)
            with col2:
                st.metric("Abnormal Results", abnormal_count)
            with col3:
                normal_percentage = ((total_tests - abnormal_count) / total_tests * 100) if total_tests > 0 else 0
                st.metric("Normal Rate", f"{normal_percentage:.1f}%")
        
        st.info("⚠️ **Important**: This is an automated extraction. Always verify the results with your original document and consult with your healthcare provider for interpretation.")


def show_upload_interface():
    """Display file upload interface"""
    
    st.markdown("""
    <div style='background: #2D3139; padding: 2rem; border-radius: 12px; border: 1px solid #3A3F4B;'>
    """, unsafe_allow_html=True)
    
    st.markdown("### 📤 Upload New Document")
    st.markdown("Supported formats: PDF, Images (JPG, PNG), Text files")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['pdf', 'jpg', 'jpeg', 'png', 'gif', 'txt'],
        help="Upload medical documents, reports, images, or text files"
    )
    
    if uploaded_file is not None:
        # Display file info
        st.markdown(f"""
        <div style='background: #1A1D23; padding: 1rem; border-radius: 8px; margin: 1rem 0;'>
            <strong style='color: #A8B5F5;'>File Information:</strong><br>
            <span style='color: #CBD5E0;'>
            📎 Name: {uploaded_file.name}<br>
            📏 Size: {uploaded_file.size / 1024:.2f} KB<br>
            📝 Type: {uploaded_file.type}
            </span>
        </div>
        """, unsafe_allow_html=True)
        
        # Process button
        if st.button("🔍 Process Document", type="primary", use_container_width=True):
            with st.spinner("Processing document... This may take a moment."):
                try:
                    # Read file content
                    file_content = uploaded_file.read()
                    file_name = uploaded_file.name
                    file_extension = os.path.splitext(file_name)[1]
                    
                    # Process document
                    from utils.token_tracker import TokenTracker
                    tracker = TokenTracker()
                    st.session_state.document_processor.token_tracker = tracker
                    
                    result = st.session_state.document_processor.process_document(
                        file_content,
                        file_name,
                        file_extension
                    )
                    
                    # Store results in session state so they persist across reruns
                    st.session_state.upload_result = result
                    st.session_state.upload_file_content = file_content
                    st.session_state.upload_stats = tracker.get_stats_for_db()
                    # Store results in session state so they persist across reruns
                    st.session_state.upload_result = result
                    st.session_state.upload_file_content = file_content
                    st.session_state.upload_stats = tracker.get_stats_for_db()
                    
                except Exception as e:
                    st.error(f"❌ Error processing document: {str(e)}")
        
        # Display results if they exist in session state (persists across reruns)
        if 'upload_result' in st.session_state and st.session_state.upload_result:
            result = st.session_state.upload_result
            file_content = st.session_state.upload_file_content
            stats = st.session_state.upload_stats
            
            # Display processing results
            st.markdown("---")
            st.markdown("### 📋 Processing Results")
            
            # Medical classification
            if result['is_medical']:
                st.success(f"✅ Medical Content Detected (Confidence: {result['medical_confidence']:.0%})")
                st.info(result['medical_reason'])
            else:
                st.warning(f"⚠️ Non-Medical Content (Confidence: {result['medical_confidence']:.0%})")
                st.info(result['medical_reason'])
            
            # Show extracted text preview only if there's meaningful content
            # For images, check if extracted text is actually text content vs analysis
            extracted_text = result['extracted_text']
            is_image_upload = result['document_type'] == 'image'
            
            # Show text preview if:
            # 1. Not an image, OR
            # 2. Is an image but contains actual text (not just analysis markers)
            show_text_preview = not is_image_upload or (
                is_image_upload and 
                not extracted_text.startswith('**نوع الصورة**') and
                not extracted_text.startswith('1.') and
                len(extracted_text) > 100 and
                not any(keyword in extracted_text[:200] for keyword in ['أشعة', 'الصورة', 'التشريحي', 'الموجودات'])
            )
            
            if show_text_preview:
                with st.expander("📄 Extracted Text Preview"):
                    st.text_area(
                        "Content",
                        extracted_text[:1000] + ("..." if len(extracted_text) > 1000 else ""),
                        height=200,
                        disabled=True
                    )
            
            # Show initial analysis
            st.markdown("### 🤖 AI Analysis")
            st.markdown(f"""
            <div class='bot-message'>
                <strong>🤖 AI Assistant</strong>
                <div style='margin-top: 8px;'>{result['initial_analysis']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Show token usage
            st.markdown(f"""
            <div class='stats-container'>
                <div class='stat-item'>
                    <div class='stat-label'>Total Tokens</div>
                    <div class='stat-value'>{stats['tokens']['total_tokens']:,}</div>
                </div>
                <div class='stat-item'>
                    <div class='stat-label'>Cost</div>
                    <div class='stat-value'>${stats['cost']['total_cost']:.6f}</div>
                </div>
                <div class='stat-item'>
                    <div class='stat-label'>API Calls</div>
                    <div class='stat-value'>{stats['total_calls']}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Save to database button
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Create two columns for buttons
            col_save, col_view = st.columns(2)
            
            with col_save:
                if st.button("💾 Save Document", type="primary", use_container_width=True, key="save_doc_btn"):
                    doc_id = st.session_state.document_manager.create_document_session(
                        file_name=result['file_name'],
                        file_content=file_content,
                        document_type=result['document_type'],
                        extracted_text=result['extracted_text'],
                        is_medical=result['is_medical'],
                        medical_confidence=result['medical_confidence'],
                        medical_reason=result['medical_reason'],
                        initial_analysis=result['initial_analysis'],
                        file_size=result['file_size']
                    )
                    
                    if doc_id:
                        st.success("✅ Document saved successfully!")
                        
                        # Show what was saved
                        st.info(f"""
                        **Saved to MongoDB:**
                        - Document ID: `{doc_id}`
                        - File Type: {result['document_type']}
                        - File Size: {result['file_size']} bytes
                        - Image Content: {'✅ Stored (base64)' if result['document_type'] == 'image' else 'N/A'}
                        - Extracted Text: {len(result['extracted_text'])} characters
                        - Initial Analysis: {len(result['initial_analysis'])} characters
                        - Medical: {'Yes' if result['is_medical'] else 'No'}
                        """)
                        
                        st.session_state.current_document_id = doc_id
                        st.session_state.document_list = st.session_state.document_manager.get_all_document_sessions()
                        
                        # Mark as saved
                        st.session_state.upload_saved = True
                    else:
                        st.error("❌ Failed to save document")
            
            with col_view:
                # Show "View Saved Document" button only if document is saved
                if st.session_state.get('upload_saved') and st.session_state.current_document_id:
                    if st.button("📂 View Saved Document", use_container_width=True, key="view_doc_btn"):
                        # Clear upload state before viewing
                        st.session_state.upload_result = None
                        st.session_state.upload_file_content = None
                        st.session_state.upload_stats = None
                        st.session_state.upload_saved = False
                        st.rerun()
            
            # Add a "Process New Document" button
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔄 Process New Document", use_container_width=True, key="new_doc_btn"):
                # Clear all upload state
                st.session_state.upload_result = None
                st.session_state.upload_file_content = None
                st.session_state.upload_stats = None
                st.session_state.upload_saved = False
                st.session_state.current_document_id = None
                st.rerun()
    
    st.markdown("</div>", unsafe_allow_html=True)


def show_document_conversation():
    """Display conversation interface for a loaded document"""
    
    # Load document data
    document = st.session_state.document_manager.get_document_session(st.session_state.current_document_id)
    
    if not document:
        st.error("Document not found")
        st.session_state.current_document_id = None
        st.rerun()
        return
    
    # Document header
    st.markdown(f"""
    <div style='background: linear-gradient(135deg, #A8B5F5 0%, #8B9CE6 100%); 
                padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem;'>
        <h3 style='color: #ffffff; margin: 0;'>📄 {document['title']}</h3>
        <p style='color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.9rem;'>
            Type: {document['document_type'].upper()} | 
            {'🏥 Medical' if document['is_medical'] else '📄 General'} | 
            Size: {document['file_size'] / 1024:.2f} KB
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Buttons row
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📄 View Extracted Text", use_container_width=True):
            with st.expander("Extracted Content", expanded=True):
                st.text_area("Content", document['extracted_text'], height=300, disabled=True)
    
    with col2:
        if st.button("🔄 New Upload", use_container_width=True):
            st.session_state.current_document_id = None
            st.rerun()
    
    with col3:
        if st.button("🗑️ Delete Document", use_container_width=True):
            if st.session_state.document_manager.soft_delete_document(st.session_state.current_document_id):
                st.success("Document deleted!")
                st.session_state.current_document_id = None
                st.session_state.document_list = st.session_state.document_manager.get_all_document_sessions()
                time.sleep(1)
                st.rerun()
    
    st.markdown("---")
    
    # Display initial analysis
    st.markdown("### 🤖 Initial Analysis")
    st.markdown(f"""
    <div class='bot-message'>
        <strong>🤖 AI Assistant</strong>
        <div style='margin-top: 8px;'>{document['initial_analysis']}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Display conversation history
    if document.get('messages'):
        st.markdown("### 💬 Follow-up Questions")
        for msg in document['messages']:
            if msg['role'] == 'user':
                st.markdown(f"""
                <div class="user-message">
                    <div style="margin-top: 5px;">{msg['content']}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="bot-message">
                    <strong>🤖 AI Assistant</strong>
                    <div style="margin-top: 8px;">{msg['content']}</div>
                </div>
                """, unsafe_allow_html=True)
                
                # Show token stats if available
                if msg.get('stats'):
                    stats = msg['stats']
                    st.markdown(f"""
                    <div class='stats-container'>
                        <div class='stat-item'>
                            <div class='stat-label'>Tokens</div>
                            <div class='stat-value'>{stats['tokens']['total_tokens']:,}</div>
                        </div>
                        <div class='stat-item'>
                            <div class='stat-label'>Cost</div>
                            <div class='stat-value'>${stats['cost']['total_cost']:.6f}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
    
    # Chat input for follow-up questions
    user_question = st.chat_input("💬 Ask a follow-up question about this document...")
    
    if user_question and user_question.strip():
        # Add user message to display immediately
        st.session_state.temp_user_message = user_question
        
        with st.spinner("🤔 Thinking..."):
            try:
                # Create tracker for this interaction
                from utils.token_tracker import TokenTracker
                tracker = TokenTracker()
                st.session_state.document_processor.token_tracker = tracker
                
                # Generate response
                response = st.session_state.document_processor.generate_followup_response(
                    user_question,
                    document['extracted_text'],
                    document.get('messages', []),
                    document.get('document_type', 'text')
                )
                
                # Get stats
                stats = tracker.get_stats_for_db()
                
                # Save user message
                st.session_state.document_manager.add_document_message(
                    st.session_state.current_document_id,
                    {
                        'role': 'user',
                        'content': user_question
                    }
                )
                
                # Save assistant response
                st.session_state.document_manager.add_document_message(
                    st.session_state.current_document_id,
                    {
                        'role': 'assistant',
                        'content': response,
                        'stats': stats
                    }
                )
                
                # Clear temp message and rerun
                if 'temp_user_message' in st.session_state:
                    del st.session_state.temp_user_message
                st.rerun()
                
            except Exception as e:
                st.error(f"Error generating response: {str(e)}")


def main():

    """Main application function with page routing"""
    
    # Check authentication first
    if not check_authentication():
        show_login_page()
        return
    
    # Auto-initialize system after login
    if not st.session_state.initialized:
        with st.spinner('🔄 Initializing system...'):
            if initialize_components():
                time.sleep(0.5)  
            else:
                st.error("❌ System initialization failed. Please check your configuration.")
                st.stop()
    
    # Page routing based on current_page state
    if st.session_state.current_page == 'homepage':
        show_homepage()
    elif st.session_state.current_page == 'chat':
        show_chat_interface()
    elif st.session_state.current_page == 'dashboard':
        show_dashboard()
    elif st.session_state.current_page == 'upload':
        show_document_upload()
    elif st.session_state.current_page == 'extract':
        show_table_extraction()
    else:
        # Default to homepage
        st.session_state.current_page = 'homepage'
        show_homepage()


if __name__ == "__main__":
    main()