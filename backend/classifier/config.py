"""
Centralized configuration management for the Classifier Service.
Handles environment variable loading robustly for both local and Docker environments.
"""
import os
import sys
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_environment_variables():
    """
    Load environment variables from .env file if present.
    Works in both local development and Docker environments.
    Handles malformed .env files gracefully.
    """
    try:
        from dotenv import load_dotenv
        
        # Build a path to the .env file. It's in /envs at the project root.
        # This makes the path relative to this file's location.
        config_dir = Path(__file__).resolve().parent
        env_path = config_dir / '../../envs/.env'
        
        if env_path.exists():
            # Load with override=False to respect existing environment variables (Docker)
            result = load_dotenv(dotenv_path=env_path, override=False, verbose=False)
            if result:
                logger.info(f"✓ Loaded environment variables from {env_path.resolve()}")
            else:
                logger.warning(f"⚠ Could not parse {env_path.resolve()} - check for syntax errors")
                logger.info("→ Falling back to system environment variables")
        else:
            logger.info(f"→ No .env file found at {env_path.resolve()}, using system environment variables")
            
    except ImportError:
        logger.info("→ python-dotenv not installed, using system environment variables")
    except Exception as e:
        logger.warning(f"⚠ Error loading .env file: {e}")
        logger.info("→ Falling back to system environment variables")


# Load environment variables when this module is imported
load_environment_variables()


class Config:
    """
    Application configuration with validation and defaults.
    """
    
    # API Keys
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    
    # Feature Flags
    USE_LLM: bool = os.getenv("USE_LLM", "false").lower() in ("true", "1", "yes")
    
    # Application Settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    
    @classmethod
    def validate(cls):
        """
        Validate required configuration.
        Call this at startup to ensure all required config is present.
        """
        errors = []
        
        # Only validate GEMINI_API_KEY if LLM is enabled
        if cls.USE_LLM and not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY is required when USE_LLM=true")
        
        if errors:
            error_msg = "Configuration validation failed:\n  - " + "\n  - ".join(errors)
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info("✓ Configuration validated successfully")
        return True
    
    @classmethod
    def log_config(cls):
        """Log current configuration (hiding sensitive values)"""
        logger.info("=== Application Configuration ===")
        logger.info(f"USE_LLM: {cls.USE_LLM}")
        logger.info(f"LOG_LEVEL: {cls.LOG_LEVEL}")
        logger.info(f"GEMINI_API_KEY: {'<set>' if cls.GEMINI_API_KEY else '<not set>'}")
        logger.info("=" * 35)


# Create a singleton instance
config = Config()
