
import logging
import logging.config
import sys

from app.core.config import settings


def setup_logging() -> None:
   
    log_level = settings.LOG_LEVEL

    # This dictionary describes how Python logging should work.
    logging_config = {
        "version":1,

        "disable_existing_loggers": False,

        # FORMATTERS: Define how log messages look
        "formatters": {
                        "standard": {
                                     "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s" ,   
                                     "datefmt": "%Y-%m-%d %H:%M:%S",  # Define the timestamp format.
                                     },
                     },

        # HANDLERS: Define where log messages go
        "handlers": {
                        "console": {                 
                                     "class": "logging.StreamHandler", 
                                     "stream": sys.stdout,  
                                     "formatter": "standard",  
                                     "level": log_level,
                                    },
                    },

        # LOGGERS: Define application loggers       
        "loggers": {
                     "app": {
                             "handlers": ["console"],  
                             "level": log_level,    
                             "propagate": False,    
                            },
                    },
 
        # ROOT LOGGER: Default logging configuration
        "root": {
           
                 "handlers": ["console"],   # Use the same console handler.
                 "level": "WARNING",  # Only show WARNING and higher by default.
                },
    }

    # Apply the entire configuration to Python logging.
    logging.config.dictConfig(logging_config)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
