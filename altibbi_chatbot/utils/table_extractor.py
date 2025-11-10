"""
Table Extractor for Medical Test Results
Extracts tabular data from images (blood tests, lab results, etc.) and converts to structured format
"""

import base64
import json
import pandas as pd
from typing import Dict, Any, List, Optional
from openai import OpenAI
from io import BytesIO

from config.constants import TABLE_EXTRACTION_PROMPT, TABLE_EXTRACTION_SYSTEM_PROMPT


class TableExtractor:
    """
    Extract table data from medical test result images
    Uses OpenAI Vision API to identify and structure table data
    """

    def __init__(self, client: OpenAI, model: str = "gpt-4o-mini"):
        """
        Initialize Table Extractor
        
        Args:
            client: OpenAI client instance
            model: Model to use (gpt-4o for vision capabilities)
        """
        self.client = client
        self.model = model
    
    def extract_table_from_image(
        self, 
        image_content: bytes, 
        file_extension: str
    ) -> Dict[str, Any]:
        """
        Extract table data from medical test result image
        
        Args:
            image_content: Binary image content
            file_extension: File extension (.jpg, .png, etc.)
        
        Returns:
            Dictionary containing:
                - success: bool
                - table_data: List of dictionaries (rows)
                - headers: List of column names
                - raw_text: Raw extracted text
                - error: Optional error message
        """
        try:
            
            base64_image = base64.b64encode(image_content).decode('utf-8')
            
            # Determine image format
            image_format = file_extension.lower().replace('.', '')
            if image_format == 'jpg':
                image_format = 'jpeg'
            
            # Call Vision API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": TABLE_EXTRACTION_SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": TABLE_EXTRACTION_PROMPT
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
                max_tokens=2000,
                temperature=0.1  # Low temperature for accuracy
            )
            
            # Parse response
            response_text = response.choices[0].message.content.strip()
            
            # Clean response (remove markdown code blocks if present)
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON
            result = json.loads(response_text)
            
            # Validate structure
            if not result.get('success', False) or not result.get('table_detected', False):
                return {
                    'success': False,
                    'error': 'لم يتم اكتشاف جدول في الصورة',
                    'table_data': [],
                    'headers': [],
                    'raw_text': response_text
                }
            
            return {
                'success': True,
                'table_data': result.get('data', []),
                'headers': result.get('headers', []),
                'metadata': result.get('metadata', {}),
                'raw_text': response_text,
                'error': None
            }
        
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'خطأ في تحليل البيانات: {str(e)}',
                'table_data': [],
                'headers': [],
                'raw_text': response_text if 'response_text' in locals() else ''
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': f'خطأ في استخراج الجدول: {str(e)}',
                'table_data': [],
                'headers': [],
                'raw_text': ''
            }
    
    def export_to_excel(
        self, 
        table_data: List[Dict], 
        headers: List[str],
        metadata: Optional[Dict] = None
    ) -> bytes:
        """
        Export table data to Excel format
        
        Args:
            table_data: List of dictionaries representing rows
            headers: List of column names
            metadata: Optional metadata to include
        
        Returns:
            Binary Excel file content
        """
        try:
            # Create DataFrame
            df = pd.DataFrame(table_data, columns=headers)
            
            # Create Excel file in memory
            output = BytesIO()
            
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Write main data
                df.to_excel(writer, sheet_name='نتائج الفحوصات', index=False)
                
                # Write metadata if available
                if metadata:
                    metadata_df = pd.DataFrame([metadata])
                    metadata_df.to_excel(writer, sheet_name='معلومات إضافية', index=False)
                
                # Auto-adjust column widths
                worksheet = writer.sheets['نتائج الفحوصات']
                for idx, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).apply(len).max(),
                        len(str(col))
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = max_length + 2
            
            output.seek(0)
            return output.read()
        
        except Exception as e:
            raise Exception(f"Error creating Excel file: {str(e)}")
    
    def export_to_csv(
        self, 
        table_data: List[Dict], 
        headers: List[str]
    ) -> str:
        """
        Export table data to CSV format
        
        Args:
            table_data: List of dictionaries representing rows
            headers: List of column names
        
        Returns:
            CSV string content
        """
        try:
            df = pd.DataFrame(table_data, columns=headers)
            return df.to_csv(index=False, encoding='utf-8-sig')  # UTF-8 with BOM for Arabic
        
        except Exception as e:
            raise Exception(f"Error creating CSV file: {str(e)}")
