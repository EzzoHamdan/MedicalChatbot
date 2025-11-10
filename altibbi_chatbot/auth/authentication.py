"""
Authentication Module
Handles user authentication and login functionality
"""

import os
import time
import streamlit as st
from typing import Optional, Tuple


class AuthManager:
    """Manages authentication state and login operations"""
    
    def __init__(self):
        self.session_key = 'authenticated'
    
    def is_authenticated(self) -> bool:
        """Check if user is currently authenticated"""
        if self.session_key not in st.session_state:
            st.session_state[self.session_key] = False
        return st.session_state[self.session_key]
    
    def login(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Attempt to log in with provided credentials
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        stored_username = os.getenv('APP_USERNAME')
        stored_password = os.getenv('APP_PASSWORD')
        
        if not stored_username or not stored_password:
            return False, "Authentication not configured"
        
        if username == stored_username and password == stored_password:
            st.session_state[self.session_key] = True
            return True, "Login successful"
        else:
            return False, "Invalid credentials"
    
    def logout(self):
        """Log out current user"""
        st.session_state[self.session_key] = False
    
    def show_login_page(self):
        """Display professional login page"""
        # Center the login form
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            st.markdown("""
            <div style='background: #2D3139; padding: 2.5rem; border-radius: 12px; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4); border: 1px solid #3A3F4B;'>
                <div style='text-align: center; margin-bottom: 2rem;'>
                    <h1 style='color: #A8B5F5; font-size: 2.5rem; margin-bottom: 0.5rem;'>🏥</h1>
                    <h2 style='color: #F7FAFC; font-weight: 600; margin-bottom: 0.3rem;'>Altibbi RAG System</h2>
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
            
            username = st.text_input(
                "👤 Username", 
                placeholder="Enter your username", 
                key="login_username"
            )
            password = st.text_input(
                "🔒 Password", 
                type="password", 
                placeholder="Enter your password", 
                key="login_password"
            )
            
            col_a, col_b, col_c = st.columns([1, 2, 1])
            with col_b:
                if st.button("🚀 Login", use_container_width=True):
                    success, message = self.login(username, password)
                    if success:
                        st.success(f"✅ {message}! Redirecting...")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(f"❌ {message}. Please try again.")
            
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("""
            <div style='text-align: center; margin-top: 2rem; color: #CBD5E0; font-size: 0.85rem;'>
                <p style='color: #CBD5E0 !important;'>For internal use only • Demo Environment</p>
            </div>
            """, unsafe_allow_html=True)


# Global instance for easy access
auth_manager = AuthManager()
