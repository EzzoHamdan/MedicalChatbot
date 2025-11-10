"""
Streamlit Session State Manager
Centralized management of session state
"""

import streamlit as st
from typing import Any, Optional


class SessionManager:
    """Manages Streamlit session state"""
    
    # Session state keys
    CHAT_HISTORY = 'chat_history'
    CHATBOT = 'chatbot'
    CHATBOT_QDRANT = 'chatbot_qdrant'
    CHATBOT_MILVUS = 'chatbot_milvus'
    VECTOR_SEARCH = 'vector_search'
    INITIALIZED = 'initialized'
    COMPARISON_MODE = 'comparison_mode'
    PROCESSING_QUERY = 'processing_query'
    AUTHENTICATED = 'authenticated'
    CONFIG = 'config'
    
    @classmethod
    def initialize_defaults(cls):
        """Initialize default session state values"""
        defaults = {
            cls.CHAT_HISTORY: [],
            cls.CHATBOT: None,
            cls.CHATBOT_QDRANT: None,
            cls.CHATBOT_MILVUS: None,
            cls.VECTOR_SEARCH: None,
            cls.INITIALIZED: False,
            cls.COMPARISON_MODE: True,
            cls.PROCESSING_QUERY: False,
            cls.AUTHENTICATED: False,
            cls.CONFIG: None
        }
        
        for key, default_value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default_value
    
    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """Get value from session state"""
        return st.session_state.get(key, default)
    
    @classmethod
    def set(cls, key: str, value: Any):
        """Set value in session state"""
        st.session_state[key] = value
    
    @classmethod
    def clear_conversation(cls):
        """Clear conversation history and reset chatbots"""
        st.session_state[cls.CHAT_HISTORY] = []
        
        # Reset conversation history for all chatbot instances
        if st.session_state.get(cls.CHATBOT):
            st.session_state[cls.CHATBOT].reset_conversation()
        if st.session_state.get(cls.CHATBOT_QDRANT):
            st.session_state[cls.CHATBOT_QDRANT].reset_conversation()
        if st.session_state.get(cls.CHATBOT_MILVUS):
            st.session_state[cls.CHATBOT_MILVUS].reset_conversation()
    
    @classmethod
    def add_message(cls, role: str, content: str = None, **kwargs):
        """Add a message to chat history"""
        message = {'role': role, **kwargs}
        if content:
            message['content'] = content
        st.session_state[cls.CHAT_HISTORY].append(message)
    
    @classmethod
    def get_chat_history(cls):
        """Get current chat history"""
        return st.session_state.get(cls.CHAT_HISTORY, [])
    
    @classmethod
    def get_message_count(cls) -> int:
        """Get number of messages in chat history"""
        return len(st.session_state.get(cls.CHAT_HISTORY, []))
