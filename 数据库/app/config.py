from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class AppConfig:
    host: str = os.getenv("MOVIE_DB_HOST", "127.0.0.1")
    port: int = int(os.getenv("MOVIE_DB_PORT", "3306"))
    user: str = os.getenv("MOVIE_DB_USER", "root")
    password: str = os.getenv("MOVIE_DB_PASSWORD", "violetG3")
    database: str = os.getenv("MOVIE_DB_NAME", "movie_industry_db")


def load_config() -> AppConfig:
    return AppConfig()
