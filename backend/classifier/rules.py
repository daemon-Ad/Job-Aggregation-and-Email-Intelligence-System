"""
Module for rule-based email classification.
Contains patterns for various categories and a function to apply these rules.
"""

import re
from typing import Tuple

# Rule-based patterns for each category
PATTERNS = {
    "INTERVIEW_SIGNAL": [
        r"interview.*schedul",
        r"invite.*interview",
        r"discussion.*schedule",
        r"meeting.*schedule",
        r"call.*schedule",
        r"schedule.*interview",
        r"interview.*invite",
        r"telephonic.*round",
        r"video.*interview",
        r"zoom.*interview"
    ],
    "ASSESSMENT_SIGNAL": [
        r"assessment",
        r"coding.*test",
        r"technical.*test",
        r"complete.*test",
        r"online.*test",
        r"hackerrank",
        r"codility",
        r"test.*link",
        r"assignment",
        r"screening.*test"
    ],
    "OFFER_SIGNAL": [
        r"offer.*letter",
        r"pleased.*offer",
        r"happy.*offer",
        r"congratulations.*selected",
        r"joining.*date",
        r"offer.*acceptance",
        r"compensation.*package",
        r"letter.*of.*intent"
    ],
    "APPLICATION_ACK": [
        r"application.*received",
        r"thank.*applying",
        r"received.*application",
        r"application.*under.*review",
        r"acknowledge.*application",
        r"reviewing.*application"
    ],
    "REJECTION_SIGNAL": [
        r"regret.*inform",
        r"not.*moving.*forward",
        r"unfortunately.*not.*selected",
        r"position.*filled",
        r"better.*fit",
        r"not.*selected",
        r"unable.*proceed",
        r"pursuing.*other.*candidates"
    ],
    "OPPORTUNITY_SIGNAL": [
        r"job.*alert",
        r"hiring.*for",
        r"new.*opening",
        r"jobs.*for.*you",
        r"apply.*now",
        r"job.*recommendation",
        r"opportunities.*for",
        r"positions.*available",
        r"we're.*hiring",
        r"top.*companies.*hiring",
        r"career.*newsletter",
        r"new.*roles"
    ]
}

# NON_JOB indicators - These are strong indicators that an email is not job-related.
NON_JOB_KEYWORDS = [
    'unsubscribe', 'newsletter', 'marketing', 'promotional',
    'sale', 'discount', 'special offer', 'deal', 'shop now',
    'free shipping', 'limited time', 'your daily digest', 'update from',
    'welcome to', 'getting started', 'start your first', 'why we\'re different'
]

# STRONG non-job senders/subjects that should override everything
STRONG_NON_JOB_PATTERNS = [
    r'welcome to (?!.*(?:team|company|organization))',  # Welcome emails (but not to a team/company)
    r'getting started with',
    r'start your (first|free)',
    r'thanks for (signing up|subscribing|joining)',
    r'verify your (email|account)',
    r'confirm your (email|subscription)',
    r'activate your account',
    r'password reset',
    r'security alert',
]

# Keywords that indicate job context, used to prevent false positives for NON_JOB
JOB_CONTEXT_KEYWORDS = [
    'job', 'position', 'role', 'hiring', 'career', 'interview', 'application',
    'opening', 'vacancy', 'assessment', 'offer', 'candidate', 'resume', 'cv'
]

# Specific patterns that indicate this is about USING a product/service, not a job
PRODUCT_SERVICE_PATTERNS = [
    r'thought partner',
    r'intelligent collaborator',
    r'help(s)? (you|turn)',
    r'start (your|a) (first )?chat',
    r'ask (questions|claude)',
    r'give (tasks|claude)',
    r'what\'s coming next',
]


def rule_based_classify(subject: str, body: str) -> Tuple[str, float, bool]:
    """
    Performs rule-based classification on email subject and body.
    
    Args:
        subject (str): Cleaned email subject.
        body (str): Cleaned email body.
        
    Returns:
        Tuple[str, float, bool]: (category, confidence, should_use_llm_fallback)
    """
    text = (subject + " " + body).lower()
    
    # --- 0. Check for STRONG non-job patterns (highest priority) ---
    # These override everything else
    for pattern in STRONG_NON_JOB_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return "NON_JOB", 0.95, False
    
    # Check for product/service onboarding patterns
    product_pattern_count = sum(1 for pattern in PRODUCT_SERVICE_PATTERNS if re.search(pattern, text, re.IGNORECASE))
    if product_pattern_count >= 2:  # Multiple product patterns = definitely not a job email
        return "NON_JOB", 0.9, False
    
    # --- 1. Strong NON_JOB filter ---
    # Check for strong non-job indicators IF there's no strong job context.
    non_job_score = sum(1 for keyword in NON_JOB_KEYWORDS if keyword in text)
    has_strong_job_context = any(keyword in text for keyword in JOB_CONTEXT_KEYWORDS)
    
    # More nuanced NON_JOB detection:
    # - If 2+ non-job keywords AND no job context = NON_JOB
    # - If 3+ non-job keywords even with weak job context = NON_JOB
    if non_job_score >= 3:
        return "NON_JOB", 0.9, False
    if non_job_score >= 2 and not has_strong_job_context:
        return "NON_JOB", 0.85, False

    # --- 2. Score each defined category ---
    scores = {}
    for category_name, patterns in PATTERNS.items():
        score = sum(1 for pattern in patterns if re.search(pattern, text, re.IGNORECASE))
        if score > 0:
            scores[category_name] = score
    
    # --- 3. Determine best category or fallback ---
    if not scores:
        # No specific pattern matched. This might be a true NON_JOB or a subtle OPPORTUNITY.
        # If there's any job context (even if not strong), lean towards opportunity
        if has_strong_job_context:
            return "OPPORTUNITY_SIGNAL", 0.5, True  # Unsure, suggest LLM fallback
        return "NON_JOB", 0.7, False # Likely non-job, slightly higher confidence
    
    # Get the highest scoring category
    max_category = max(scores, key=scores.get)
    max_score = scores[max_category]
    
    # Calculate initial confidence based on pattern matches
    total_patterns_in_category = len(PATTERNS[max_category])
    confidence = min(0.95, (max_score / total_patterns_in_category) * 0.7 + 0.25)

    # --- 4. Decide if LLM fallback is needed ---
    # Use LLM if confidence is low, or if multiple categories score similarly high (ambiguity)
    should_use_llm = False
    if confidence < 0.7:
        should_use_llm = True
    else:
        # Check for ambiguity: if another category is close in score
        sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        if len(sorted_scores) > 1:
            second_best_score = sorted_scores[1][1]
            # If the best score is not significantly higher than the second best
            if (max_score - second_best_score) < (total_patterns_in_category / 3):
                should_use_llm = True

    return max_category, confidence, should_use_llm