
from pathlib import Path

import pandas as pd

from backend.schemas.documents import DocumentType, SourceMetadata


SUPPORTED_STRUCTURED_TYPES = {
    ".csv": DocumentType.CSV,
    ".xlsx": DocumentType.XLSX,
}


def load_csv(file_path: Path) -> dict[str, pd.DataFrame]:
    """Load a CSV file into a DataFrame."""

    dataframe = pd.read_csv(file_path)

    if dataframe.empty:
        raise ValueError(f"CSV file contains no data: {file_path.name}")

    return {"Sheet1": dataframe}


def load_excel(file_path: Path) -> dict[str, pd.DataFrame]:
    """Load every worksheet from an Excel file."""

    sheets = pd.read_excel(
        file_path,
        sheet_name=None,
        engine="openpyxl",
    )

    if not sheets:
        raise ValueError(f"Excel file contains no worksheets: {file_path.name}")

    non_empty_sheets = {
        sheet_name: dataframe
        for sheet_name, dataframe in sheets.items()
        if not dataframe.empty
    }

    if not non_empty_sheets:
        raise ValueError(f"Excel file contains no data: {file_path.name}")

    return non_empty_sheets


def load_structured_document(
    file_path: str | Path,
) -> dict[str, pd.DataFrame]:
    """Load a CSV or Excel document, preserving its worksheet structure."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Expected a file, received: {file_path}")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_STRUCTURED_TYPES:
        raise ValueError(
            f"Unsupported structured file type: {extension}. "
            f"Supported types: {', '.join(SUPPORTED_STRUCTURED_TYPES)}"
        )

    if extension == ".csv":
        return load_csv(file_path)

    return load_excel(file_path)
