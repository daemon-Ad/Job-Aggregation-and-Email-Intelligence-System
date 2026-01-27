"""
Module for handling interactions with an LLM for email classification.
This version is adapted to use the Google Gemini API.
"""
import os
from google import genai  # FIXED IMPORT
import json
import logging
from typing import Optional, Tuple

# Set up logging
logger = logging.getLogger(__name__)

# Try to load .env for local development, but don't fail if it doesn't exist
try:
    from dotenv import load_dotenv
    load_dotenv()
    logger.debug("Loaded .env file for local development")
except ImportError:
    logger.debug("python-dotenv not installed, using environment variables directly")
except Exception as e:
    logger.debug(f"Could not load .env: {e}")

# Constants
FALLBACK_CONFIDENCE = 0.75
VALID_CATEGORIES = {
    "INTERVIEW_SIGNAL", "ASSESSMENT_SIGNAL", "OFFER_SIGNAL", 
    "APPLICATION_ACK", "REJECTION_SIGNAL", "OPPORTUNITY_SIGNAL", "NON_JOB"
}

def _get_client():
    """Get configured Gemini client."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY environment variable not set")
        raise ValueError("GEMINI_API_KEY must be set")
    
    return genai.Client(api_key=api_key)


async def classify_with_llm(
    subject: str, 
    body: str, 
    rule_based_category_hint: Optional[str] = None
) -> Tuple[Optional[str], Optional[float]]:
    """
    Classifies an email using the Google Gemini API.
    
    Args:
        subject (str): The cleaned subject of the email.
        body (str): The cleaned body of the email.
        rule_based_category_hint (Optional[str]): A category suggested by the rule-based system.
                                                  
    Returns:
        Tuple[Optional[str], Optional[float]]: (category, confidence) or (None, None) on failure.
    """
    try:
        client = _get_client()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return None, None

    prompt = f"""
Analyze the following email and classify it.

**Instructions:**
1.  First, classify the email into EXACTLY ONE of the following categories:
    - INTERVIEW_SIGNAL
    - ASSESSMENT_SIGNAL
    - OFFER_SIGNAL
    - APPLICATION_ACK
    - REJECTION_SIGNAL
    - OPPORTUNITY_SIGNAL
    - NON_JOB
2.  The rule-based system suggested the category: '{rule_based_category_hint}'. Use this as a strong hint. If the email clearly matches this hint, use it. Otherwise, classify based on the content.
3.  Provide a confidence score between 0.0 and 1.0.
4.  Your response MUST be a valid JSON object with the keys "category" and "confidence".

**Email Content:**
Subject: {subject}

Body: {body}
"""

    try:
        # Use the new SDK async method
        response = await client.aio.models.generate_content(
            model='gemini-1.5-flash',
            contents=prompt,
            config=genai.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            )
        )
        
        response_text = response.text
        llm_output = json.loads(response_text)
        
        category = llm_output.get("category")
        confidence = float(llm_output.get("confidence", 0.0))

        # Validate the output from the LLM
        if category not in VALID_CATEGORIES:
            logger.warning(f"LLM returned invalid category: {category}. Using rule-based hint.")
            return rule_based_category_hint, FALLBACK_CONFIDENCE

        return category, confidence

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM response as JSON: {e}")
        return rule_based_category_hint, FALLBACK_CONFIDENCE
    
    except Exception as e:
        logger.error(f"Unexpected error during Gemini API call: {e}", exc_info=True)
        return rule_based_category_hint, FALLBACK_CONFIDENCE
