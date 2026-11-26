"""Centralized configuration for the NoSQL E-Commerce Analytics Platform."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _env_int(name: str, default: int) -> int:
    """Read an integer environment variable with a safe fallback."""
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded from environment variables."""

    project_root: Path
    mongo_host: str
    mongo_port: int
    mongo_database: str
    mongo_username: str
    mongo_password: str
    elasticsearch_host: str
    elasticsearch_port: int
    elasticsearch_scheme: str
    elasticsearch_index: str
    kibana_port: int
    dataset_path: Path
    log_level: str
    bulk_batch_size: int

    @property
    def mongo_uri(self) -> str:
        """Build the MongoDB URI from credentials when they are provided."""
        if self.mongo_username and self.mongo_password:
            return (
                f"mongodb://{self.mongo_username}:{self.mongo_password}"
                f"@{self.mongo_host}:{self.mongo_port}/?authSource=admin"
            )
        return f"mongodb://{self.mongo_host}:{self.mongo_port}/"

    @property
    def elasticsearch_url(self) -> str:
        """Return the Elasticsearch base URL."""
        return f"{self.elasticsearch_scheme}://{self.elasticsearch_host}:{self.elasticsearch_port}"

    @property
    def kibana_url(self) -> str:
        """Return the Kibana base URL."""
        return f"http://localhost:{self.kibana_port}"

    @property
    def raw_dataset(self) -> Path:
        """Absolute path to the raw CSV directory."""
        path = Path(self.dataset_path)
        return path if path.is_absolute() else self.project_root / path

    @property
    def processed_dataset(self) -> Path:
        """Absolute path to the processed data directory."""
        return self.project_root / "dataset" / "processed"


def load_settings() -> Settings:
    """Load all settings from the environment (and the optional .env file)."""
    return Settings(
        project_root=PROJECT_ROOT,
        mongo_host=os.getenv("MONGO_HOST", "localhost"),
        mongo_port=_env_int("MONGO_PORT", 27017),
        mongo_database=os.getenv("MONGO_DATABASE", "ecommerce_analytics"),
        mongo_username=os.getenv("MONGO_USERNAME", "admin"),
        mongo_password=os.getenv("MONGO_PASSWORD", "admin"),
        elasticsearch_host=os.getenv("ELASTICSEARCH_HOST", "localhost"),
        elasticsearch_port=_env_int("ELASTICSEARCH_PORT", 9200),
        elasticsearch_scheme=os.getenv("ELASTICSEARCH_SCHEME", "http"),
        elasticsearch_index=os.getenv("ELASTICSEARCH_INDEX", "ecommerce_orders"),
        kibana_port=_env_int("KIBANA_PORT", 5601),
        dataset_path=Path(os.getenv("DATASET_PATH", "dataset/raw")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        bulk_batch_size=_env_int("BULK_BATCH_SIZE", 500),
    )


settings = load_settings()
