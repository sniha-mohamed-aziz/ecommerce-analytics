"""Definition and loading of the Olist CSV files.

The original CSV files are never modified: they are read as strings so that
identifiers such as ZIP prefixes keep their leading zero. Type conversion is
handled later by the cleaning layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import pandas as pd

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class DatasetSpec:
    """Description of one expected Olist CSV file."""

    filename: str
    required_columns: tuple[str, ...]
    optional: bool = False


DATASET_SPECS: Dict[str, DatasetSpec] = {
    "orders": DatasetSpec(
        "olist_orders_dataset.csv",
        (
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ),
    ),
    "customers": DatasetSpec(
        "olist_customers_dataset.csv",
        ("customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"),
    ),
    "order_items": DatasetSpec(
        "olist_order_items_dataset.csv",
        ("order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"),
    ),
    "products": DatasetSpec(
        "olist_products_dataset.csv",
        ("product_id", "product_category_name", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"),
    ),
    "sellers": DatasetSpec(
        "olist_sellers_dataset.csv",
        ("seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"),
    ),
    "payments": DatasetSpec(
        "olist_order_payments_dataset.csv",
        ("order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"),
    ),
    "reviews": DatasetSpec(
        "olist_order_reviews_dataset.csv",
        ("review_id", "order_id", "review_score", "review_creation_date", "review_answer_timestamp"),
    ),
    "translation": DatasetSpec(
        "product_category_name_translation.csv",
        ("product_category_name", "product_category_name_english"),
        optional=True,
    ),
    "geolocation": DatasetSpec(
        "olist_geolocation_dataset.csv",
        ("geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng", "geolocation_state"),
        optional=True,
    ),
}


def missing_files(dataset_dir: Path | None = None) -> Dict[str, str]:
    """Return a mapping of logical names to missing filenames."""
    root = Path(dataset_dir) if dataset_dir else settings.raw_dataset
    return {name: spec.filename for name, spec in DATASET_SPECS.items() if not (root / spec.filename).is_file()}


def download_instructions() -> str:
    """Explain how to obtain the public dataset."""
    return (
        "Téléchargez le dataset officiel 'Brazilian E-Commerce Public Dataset by Olist' :\n"
        "  1. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce\n"
        "  2. Acceptez les règles Kaggle (compte gratuit requis).\n"
        "  3. Téléchargez et décompressez l'archive ZIP.\n"
        "  4. Copiez tous les fichiers CSV dans dataset/raw/.\n"
        "Aucune donnée fictive n'est générée par ce projet."
    )


def load_raw_dataset(dataset_dir: Path | None = None) -> Dict[str, pd.DataFrame]:
    """Read all available CSV files into DataFrames without altering the sources."""
    root = Path(dataset_dir) if dataset_dir else settings.raw_dataset
    missing_required = {
        name: filename
        for name, filename in missing_files(root).items()
        if not DATASET_SPECS[name].optional
    }
    if missing_required:
        raise FileNotFoundError(
            "Fichiers CSV requis manquants : " + ", ".join(missing_required.values()) + "\n" + download_instructions()
        )

    frames: Dict[str, pd.DataFrame] = {}
    for name, spec in DATASET_SPECS.items():
        path = root / spec.filename
        if not path.is_file():
            logger.warning("Fichier optionnel absent, champ correspondant ignoré : %s", spec.filename)
            continue
        frame = pd.read_csv(path, dtype=str, keep_default_na=True, low_memory=False)
        frame.columns = [str(column).strip() for column in frame.columns]
        frames[name] = frame
        logger.info("CSV lu : %-42s %6d lignes", spec.filename, len(frame))
    return frames


def dataset_summary(frames: Dict[str, pd.DataFrame]) -> List[dict[str, object]]:
    """Return a compact summary of loaded DataFrames."""
    return [
        {"dataset": name, "rows": len(frame), "columns": len(frame.columns)}
        for name, frame in frames.items()
    ]
