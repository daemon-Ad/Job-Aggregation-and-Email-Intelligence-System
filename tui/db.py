# tui/db.py
import os
import psycopg2
from psycopg2.extras import DictCursor
from dotenv import load_dotenv
from urllib.parse import urlparse

# Load environment variables from the root .env file
# Assuming the TUI is run from the project root or the tui/ directory
# If run from tui/, '..' will go to project root
dotenv_path = os.path.join(os.path.dirname(__file__), '..', 'envs', '.env')
if not os.path.exists(dotenv_path):
    # Fallback if run from project root, though this assumes tui/db.py is executed
    dotenv_path = os.path.join(os.getcwd(), 'envs', '.env')

load_dotenv(dotenv_path=dotenv_path)

def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD"),
            port=os.getenv("DB_PORT", "5433") # Default to your exposed port
        )
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        # In a real app, you'd handle this more gracefully, e.g., raise a custom exception
        raise

def get_opportunities():
    """Fetches job opportunities from the database."""
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=DictCursor) as cur:
            # Note: `link_text` is not used in your current `opportunities` table schema.
            # We'll fetch id and apply_url.
            cur.execute("SELECT id, apply_url FROM opportunities ORDER BY discovered_at DESC LIMIT 100;")
            opportunities = cur.fetchall()
        conn.close()
        return opportunities
    except Exception as e:
        print(f"Error fetching opportunities: {e}")
        return []

def get_emails_for_review():
    """
    Fetches emails that need review.
    This includes any email that isn't classified as OPPORTUNITY_SIGNAL or NON_JOB.
    """
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=DictCursor) as cur:
            # This query assumes you have an 'events' table that logs classifications.
            # We find the latest 'EMAIL_CLASSIFIED' event for each email.
            cur.execute("""
                SELECT
                    e.email_id,
                    e.sender,
                    e.subject,
                    coalesce(lc.category, 'UNCATEGORIZED') as category -- Use 'UNCATEGORIZED' if no classification event
                FROM emails e
                LEFT JOIN (
                    SELECT
                        CAST(payload ->> 'email_id' AS INTEGER) as email_id,
                        payload ->> 'category' as category,
                        created_at,
                        ROW_NUMBER() OVER(PARTITION BY CAST(payload ->> 'email_id' AS INTEGER) ORDER BY created_at DESC) as rn
                    FROM events
                    WHERE event_type = 'EMAIL_CLASSIFIED'
                ) lc ON e.email_id = lc.email_id AND lc.rn = 1
                WHERE
                    coalesce(lc.category, 'UNCATEGORIZED') NOT IN ('OPPORTUNITY_SIGNAL', 'NON_JOB')
                ORDER BY
                    e.received_at DESC
                LIMIT 100;
            """)
            emails = cur.fetchall()
        conn.close()
        return emails
    except Exception as e:
        print(f"Error fetching emails for review: {e}")
        return []

