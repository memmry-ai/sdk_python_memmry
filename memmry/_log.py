"""Structured logging under the 'memmry' namespace."""

import logging


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"memmry.{name}")
