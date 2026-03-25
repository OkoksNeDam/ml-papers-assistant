import logging
import os

from src.config.config_schema import config


def setup_logging(name):
    """Настройка логирования"""
    log_dir = config.log_dir
    os.makedirs(log_dir, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, 'bot.log'), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(name)

    return logger
