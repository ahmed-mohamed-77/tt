import logging
import os
import sys
from datetime import datetime

def create_logger(name: str, log_dir: str = "logs", level=logging.INFO) -> logging.Logger:
    """
    Creates and returns a configured logger.

    Args:
        name (str): Name of the logger.
        log_dir (str): Directory to save log files. Defaults to 'logs'.
        level: Logging level. Defaults to logging.INFO.

    Returns:
        logging.Logger: Configured logger instance.
    """

    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"{name}_{datetime.now().strftime('%Y-%m-%d')}.log")

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        # File handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)

        # Console handler with UTF-8 encoding
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Reconfigure the stream to use UTF-8 (for emojis and special characters)
        try:
            console_handler.stream.reconfigure(encoding='utf-8')
        except AttributeError:
            pass  # For older Python versions that don't support reconfigure()

        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger