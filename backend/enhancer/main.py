# backend/enhancer/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import Optional
from scraper import enhance_job_details # We will create this scraper module next

app = FastAPI(
    title="Job Details Enhancer API",
    description="Receives a URL and returns structured job posting data.",
)

class EnhanceRequest(BaseModel):
    url: HttpUrl

class JobDetailsResponse(BaseModel):
    company: Optional[str] = None
    position: Optional[str] = None
    source: Optional[str] = None
    applyUrl: Optional[HttpUrl] = None
    jobId: Optional[str] = None
    url: Optional[HttpUrl] = None
    metadata: Optional[dict] = None

@app.post("/enhance", response_model=JobDetailsResponse)
async def enhance_url(request: EnhanceRequest):
    try:
        # The core logic will be in the scraper module
        job_details = await enhance_job_details(str(request.url))
        return job_details
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process URL: {e}")
