"""
UI Components
Reusable Streamlit UI components
"""

import streamlit as st
from typing import Optional


def render_header():
    """Render the main application header"""
    st.markdown("""
    <div class="main-header">
        <h1>🏥 Altibbi RAG System</h1>
        <p>Internal Demo & Testing Platform - Medical Question Answering</p>
    </div>
    """, unsafe_allow_html=True)


def render_welcome_screen():
    """Render welcome screen when no conversation exists"""
    st.markdown("""
    <div class="welcome-container">
        <h3>👋 Welcome to Altibbi RAG System</h3>
        <p>Ask medical questions in Arabic and get answers from our comprehensive medical database.</p>
        <p>💡 Start by typing your question in the chat box below.</p>
    </div>
    """, unsafe_allow_html=True)


def render_status_indicator(is_configured: bool, missing_configs: list = None):
    """
    Render system status indicator
    
    Args:
        is_configured: Whether system is fully configured
        missing_configs: List of missing configuration items
    """
    if is_configured:
        st.success("✅ All Services Connected")
    else:
        st.error("❌ Missing Configuration")
        if missing_configs:
            for config in missing_configs:
                st.warning(f"⚠️ {config} missing")


def render_sidebar_controls(
    initialized: bool,
    comparison_mode: bool,
    top_k: int,
    message_count: int
) -> tuple[bool, int]:
    """
    Render sidebar controls and return updated values
    
    Returns:
        Tuple of (comparison_mode, top_k)
    """
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")
        
        st.markdown("---")
        st.markdown("### 🎛️ Query Settings")
        
        new_comparison_mode = st.checkbox(
            "🔄 Compare Databases", 
            value=comparison_mode,
            help="Enable side-by-side comparison of Qdrant vs Milvus results"
        )
        
        new_top_k = st.slider(
            "📊 Results per Database", 
            min_value=1, 
            max_value=20, 
            value=top_k,
            help="Number of documents to retrieve from each database"
        )
        
        st.markdown("---")
        st.markdown("### 🚀 System Control")
        
        if st.button("⚡ Initialize System", use_container_width=True):
            return new_comparison_mode, new_top_k, True
        
        # System status
        if initialized:
            st.success("🟢 System Active")
        else:
            st.warning("🟡 Awaiting Initialization")
        
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            return new_comparison_mode, new_top_k, False
        
        st.markdown("---")
        st.markdown("### 📊 Session Info")
        st.metric("Messages", message_count)
        st.caption("Internal Demo v2.0")
    
    return new_comparison_mode, new_top_k, None


def show_processing_spinner(message: str = "🔍 Processing your question..."):
    """Show a processing spinner"""
    return st.spinner(message)


def show_warning_badge(message: str):
    """Display a warning badge"""
    st.markdown(f"""
    <div class="warning-badge">
        ⚠️ {message}
    </div>
    """, unsafe_allow_html=True)


def show_refinement_badge(refined_query: str):
    """Display query refinement badge"""
    st.markdown(f"""
    <div class="refinement-badge">
        🔍 Search Query Refined: "{refined_query}"
    </div>
    """, unsafe_allow_html=True)
