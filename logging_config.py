import logging
import os

def setup_logging():
    """Configures the central logger for the project."""
    
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, "project.log")

    # This is the format of our truth: Time, Level, Message
    log_format = logging.Formatter(
        "%(asctime)s - [%(levelname)-8s] - %(name)s - %(message)s"
    )

    # File handler: writes to project.log
    file_handler = logging.FileHandler(log_file, mode='w')
    file_handler.setFormatter(log_format)
    file_handler.setLevel(logging.INFO)

    # Console handler: writes to the terminal
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    console_handler.setLevel(logging.INFO)

    # Get the root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Add handlers (only if they haven't been added)
    if not logger.hasHandlers():
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger

# Create the logger instance
log = setup_logging()