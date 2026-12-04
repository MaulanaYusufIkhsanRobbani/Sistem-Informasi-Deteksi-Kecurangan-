#!/usr/bin/env python3
"""Run the FastAPI application"""
import os
import sys
import logging
import uvicorn
from app.config import settings

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    try:
        # Cloud Run provides PORT environment variable
        port = int(os.getenv("PORT", settings.port))
        logger.info(f"Starting application on port {port}")
        logger.info(f"Host: {settings.host}")
        logger.info(f"Debug mode: {settings.debug}")
        # logger.info(f"Environment variables: {dict(os.environ)}")

        uvicorn.run(
            "app.main:app",
            host=settings.host,
            port=port,
            reload=settings.debug,  # Only reload in development
            log_level="info",
            access_log=True,
            workers=1,  # Single worker for Cloud Run
            server_header=False
        )
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        logger.error(f"Exception type: {type(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        sys.exit(1)

if __name__ == "__main__":
    main()
