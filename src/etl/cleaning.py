"""Data cleaning primitives for the Olist CSV files.

The raw CSV files are read-only. All transformations happen on in-memory
DataFrames and produce a cleaning report for every dataset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class CleaningReport:
    """Statistics collected while cleaning one dataset."""

    dataset: str
    rows_in: int = 0
    rows_out: int = 0
    invalid_rows_dropped: int = 0
    duplicates_removed: int = 0
    dates_parsed: list[str] = field(default_factory=list)
    numerics_coerced: list[str] = field(default_factory=list)

    @property
    def missing_rows(self) -> int:
        """Rows removed because of missing required values."""
        return max(self.rows_in - self.rows_out - self.duplicates_removed - self.invalid_rows_dropped, 0)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-ready representation."""
        return {
            "dataset": self.dataset,
            "rows_in": self.rows_in,
            "rows_out": self.rows_out,
            "missing_rows_dropped": self.missing_rows,
            "invalid_rows_dropped": self.invalid_rows_dropped,
            "duplicates_removed": self.duplicates_removed,
            "dates_parsed": self.dates_parsed,
            "numerics_coerced": self.numerics_coerced,
        }


def _prepare_strings(frame: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace and convert empty strings to missing values."""
    result = frame.copy()
    for column in result.select_dtypes(include=["object", "string"]).columns:
        result[column] = result[column].astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return result


def clean_dataframe(
    frame: pd.DataFrame,
    *,
    dataset: str,
    required_columns: Iterable[str],
    key_columns: Iterable[str] | None = None,
    date_columns: Iterable[str] = (),
    numeric_columns: Iterable[str] = (),
) -> tuple[pd.DataFrame, CleaningReport]:
    """Apply generic cleaning: trim, parse dates/numbers, drop invalid rows.

    Args:
        frame: Raw DataFrame loaded from a CSV file.
        dataset: Logical dataset name used in the report.
        required_columns: Rows with a missing value in one of these columns are dropped.
        key_columns: Columns used to remove exact duplicate records.
        date_columns: Columns converted with ``pd.to_datetime``.
        numeric_columns: Columns converted with ``pd.to_numeric``.

    Raises:
        ValueError: If an expected column is absent from the CSV.
    """
    required = list(required_columns)
    absent = [column for column in required if column not in frame.columns]
    if absent:
        raise ValueError(f"{dataset}: colonnes attendues absentes {absent}")

    report = CleaningReport(dataset=dataset, rows_in=len(frame))
    result = _prepare_strings(frame)

    for column in date_columns:
        if column in result.columns:
            result[column] = pd.to_datetime(result[column], errors="coerce")
            report.dates_parsed.append(column)

    for column in numeric_columns:
        if column in result.columns:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            report.numerics_coerced.append(column)

    result = result.dropna(subset=required)
    report.invalid_rows_dropped += report.rows_in - len(result)

    keys = list(key_columns) if key_columns else []
    if keys:
        before = len(result)
        result = result.drop_duplicates(subset=keys, keep="first")
        report.duplicates_removed += before - len(result)

    result = result.reset_index(drop=True)
    report.rows_out = len(result)
    logger.info(
        "Nettoyage %-12s : %6d -> %6d lignes (invalides=%d, doublons=%d)",
        dataset,
        report.rows_in,
        report.rows_out,
        report.invalid_rows_dropped,
        report.duplicates_removed,
    )
    return result, report


def clean_orders(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean orders and require a valid purchase timestamp."""
    return clean_dataframe(
        frame,
        dataset="orders",
        required_columns=("order_id", "customer_id", "order_purchase_timestamp"),
        key_columns=("order_id",),
        date_columns=(
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ),
    )


def clean_customers(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean customers and keep one document per customer_id."""
    return clean_dataframe(
        frame,
        dataset="customers",
        required_columns=("customer_id", "customer_unique_id", "customer_state"),
        key_columns=("customer_id",),
    )


def clean_items(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean order items, rejecting negative prices or freight values."""
    cleaned, report = clean_dataframe(
        frame,
        dataset="order_items",
        required_columns=("order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"),
        key_columns=("order_id", "order_item_id"),
        date_columns=("shipping_limit_date",),
        numeric_columns=("order_item_id", "price", "freight_value"),
    )
    valid = (cleaned["price"] >= 0) & (cleaned["freight_value"] >= 0) & (cleaned["order_item_id"] > 0)
    report.invalid_rows_dropped += int((~valid).sum())
    cleaned = cleaned.loc[valid].reset_index(drop=True)
    report.rows_out = len(cleaned)
    return cleaned, report


def clean_products(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean products; category name is optional (some Olist rows have none)."""
    return clean_dataframe(
        frame,
        dataset="products",
        required_columns=("product_id",),
        key_columns=("product_id",),
        numeric_columns=(
            "product_name_lenght",
            "product_description_lenght",
            "product_photos_qty",
            "product_weight_g",
            "product_length_cm",
            "product_height_cm",
            "product_width_cm",
        ),
    )


def clean_sellers(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean sellers and keep one document per seller_id."""
    return clean_dataframe(
        frame,
        dataset="sellers",
        required_columns=("seller_id", "seller_state"),
        key_columns=("seller_id",),
    )


def clean_payments(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean payments, rejecting non-positive payment values."""
    cleaned, report = clean_dataframe(
        frame,
        dataset="payments",
        required_columns=("order_id", "payment_sequential", "payment_type", "payment_value"),
        key_columns=("order_id", "payment_sequential"),
        numeric_columns=("payment_sequential", "payment_installments", "payment_value"),
    )
    valid = (cleaned["payment_value"] >= 0) & (cleaned["payment_sequential"] > 0)
    report.invalid_rows_dropped += int((~valid).sum())
    cleaned = cleaned.loc[valid].reset_index(drop=True)
    report.rows_out = len(cleaned)
    return cleaned, report


def clean_reviews(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean reviews and keep one document per review_id."""
    cleaned, report = clean_dataframe(
        frame,
        dataset="reviews",
        required_columns=("review_id", "order_id", "review_score"),
        key_columns=("review_id",),
        date_columns=("review_creation_date", "review_answer_timestamp"),
        numeric_columns=("review_score",),
    )
    valid = cleaned["review_score"].between(1, 5)
    report.invalid_rows_dropped += int((~valid).sum())
    cleaned = cleaned.loc[valid].reset_index(drop=True)
    if "review_score" in cleaned.columns:
        cleaned["review_score"] = cleaned["review_score"].astype(int)
    report.rows_out = len(cleaned)
    return cleaned, report


def clean_translation(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean the optional category translation table."""
    return clean_dataframe(
        frame,
        dataset="translation",
        required_columns=("product_category_name", "product_category_name_english"),
        key_columns=("product_category_name",),
    )


def clean_geolocation(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean geolocation points and keep only coordinates inside Brazil's range."""
    cleaned, report = clean_dataframe(
        frame,
        dataset="geolocation",
        required_columns=("geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"),
        numeric_columns=("geolocation_lat", "geolocation_lng"),
    )
    valid = (
        cleaned["geolocation_lat"].between(-35, 5)
        & cleaned["geolocation_lng"].between(-75, -34)
    )
    report.invalid_rows_dropped += int((~valid).sum())
    cleaned = cleaned.loc[valid].reset_index(drop=True)
    report.rows_out = len(cleaned)
    return cleaned, report


CLEANERS = {
    "orders": clean_orders,
    "customers": clean_customers,
    "order_items": clean_items,
    "products": clean_products,
    "sellers": clean_sellers,
    "payments": clean_payments,
    "reviews": clean_reviews,
    "translation": clean_translation,
    "geolocation": clean_geolocation,
}


def clean_all(frames: dict) -> tuple[dict, dict[str, CleaningReport]]:
    """Clean every loaded DataFrame and return frames plus reports."""
    cleaned: dict = {}
    reports: dict[str, CleaningReport] = {}
    for name, frame in frames.items():
        cleaner = CLEANERS.get(name)
        if cleaner is None:
            continue
        cleaned[name], reports[name] = cleaner(frame)
    return cleaned, reports
