"""
Document Processor for Medical Content
Handles file extraction, medical classification, and AI analysis of uploaded documents
"""

import io
import json
from typing import Dict, Any, Optional, Tuple
from openai import OpenAI
import base64

from utils.token_tracker import TokenTracker
from config.constants import (
    MEDICAL_IMAGE_ANALYSIS_PROMPT,
    IMAGE_INITIAL_ANALYSIS_PROMPT,
    DOCUMENT_INITIAL_ANALYSIS_PROMPT,
    GENERAL_DOCUMENT_ANALYSIS_PROMPT,
    MEDICAL_CONTENT_CLASSIFICATION_PROMPT,
    IMAGE_FOLLOWUP_PROMPT,
    DOCUMENT_FOLLOWUP_PROMPT
)
import re


class DocumentProcessor:
    """
    Process uploaded documents:
    1. Extract text/content from various formats
    2. Classify as medical or non-medical
    3. Generate initial AI analysis/insight
    """
    
    def __init__(
        self, 
        client: OpenAI,
        model: str = "gpt-4o-mini",
        token_tracker: Optional[TokenTracker] = None
    ):
        self.client = client
        self.model = model
        self.token_tracker = token_tracker
    
    def _clean_educational_language(self, text: str) -> str:
        """
        Remove educational framing and disclaimers from AI responses.
        Also fixes formatting issues like colons causing line breaks.
        Makes the output more direct and professional for end users.
        
        Args:
            text: Original AI response with educational framing
        
        Returns:
            Cleaned text with educational language removed
        """
        if not text:
            return text
        
        # Patterns to remove (educational disclaimers and framing)
        patterns_to_remove = [
            r'هذا\s+(?:مجرد\s+)?وصف\s+تعليمي.*?(?:\.|$)',
            r'هذا\s+(?:وصف|تحليل)\s+تعليمي\s+فقط.*?(?:\.|$)',
            r'للتشخيص\s+والعلاج.*?طبيب\s+مختص.*?(?:\.|$)',
            r'يجب\s+استشارة\s+طبيب\s+مختص.*?(?:\.|$)',
            r'لا\s+يمثل\s+تشخيصاً?\s+طبياً?.*?(?:\.|$)',
            r'\*\*ملاحظة\s+مهمة\*\*:?\s*.*?(?:\n\n|\n(?=[^\n])|$)',
            r'ملاحظة\s+مهمة:?\s*.*?(?:\n\n|\n(?=[^\n])|$)',
            r'الملاحظات\s+التعليمية:?\s*\n',
            r'\*\*الملاحظات\s+التعليمية\*\*:?\s*\n',
        ]
        
        cleaned_text = text
        for pattern in patterns_to_remove:
            cleaned_text = re.sub(pattern, '', cleaned_text, flags=re.IGNORECASE | re.DOTALL)
        
        # Fix formatting: Remove colons that cause line breaks in markdown
        # Replace "**Header**:" with "**Header**" (colon after bold headers)
        cleaned_text = re.sub(r'(\*\*[^*]+\*\*)\s*:', r'\1', cleaned_text)
        
        # Also fix Arabic colons after regular text labels
        cleaned_text = re.sub(r'([^\n]+)\s*:\s*\n', r'\1\n', cleaned_text)
        
        # Remove excessive newlines
        cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
        
        # Remove trailing/leading whitespace
        cleaned_text = cleaned_text.strip()
        
        return cleaned_text
    
    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """
        Extract text from PDF file
        
        Args:
            pdf_content: Binary PDF content
        
        Returns:
            Extracted text
        """
        try:
            import PyPDF2
            pdf_file = io.BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
        except ImportError:
            return "[PDF text extraction requires PyPDF2 library]"
        except Exception as e:
            return f"[Error extracting PDF text: {str(e)}]"
    
    def extract_text_from_image(self, image_content: bytes, file_extension: str) -> str:
        """
        Extract text from image using OpenAI Vision API
        
        Args:
            image_content: Binary image content
            file_extension: File extension (.jpg, .png, etc.)
        
        Returns:
            Extracted text description
        """
        try:
            # Encode image to base64
            base64_image = base64.b64encode(image_content).decode('utf-8')
            
            # Determine image format
            image_format = file_extension.lower().replace('.', '')
            if image_format == 'jpg':
                image_format = 'jpeg'
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical imaging and clinical photography analysis assistant. Analyze ANY health-related image including medical scans, clinical photographs of injuries, wounds, skin conditions, or any medical/health content. Provide detailed descriptions and relevant medical context in Arabic. Always identify medical/health content appropriately."
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": MEDICAL_IMAGE_ANALYSIS_PROMPT
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/{image_format};base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=1500
            )
            
            # Track token usage
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response,
                    call_type="extraction",
                    model="gpt-4o-mini"  
                )
            
            extracted_content = response.choices[0].message.content.strip()
            
            # Clean educational language before returning
            cleaned_content = self._clean_educational_language(extracted_content)
            
            return cleaned_content
        
        except Exception as e:
            return f"[Error extracting text from image: {str(e)}]"
    
    def classify_medical_content(self, content: str) -> Dict[str, Any]:
        """
        Classify if document content is medical-related
        
        Args:
            content: Text content to classify
        
        Returns:
            Dictionary with 'is_medical', 'confidence', and 'reason'
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MEDICAL_CONTENT_CLASSIFICATION_PROMPT},
                    {"role": "user", "content": f"Classify this content:\n\n{content[:2000]}"}  # Limit to 2000 chars
                ],
                max_tokens=150,
                temperature=0.2
            )
            
            # Track token usage
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response,
                    call_type="classification",
                    model=self.model
                )
            
            result_text = response.choices[0].message.content.strip()
            
            # Try to extract JSON if it's wrapped in markdown code blocks
            # if result_text.startswith("```"):
            #     # Remove markdown code block formatting
            #     result_text = re.sub(r'^```(?:json)?\s*', '', result_text)
            #     result_text = re.sub(r'\s*```$', '', result_text)
            #     result_text = result_text.strip()
            
            result = json.loads(result_text)
            
            return {
                "is_medical": result.get("is_medical", False),
                "confidence": result.get("confidence", 0.0),
                "reason": result.get("reason", "")
            }
        
        except json.JSONDecodeError as e:
            # JSON parsing error - treat as medical with lower confidence
            return {
                "is_medical": True,
                "confidence": 0.5,
                "reason": f"تعذر التصنيف (خطأ في التنسيق)، تم اعتباره طبياً احتياطياً"
            }
        except Exception as e:
            # Other errors - safe fallback: treat as medical
            return {
                "is_medical": True,
                "confidence": 0.5,
                "reason": f"تعذر التصنيف، تم اعتباره طبياً احتياطياً: {str(e)}"
            }
    
    def generate_initial_analysis(
        self, 
        content: str, 
        document_type: str,
        is_medical: bool
    ) -> str:
        """
        Generate initial AI analysis/insight on the document
        
        Args:
            content: Document content/text (or image analysis)
            document_type: Type of document (pdf, image, text)
            is_medical: Whether content is medical
        
        Returns:
            AI-generated analysis in Arabic
        """
        if is_medical:
            if document_type == 'image':
                analysis_prompt = IMAGE_INITIAL_ANALYSIS_PROMPT
            else:
                analysis_prompt = DOCUMENT_INITIAL_ANALYSIS_PROMPT
        else:
            analysis_prompt = GENERAL_DOCUMENT_ANALYSIS_PROMPT
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": analysis_prompt},
                    {"role": "user", "content": f"حلل هذا المستند ({document_type}):\n\n{content[:3000]}"}  # Limit to 3000 chars
                ],
                max_tokens=800,
                temperature=0.3
            )
            
            # Track token usage
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response,
                    call_type="generation",
                    model=self.model
                )
            
            analysis = response.choices[0].message.content.strip()
            
            # Clean educational language for images
            if document_type == 'image':
                analysis = self._clean_educational_language(analysis)
            
            return analysis
        
        except Exception as e:
            return f"تعذر توليد التحليل: {str(e)}"
    
    def process_document(
        self,
        file_content: bytes,
        file_name: str,
        file_extension: str
    ) -> Dict[str, Any]:
        """
        Complete document processing pipeline:
        1. Extract text
        2. Classify as medical
        3. Generate initial analysis
        
        Args:
            file_content: Binary file content
            file_name: Name of file
            file_extension: File extension (.pdf, .jpg, .txt, etc.)
        
        Returns:
            Dictionary with all processed information
        """
        # Determine document type
        file_ext_lower = file_extension.lower()
        
        if file_ext_lower == '.pdf':
            document_type = 'pdf'
            extracted_text = self.extract_text_from_pdf(file_content)
        elif file_ext_lower in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
            document_type = 'image'
            extracted_text = self.extract_text_from_image(file_content, file_ext_lower)
        elif file_ext_lower == '.txt':
            document_type = 'text'
            extracted_text = file_content.decode('utf-8', errors='ignore')
        else:
            document_type = 'unknown'
            extracted_text = "[نوع الملف غير مدعوم]"
        
        # Classify as medical or not
        classification = self.classify_medical_content(extracted_text)
        
        # Generate initial analysis
        initial_analysis = self.generate_initial_analysis(
            extracted_text,
            document_type,
            classification['is_medical']
        )
        
        return {
            "document_type": document_type,
            "extracted_text": extracted_text,
            "is_medical": classification['is_medical'],
            "medical_confidence": classification['confidence'],
            "medical_reason": classification['reason'],
            "initial_analysis": initial_analysis,
            "file_name": file_name,
            "file_size": len(file_content)
        }
    
    def generate_followup_response(
        self,
        user_question: str,
        document_context: str,
        conversation_history: list,
        document_type: str = "text"
    ) -> str:
        """
        Generate AI response to follow-up questions about the document
        
        Args:
            user_question: User's follow-up question
            document_context: Original document content (text or image analysis)
            conversation_history: Previous messages in conversation
            document_type: Type of document (pdf, image, text)
        
        Returns:
            AI-generated response in Arabic
        """
        if document_type == 'image':
            system_prompt = IMAGE_FOLLOWUP_PROMPT
        else:
            system_prompt = DOCUMENT_FOLLOWUP_PROMPT
        
        try:
            # Build conversation context
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"المستند:\n\n{document_context[:2000]}"}
            ]
            
            # Add conversation history (last 5 exchanges)
            for msg in conversation_history[-10:]:
                messages.append({
                    "role": msg.get('role', 'user'),
                    "content": msg.get('content', '')
                })
            
            # Add current question
            messages.append({"role": "user", "content": user_question})
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=1000,
                temperature=0.3
            )
            
            # Track token usage
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response,
                    call_type="generation",
                    model=self.model
                )
            
            followup_response = response.choices[0].message.content.strip()
            
            # Clean educational language for images
            if document_type == 'image':
                followup_response = self._clean_educational_language(followup_response)
            
            return followup_response
        
        except Exception as e:
            return f"عذراً، حدث خطأ في معالجة سؤالك: {str(e)}"
