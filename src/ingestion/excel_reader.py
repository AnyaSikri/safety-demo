"""Excel document reader for DSR documents.

This module handles reading Excel files (ADAE, protocol deviations, etc.)
and converting them to text chunks suitable for embedding and LLM processing.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from openpyxl import load_workbook
from tqdm import tqdm

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExcelReader:
    """Reads Excel files and converts them to text chunks for processing."""

    def __init__(self, file_path: str):
        """Initialize Excel reader.

        Args:
            file_path: Path to the Excel file to read.
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        self.workbook = None
        self.dataframes: Dict[str, pd.DataFrame] = {}

    def read_all_sheets(self) -> Dict[str, pd.DataFrame]:
        """Read all sheets from the Excel file.

        Returns:
            Dictionary mapping sheet names to DataFrames.

        Raises:
            Exception: If file cannot be read.
        """
        try:
            logger.info(f"Reading Excel file: {self.file_path}")
            # Read all sheets into a dictionary of DataFrames
            self.dataframes = pd.read_excel(
                self.file_path,
                sheet_name=None,
                engine="openpyxl"
            )
            logger.info(f"Successfully read {len(self.dataframes)} sheets")
            return self.dataframes
        except Exception as e:
            logger.error(f"Error reading Excel file {self.file_path}: {str(e)}")
            raise

    def to_text_chunks(
        self,
        chunk_size: int = 5,
        max_chunks_per_sheet: Optional[int] = None
    ) -> List[Dict[str, any]]:
        """Convert DataFrame rows to text chunks for embedding.

        Each chunk contains several rows formatted as:
        "Data from [sheet_name]: Column1: value1, Column2: value2..."

        Args:
            chunk_size: Number of rows to include per chunk.
            max_chunks_per_sheet: Maximum chunks to generate per sheet (None = unlimited).

        Returns:
            List of chunks with metadata:
            {
                "text": "...",
                "metadata": {
                    "source_file": "...",
                    "sheet_name": "...",
                    "row_start": int,
                    "row_end": int
                }
            }
        """
        if not self.dataframes:
            logger.warning("No data loaded. Calling read_all_sheets() first.")
            self.read_all_sheets()

        chunks = []
        source_filename = self.file_path.name

        logger.info("Converting Excel data to text chunks...")

        for sheet_name, df in tqdm(self.dataframes.items(), desc="Processing sheets"):
            if df.empty:
                logger.warning(f"Sheet '{sheet_name}' is empty, skipping")
                continue

            # Reset index to get actual row numbers
            df = df.reset_index(drop=True)

            # Process rows in chunks
            num_chunks = 0
            for start_idx in range(0, len(df), chunk_size):
                # Limit chunks per sheet if specified
                if max_chunks_per_sheet and num_chunks >= max_chunks_per_sheet:
                    break

                end_idx = min(start_idx + chunk_size, len(df))
                chunk_rows = df.iloc[start_idx:end_idx]

                # Format chunk text
                chunk_text = f"Data from {sheet_name}:"
                for _, row in chunk_rows.iterrows():
                    row_strs = []
                    for col, val in row.items():
                        # Skip NaN values
                        if pd.notna(val):
                            row_strs.append(f"{col}: {val}")
                    if row_strs:
                        chunk_text += "\n" + ", ".join(row_strs)

                chunk = {
                    "text": chunk_text,
                    "metadata": {
                        "source_file": source_filename,
                        "sheet_name": sheet_name,
                        "row_start": int(start_idx),
                        "row_end": int(end_idx - 1),
                    }
                }
                chunks.append(chunk)
                num_chunks += 1

        logger.info(f"Generated {len(chunks)} text chunks from Excel file")
        return chunks

    def get_sheet_names(self) -> List[str]:
        """Get list of all sheet names in the workbook.

        Returns:
            List of sheet names.
        """
        if not self.workbook:
            try:
                self.workbook = load_workbook(self.file_path, read_only=True)
            except Exception as e:
                logger.error(f"Error loading workbook: {str(e)}")
                return []

        return self.workbook.sheetnames


if __name__ == "__main__":
    # Example usage
    reader = ExcelReader("example.xlsx")
    chunks = reader.to_text_chunks(chunk_size=5)
    print(f"Generated {len(chunks)} chunks")
    if chunks:
        print("\nFirst chunk:")
        print(chunks[0])

