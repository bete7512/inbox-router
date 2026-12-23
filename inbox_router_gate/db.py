"""Database connection."""

import os

import psycopg


def connect() -> psycopg.Connection:
    """Open a connection using DATABASE_URL from the environment."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and load it: "
            "set -a; source .env; set +a"
        )
    return psycopg.connect(url)
