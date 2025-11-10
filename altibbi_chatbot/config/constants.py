"""
Application Constants
Centralized location for all constant values, prompts, and text
"""

import os
from pathlib import Path


def load_prompt(filename: str) -> str:
    """
    Load a prompt from a markdown file in the prompts directory.
    
    Args:
        filename: Name of the markdown file (e.g., 'system_prompt.md')
        
    Returns:
        Content of the prompt file as a string
        
    Raises:
        FileNotFoundError: If the prompt file doesn't exist
    """
    # Get the directory where this file (constants.py) is located
    current_dir = Path(__file__).parent
    # Navigate to the prompts directory (sibling to config)
    prompts_dir = current_dir.parent / 'prompts'
    prompt_path = prompts_dir / filename
    
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    
    with open(prompt_path, 'r', encoding='utf-8') as f:
        content = f.read()
        # Remove the markdown header (first line starting with #)
        lines = content.split('\n')
        # Skip first line if it's a markdown header
        if lines and lines[0].startswith('#'):
            content = '\n'.join(lines[1:]).strip()
        return content


# System Prompts - Loaded from markdown files
SYSTEM_PROMPT = load_prompt('system_prompt.md')
MEDICAL_CLASSIFICATION_PROMPT = load_prompt('medical_classification_prompt.md')
QUERY_REFINEMENT_PROMPT = load_prompt('query_refinement_prompt.md')

# Document Processing Prompts
MEDICAL_IMAGE_ANALYSIS_PROMPT = load_prompt('medical_image_analysis_prompt.md')
IMAGE_INITIAL_ANALYSIS_PROMPT = load_prompt('image_initial_analysis_prompt.md')
DOCUMENT_INITIAL_ANALYSIS_PROMPT = load_prompt('document_initial_analysis_prompt.md')
GENERAL_DOCUMENT_ANALYSIS_PROMPT = load_prompt('general_document_analysis_prompt.md')
MEDICAL_CONTENT_CLASSIFICATION_PROMPT = load_prompt('medical_content_classification_prompt.md')
IMAGE_FOLLOWUP_PROMPT = load_prompt('image_followup_prompt.md')
DOCUMENT_FOLLOWUP_PROMPT = load_prompt('document_followup_prompt.md')

# Table Extraction Prompts
TABLE_EXTRACTION_PROMPT = load_prompt('table_extraction_prompt.md')
TABLE_EXTRACTION_SYSTEM_PROMPT = load_prompt('table_extraction_system_prompt.md')

# Response Messages
NON_MEDICAL_RESPONSE = "أنا مساعد طبي متخصص في الإجابة على الأسئلة الطبية فقط. سؤالك يبدو أنه غير متعلق بالمجال الطبي أو الصحي. من فضلك اسأل عن موضوع متعلق بالصحة أو الطب."

ERROR_RESPONSE = "عذراً، حدث خطأ في معالجة استفسارك. يرجى المحاولة مرة أخرى."

NO_DOCUMENTS_RESPONSE = "عذراً، لا أجد معلومات كافية حول هذا الموضوع في قاعدة البيانات الحالية."

# UI Messages
UI_MESSAGES = {
    "system_ready": "✅ System Ready!",
    "system_failed": "❌ Initialization Failed",
    "conversation_cleared": "✅ Conversation cleared!",
    "login_success": "✅ Login successful! Redirecting...",
    "login_failed": "❌ Invalid credentials. Please try again.",
    "initialize_first": "❌ Initialize system first",
    "no_results": "No relevant results found",
    "processing": "🔍 Processing your question...",
}

# Collection Names
MILVUS_COLLECTION_NAME = "altibbi_articles"
QDRANT_COLLECTION_NAME = "altibbi_articles"

# Conversation Settings
MAX_CONVERSATION_HISTORY = 10
MAX_HISTORY_MESSAGES = 8
MAX_RECENT_QUESTIONS = 3

# Response Generation Settings
DEFAULT_TOP_K = 10
MIN_CONTENT_LENGTH = 50
MAX_QUERY_LENGTH = 500
MIN_QUERY_LENGTH = 5
