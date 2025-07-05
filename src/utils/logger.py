# src/utils/logger.py

import logging
import os

_loggers = {}  # Optional: avoids redundant recreation

def setup_logger(name, log_file, level=logging.INFO):
    if name in _loggers:
        return _loggers[name]

    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    logger = logging.getLogger(name)

    if not logger.handlers:  # ✅ Prevents multiple handlers from being added
        logger.setLevel(level)
        formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(name)s | %(message)s')
        handler = logging.FileHandler(log_file)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False

    _loggers[name] = logger
    return logger