"""
CSS Styles for Streamlit App
Centralized styling definitions
"""

# Main CSS styles for the application
APP_CSS = """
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
        border-radius: 18px 18px 5px 18px;
        margin: 12px 0;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(139, 156, 230, 0.3);
        max-width: 80%;
        margin-left: auto;
    }
    
    .user-message strong {
        display: block;
        font-size: 0.85rem;
        opacity: 0.95;
        margin-bottom: 6px;
        font-weight: 500;
        color: #ffffff !important;
    }
    
    .user-message div {
        line-height: 1.6;
        color: #ffffff !important;
    }
    
    .bot-message {
        background: #2D3139;
        padding: 16px 20px;
        border-radius: 5px 18px 18px 18px;
        margin: 12px 0;
        border-left: 4px solid #7BC9C9;
        color: #E2E8F0 !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }
    
    .bot-message strong {
        display: block;
        color: #7BC9C9 !important;
        font-size: 0.85rem;
        margin-bottom: 6px;
        font-weight: 600;
    }
    
    .bot-message div {
        line-height: 1.7;
        color: #E2E8F0 !important;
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
    }
    
    .stat-item {
        background: #2D3139;
        padding: 12px 14px;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
        border: 1px solid #3A3F4B;
    }
    
    .stat-label {
        font-size: 0.75rem;
        color: #CBD5E0 !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-weight: 500;
    }
    
    .stat-value {
        font-size: 1.25rem;
        font-weight: 600;
        color: #F7FAFC !important;
        margin-top: 5px;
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
        color: #664D03;
        padding: 10px 16px;
        border-radius: 20px;
        font-size: 0.875rem;
        box-shadow: 0 2px 4px rgba(255, 190, 123, 0.2);
        font-weight: 500;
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
    
    .stTextInput label {
        color: #E2E8F0 !important;
    }
    
    /* Chat Input Styling */
    .stChatFloatingInputContainer {
        background-color: transparent !important;
        background: transparent !important;
        padding-bottom: 2rem !important;
        padding-top: 1rem !important;
        border-top: 1px solid #3A3F4B !important;
    }
    
    .stChatInputContainer {
        background-color: #2D3139 !important;
        border: 2px solid #3A3F4B !important;
        border-radius: 12px !important;
    }
    
    .stChatInput textarea {
        background-color: #2D3139 !important;
        color: #E2E8F0 !important;
        border: none !important;
        caret-color: #A8B5F5 !important;
    }
    
    .stChatInput textarea::placeholder {
        color: #718096 !important;
    }
    
    .stChatInputContainer:focus-within {
        border-color: #A8B5F5 !important;
        box-shadow: 0 0 0 3px rgba(168, 181, 245, 0.2) !important;
    }
</style>
"""
