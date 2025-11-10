# Prompts Directory

This directory contains all system prompts used by the Altibbi medical chatbot. Storing prompts in markdown files makes them easier to:
- Read and edit
- Version control
- Collaborate on
- Test different variations

## Prompt Files

### Core Chatbot Prompts

#### 1. system_prompt.md
The main system prompt used by the response generator. This defines the AI assistant's role, behavior, and rules when answering medical questions.

#### 2. medical_classification_prompt.md
Used to classify whether a user's query is medical or non-medical. Contains examples and classification criteria.

#### 3. query_refinement_prompt.md
Used to refine user queries based on conversation context. Helps make follow-up questions more clear and self-contained.

### Document Processing Prompts

#### 4. medical_image_analysis_prompt.md
Used for analyzing medical images (X-rays, MRIs, scans) with OpenAI Vision API. Provides detailed analysis with anatomical descriptions and medical observations.

#### 5. image_initial_analysis_prompt.md
Used for generating initial analysis report for uploaded medical images. Provides structured medical assessment.

#### 6. document_initial_analysis_prompt.md
Used for analyzing medical documents (PDFs, text files). Extracts key information and provides summary.

#### 7. general_document_analysis_prompt.md
Used for analyzing non-medical documents. Provides general content summary.

#### 8. medical_content_classification_prompt.md
Used to classify whether document content is medical or non-medical. Returns JSON with classification result.

#### 9. image_followup_prompt.md
System prompt for answering follow-up questions about medical images. Maintains context of previous analysis.

#### 10. document_followup_prompt.md
System prompt for answering follow-up questions about medical documents. Maintains context of document content.

### Table Extraction Prompts

#### 11. table_extraction_prompt.md
Main prompt for extracting tabular data from medical test result images. Includes JSON schema and extraction instructions.

#### 12. table_extraction_system_prompt.md
System prompt for table extraction feature. Defines the AI's role as a data extraction specialist.

## Usage

Prompts are loaded automatically by the application using the `load_prompt()` function in `config/constants.py`.

## Editing Prompts

To modify a prompt:
1. Edit the corresponding `.md` file
2. Restart the application to load the new prompt
3. Test the changes thoroughly

## Placeholders

Some prompts contain placeholders that are filled in at runtime:
- `{query}` - The user's question
- `{previous_questions}` - List of previous questions
- `{current_question}` - The current question to refine
