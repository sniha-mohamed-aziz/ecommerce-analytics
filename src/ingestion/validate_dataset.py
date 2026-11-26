"""Validate the presence, headers and basic content of the Olist CSV files."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import pandas as pd

from src.config.settings import settings
from src.ingestion.load_dataset import DATASET_SPECS, download_instructions, missing_files
from src.utils.helpers import ensure_parent_dir
from src.utils.logger import get_logger
from src.utils.helpers import print_table

logger = get_logger(__name__)


@dataclass
class ValidationResult:
    """Result of a dataset validation run."""

    dataset_dir: Path
    present: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)
    optional_missing: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    row_counts: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True when all mandatory files exist with valid headers."""
        return not self.missing and not self.errors

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable representation."""
        return {
            "dataset_dir": str(self.dataset_dir),
            "ok": self.ok,
            "present": self.present,
            "missing_required": self.missing,
            "missing_optional": self.optional_missing,
            "errors": self.errors,
            "row_counts": self.row_counts,
        }


def validate_dataset(dataset_dir: Path | None = None, sample_rows: int = 5) -> ValidationResult:
    """Check required files, expected columns and non-empty samples.

    Args:
        dataset_dir: Directory containing the raw CSV files.
        sample_rows: Number of rows used for a quick readability check.
    """
    root = Path(dataset_dir) if dataset_dir else settings.raw_dataset
    result = ValidationResult(dataset_dir=root)
    absent = missing_files(root)

    for name, spec in DATASET_SPECS.items():
        filename = spec.filename
        path = root / filename
        if name in absent:
            if spec.optional:
                result.optional_missing.append(filename)
                logger.warning("Fichier optionnel manquant : %s", filename)
            else:
                result.missing.append(filename)
                logger.error("Fichier requis manquant : %s", filename)
            continue

        result.present.append(filename)
        try:
            frame = pd.read_csv(path, nrows=sample_rows, low_memory=False)
            frame.columns = [str(column).strip() for column in frame.columns]
        except Exception as exc:  # pragma: no cover - depends on user-provided files
            result.errors.append(f"{filename} : lecture impossible ({exc})")
            continue

        absent_columns = [column for column in spec.required_columns if column not in frame.columns]
        if absent_columns:
            result.errors.append(f"{filename} : colonnes manquantes {absent_columns}")
            continue

        try:
            result.row_counts[filename] = sum(1 for _ in pd.read_csv(path, usecols=[spec.required_columns[0]], low_memory=False)[spec.required_columns[0]])
        except Exception as exc:  # pragma: no cover - depends on user-provided files
            result.errors.append(f"{filename} : comptage impossible ({exc})")

    return result


def write_validation_report(result: ValidationResult) -> Path:
    """Persist a validation report in dataset/processed/ (never in raw/)."""
    output = ensure_parent_dir(settings.processed_dataset / "validation_report.json")
    output.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Rapport de validation écrit : %s", output)
    return output


def main() -> None:
    """CLI entry point: python -m src.ingestion.validate_dataset."""
    result = validate_dataset()
    if result.present:
        print_table(
            [{"fichier": name, "lignes": count} for name, count in result.row_counts.items()],
            "Fichiers Olist détectés",
        )
    if result.missing:
        print("\nFICHIERS REQUIS MANQUANTS :")
        for filename in result.missing:
            print(f"  - {filename}")
        print("\n" + download_instructions())
    if result.optional_missing:
        print("\nFichiers optionnels manquants (geo/catégories) : " + ", ".join(result.optional_missing))
    for error in result.errors:
        print(f"ERREUR : {error}")
    report = write_validation_report(result)
    print(f"\nValidation : {'OK' if result.ok else 'ÉCHEC'} | rapport : {report}")
    raise SystemExit(0 if result.ok else 1)


if __name__ == "__main__":
    main()
