"""
Main FastAPI application for the Classifier Service.

This service exposes an endpoint to classify emails and extract relevant data.
It acts as a smart, stateless text processor, orchestrated by n8n.
"""
from fastapi import FastAPI, HTTPException
from typing import Optional
import logging

# Import configuration FIRST to load environment variables
from config import config

# Import Pydantic models
from schemas import EmailClassificationRequest, EmailClassificationResponse, ExtractedData

# Import core logic modules
from rules import rule_based_classify
from extractor import extract_all_data, find_best_job_links
from llm_handler import classify_with_llm
from text_cleaner import clean_email

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize the FastAPI application
app = FastAPI(
    title="Job Application Intelligence Classifier",
    description="A service to classify job-related emails and extract key information.",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """Validate configuration and log settings on startup"""
    try:
        config.validate()
        config.log_config()
    except ValueError as e:
        logger.error(f"Startup failed: {e}")
        raise


@app.post("/classify", response_model=EmailClassificationResponse)
async def classify_email_endpoint(request_data: EmailClassificationRequest):
    """
    Main classification endpoint.
    Receives email content, cleans it, classifies it, and then extracts
    relevant data based on the determined category.
    """
    try:
        # --- 1. Clean the input and separate URLs ---
        # The text cleaner now returns the cleaned text AND a list of original URLs
        cleaned_subject, _ = clean_email(request_data.subject, is_subject=True)
        cleaned_body, original_urls = clean_email(request_data.body)
        
        # --- 2. First-Pass Classification (Rule-Based) ---
        # Classification is done on the URL-redacted text to save tokens/time
        category, confidence, use_llm = rule_based_classify(cleaned_subject, cleaned_body)

        # --- 3. Second-Pass Classification (LLM Fallback) ---
        if use_llm and config.USE_LLM:
            llm_category, llm_confidence = await classify_with_llm(cleaned_subject, cleaned_body, category)
            if llm_category:
                category = llm_category
                confidence = llm_confidence

        # --- 4. Conditional Data Extraction ---
        extracted_data = ExtractedData() # Initialize with default null values

        
        if category == "OPPORTUNITY_SIGNAL":
            # For opportunities, we now process the original URLs we saved earlier
            if original_urls:
                # This function will contain the logic from httpx_find.py to score and find the best links
                best_links = find_best_job_links(original_urls)
                extracted_data.job_links = best_links

        elif category != "NON_JOB":
            # For these categories, we extract data from the text itself
            full_text = cleaned_subject + " " + cleaned_body
            extracted_data = extract_all_data(full_text, category)
            
        # --- 5. Assemble and Return the Final Response ---
        return EmailClassificationResponse(
            email_id=request_data.email_id,
            category=category,
            confidence=confidence,
            extracted_data=extracted_data
        )

    except Exception as e:
        # Log the full error for debugging
        logger.error(f"Error in /classify endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {str(e)}")


@app.get("/health", status_code=200)
def health_check():
    """Simple health check endpoint to confirm the service is running."""
    return {
        "status": "healthy",
        "llm_enabled": config.USE_LLM
    }
