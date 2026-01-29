# backend/enhancer/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, Dict, Any
import logging
from scraper import enhance_job_details

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Job Details Enhancer API",
    description="Receives a job posting URL and returns structured job data.",
    version="1.0.0"
)

# Add CORS middleware for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this based on your needs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EnhanceRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL of the job posting to scrape")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://jobs.lever.co/example-company/abc-123"
            }
        }


class JobDetailsResponse(BaseModel):
    company: Optional[str] = Field(None, description="Company name")
    position: Optional[str] = Field(None, description="Job position/title")
    source: Optional[str] = Field(None, description="Job board or platform name")
    applyUrl: Optional[str] = Field(None, description="URL to apply for the job")
    jobId: Optional[str] = Field(None, description="Job ID or requisition number")
    url: Optional[str] = Field(None, description="Original URL provided")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "company": "Example Corp",
                "position": "Senior Software Engineer",
                "source": "Lever",
                "applyUrl": "https://jobs.lever.co/example-company/abc-123",
                "jobId": "abc-123",
                "url": "https://jobs.lever.co/example-company/abc-123",
                "metadata": {
                    "title": "Senior Software Engineer - Example Corp",
                    "location": "San Francisco, CA",
                    "url_domain": "jobs.lever.co"
                }
            }
        }


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "online",
        "service": "Job Details Enhancer API",
        "version": "1.0.0"
    }


@app.post("/enhance", response_model=JobDetailsResponse)
async def enhance_url(request: EnhanceRequest):
    """
    Extract job details from any job posting URL.
    
    Works with all job platforms using intelligent generic extraction.
    """
    url_str = str(request.url)
    logger.info(f"Processing URL: {url_str}")
    
    try:
        job_details = await enhance_job_details(url_str)
        logger.info(f"Successfully extracted data from {job_details.get('source', 'unknown source')}")
        return job_details
    
    except Exception as e:
        logger.error(f"Failed to process URL {url_str}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Failed to process URL",
                "message": str(e),
                "url": url_str
            }
        )


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
