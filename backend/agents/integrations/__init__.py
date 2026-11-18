"""Clients for outside services (no AI code here). Import: `from agents.integrations import fetch_weather`."""

from .open_meteo import fetch_weather

__all__ = ["fetch_weather"]
