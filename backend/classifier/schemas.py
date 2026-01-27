from pydantic import BaseModel, Field
from typing import List, Optional

# --- Request Model ---
class EmailClassificationRequest(BaseModel):
    """
    Request model for the /classify endpoint.
    Contains the raw email data to be processed.
    """
    email_id: int = Field(..., description="Unique identifier for the email.")
    subject: str = Field(..., description="Subject line of the email.")
    body: str = Field(..., description="Full text body of the email.")

# --- Response Models ---
class ExtractedData(BaseModel):
    """
    Model for extracted data, dynamically populated based on email category.
    All fields are optional as not all categories will have all types of data.
    """
    company_name: Optional[str] = Field(None, description="Name of the company/organization extracted.")
    role_title: Optional[str] = Field(None, description="Job title/position extracted.")
    external_ref_id: Optional[str] = Field(None, description="External reference ID or job code extracted.")
    extracted_date: Optional[str] = Field(None, description="Any relevant date mentioned in the email.")
    date_context: Optional[str] = Field(None, description="Context for the extracted date (e.g., 'interview', 'assessment').")
    job_links: Optional[List[str]] = Field(None, description="List of job application/posting links extracted from opportunity emails.")
    
    # Placeholder for other potential extractions
    # interview_details: Optional[Dict] = Field(None, description="Structured interview details.")
    # assessment_details: Optional[Dict] = Field(None, description="Structured assessment details.")

class EmailClassificationResponse(BaseModel):
    """
    Response model for the /classify endpoint.
    Contains the classification result and any extracted data.
    """
    email_id: int = Field(..., description="Unique identifier for the email processed.")
    category: str = Field(..., description="Classified category of the email (e.g., 'INTERVIEW_SIGNAL', 'OPPORTUNITY_SIGNAL', 'NON_JOB').")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score of the classification.")
    extracted_data: ExtractedData = Field(..., description="Extracted data based on the email's category.")
