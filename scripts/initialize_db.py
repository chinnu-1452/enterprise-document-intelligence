import sys
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.app.config import settings
from backend.app.database import init_db
from backend.app.utils.logging import logger

if __name__ == "__main__":
    logger.info(f"Running database initialization for environment: {settings.ENVIRONMENT}")
    settings.ensure_directories()
    init_db()
    logger.info("Database initialization completed successfully.")
