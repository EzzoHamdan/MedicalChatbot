"""
Message Renderer
Handles rendering of chat messages with styling
"""

import streamlit as st
from typing import Dict, Any


def display_chat_message(
    message: Dict[str, Any], 
    is_user: bool = True, 
    db_type: str = None
):
    """
    Display a chat message with enhanced professional styling
    
    Args:
        message: Message dictionary with content and metadata
        is_user: Whether message is from user
        db_type: Database type for assistant messages ('qdrant', 'milvus', or None)
    """
    
    if is_user:
        st.markdown(f"""
        <div class="user-message">
            <strong>👤 You</strong>
            <div style="margin-top: 5px;">{message['content']}</div>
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
        
        st.markdown(f"""
        <div class="bot-message">
            <strong>{db_icon} {db_name}</strong>
            <div style="margin-top: 8px; line-height: 1.6;">{message['content']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Show query refinement info if available
        if message.get('refined_query_info') and message['refined_query_info'].get('was_refined'):
            st.markdown(f"""
            <div class="refinement-badge">
                🔍 Refined Search: "{message['refined_query_info']['refined_query']}"
            </div>
            """, unsafe_allow_html=True)
        
        # Show statistics if available
        if message.get('stats'):
            _display_stats(message['stats'])
        
        # Show sources if available
        if message.get('sources'):
            _display_sources(message['sources'], db_name)


def _display_stats(stats: Dict[str, Any]):
    """Display message statistics"""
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


def _display_sources(sources: list, db_name: str):
    """Display source documents"""
    with st.expander(f"📚 View {len(sources)} Sources - {db_name}", expanded=False):
        for i, doc in enumerate(sources, 1):
            st.markdown(f"""
            <div class="source-card">
                <div class="source-title">📄 Source {i}: {doc.get('title', 'N/A')}</div>
                <span class="source-score">Relevance: {doc.get('score', 0):.3f}</span>
                <p style="margin-top: 8px; color: #CBD5E0 !important; font-size: 0.9rem;">
                    {doc.get('content', '')[:150]}...
                </p>
            </div>
            """, unsafe_allow_html=True)


def display_comparison_results(qdrant_result: Dict, milvus_result: Dict):
    """Display side-by-side comparison of Qdrant and Milvus results"""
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

