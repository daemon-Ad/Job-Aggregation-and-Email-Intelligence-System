# tui/db.py
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(__file__), '..', 'envs', '.env')
if not os.path.exists(dotenv_path):
    dotenv_path = os.path.join(os.getcwd(), 'envs', '.env')
if not os.path.exists(dotenv_path):
    # Try current directory as last resort
    dotenv_path = '.env'

load_dotenv(dotenv_path=dotenv_path)

def get_db_connection():
    """
    Establishes a connection to the PostgreSQL database.
    
    Handles Docker networking:
    - When DB_HOST is a Docker container name (e.g., 'job-postgres'), 
      connects from host machine using 'localhost' with the exposed port (5433)
    - DB_PORT in .env should be the internal Docker port (5432)
    - Connection uses the mapped host port (5433)
    """
    try:
        db_host = os.getenv("DB_HOST", "localhost")
        db_port = os.getenv("DB_PORT", "5432")
        
        # If connecting to a Docker container from host machine,
        # we need to use localhost and the exposed port
        # Docker container exposes 5432 (internal) -> 5433 (host)
        if db_host and db_host != "localhost" and db_host != "127.0.0.1":
            # This is a Docker container name, connect via localhost
            connection_host = "localhost"
            # Use the exposed port (5433) instead of internal port (5432)
            connection_port = "5433" if db_port == "5432" else db_port
        else:
            connection_host = db_host
            connection_port = db_port
        
        conn = psycopg2.connect(
            host=connection_host,
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=connection_port
        )
        return conn
    except Exception as e:
        raise ConnectionError(f"Failed to connect to database: {e}")

def get_opportunities(hours=24, limit=100):
    """
    Fetches job opportunities from the database.
    
    Args:
        hours: Number of hours to look back (default: 24, None for all)
        limit: Maximum number of results (default: 100)
    
    Returns a list of dictionaries with id, apply_url, and discovered_at.
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # If hours is None, get all records up to limit
            if hours is None:
                cur.execute("""
                    SELECT 
                        id, 
                        apply_url,
                        discovered_at
                    FROM opportunities 
                    ORDER BY discovered_at DESC 
                    LIMIT %s;
                """, (limit,))
            else:
                cur.execute("""
                    SELECT 
                        id, 
                        apply_url,
                        discovered_at
                    FROM opportunities 
                    WHERE discovered_at > NOW() - INTERVAL '%s hours'
                    ORDER BY discovered_at DESC 
                    LIMIT %s;
                """, (hours, limit))
            
            opportunities = cur.fetchall()
            # Convert to list of dicts for easier handling
            return [dict(row) for row in opportunities]
    except Exception as e:
        print(f"Error fetching opportunities: {e}")
        raise
    finally:
        if conn:
            conn.close()

def get_emails_for_review():
    """
    Fetches emails that need review.
    Returns email_id, subject, body, and received_at.
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Get emails with their latest classification
            cur.execute("""
                SELECT
                    e.email_id,
                    e.subject,
                    e.body,
                    e.received_at
                FROM emails e
                LEFT JOIN LATERAL (
                    SELECT payload ->> 'category' as category
                    FROM events
                    WHERE event_type = 'EMAIL_CLASSIFIED'
                    AND (payload ->> 'email_id')::INTEGER = e.email_id
                    ORDER BY created_at DESC
                    LIMIT 1
                ) lc ON true
                WHERE
                    COALESCE(lc.category, 'UNCATEGORIZED') NOT IN ('OPPORTUNITY_SIGNAL', 'NON_JOB')
                ORDER BY e.received_at DESC
                LIMIT 100;
            """)
            emails = cur.fetchall()
            return [dict(row) for row in emails]
    except Exception as e:
        # If the complex query fails, fall back to simpler query
        print(f"Error with complex query, trying simple query: {e}")
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        email_id,
                        subject,
                        body,
                        received_at
                    FROM emails
                    ORDER BY received_at DESC
                    LIMIT 100;
                """)
                emails = cur.fetchall()
                return [dict(row) for row in emails]
        except Exception as e2:
            print(f"Error fetching emails (simple query): {e2}")
            raise
    finally:
        if conn:
            conn.close()

def test_connection():
    """Test database connection and return status."""
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            cur.fetchone()
        conn.close()
        return True, "Connection successful"
    except Exception as e:
        return False, str(e)

if __name__ == "__main__":
    # Test script
    print("Testing database connection...")
    print(f"Environment variables:")
    print(f"  DB_HOST: {os.getenv('DB_HOST')}")
    print(f"  DB_PORT: {os.getenv('DB_PORT')}")
    print(f"  DB_NAME: {os.getenv('DB_NAME')}")
    print(f"  DB_USER: {os.getenv('DB_USER')}")
    print()
    
    # Show actual connection details
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    if db_host and db_host != "localhost" and db_host != "127.0.0.1":
        connection_host = "localhost"
        connection_port = "5433" if db_port == "5432" else db_port
        print(f"Docker setup detected:")
        print(f"  Container: {db_host} (internal port {db_port})")
        print(f"  Connecting to: {connection_host}:{connection_port} (exposed port)")
    else:
        print(f"Connecting to: {db_host}:{db_port}")
    print()
    
    success, message = test_connection()
    print(f"Connection: {'✓' if success else '✗'} - {message}")
    
    if success:
        print("\nFetching opportunities (last 24 hours)...")
        try:
            opps = get_opportunities(hours=24)
            print(f"Found {len(opps)} opportunities in last 24 hours")
            if opps:
                print(f"First opportunity: {opps[0]}")
        except Exception as e:
            print(f"Error: {e}")
        
        print("\nFetching all opportunities (latest 100)...")
        try:
            opps = get_opportunities(hours=None)
            print(f"Found {len(opps)} total opportunities")
        except Exception as e:
            print(f"Error: {e}")
        
        print("\nFetching emails...")
        try:
            emails = get_emails_for_review()
            print(f"Found {len(emails)} emails for review")
            if emails:
                print(f"First email (subject): {emails[0].get('subject', 'N/A')}")
        except Exception as e:
            print(f"Error: {e}")
