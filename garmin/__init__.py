"""Garmin Connect integration for golf data."""

from .client import GarminGolfClient, AuthenticationError, ConnectionError, GarminApiError
from .parser import GarminGolfParser, ParsedRound, ParsedHole, ParsedShot

__all__ = [
    'GarminGolfClient',
    'GarminGolfParser',
    'ParsedRound',
    'ParsedHole',
    'ParsedShot',
    'AuthenticationError',
    'ConnectionError',
    'GarminApiError',
]
