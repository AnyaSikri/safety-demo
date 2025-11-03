"""PDF document reader for DSR documents.

This module handles reading PDF files (study reports, protocols, etc.)
with fallback mechanisms for corrupted files and table extraction.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import pdfplumber
import pypdf
from tqdm import tqdm

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFReader:
    """Reads PDF files and converts them to text chunks for processing."""

    def __init__(self, file_path: str):
        """Initialize PDF reader.

        Args:
            file_path: Path to the PDF file to read.
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        self.text_content: Optional[str] = None
        self.tables: List[Dict] = []

    def extract_text(self) -> str:
        """Extract all text from PDF with fallback mechanism.

        Tries pdfplumber first (better text extraction), then falls back to pypdf.

        Returns:
            Extracted text content.

        Raises:
            Exception: If both extraction methods fail.
        """
        try:
            # Try pdfplumber first (better quality)
            logger.info(f"Extracting text from PDF using pdfplumber: {self.file_path}")
            with pdfplumber.open(self.file_path) as pdf:
                text_parts = []
                for page in tqdm(pdf.pages, desc="Extracting text"):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

                self.text_content = "\n\n".join(text_parts)
                logger.info(f"Successfully extracted {len(self.text_content)} characters")
                return self.text_content

        except Exception as e1:
            logger.warning(
                f"pdfplumber failed for {self.file_path}: {str(e1)}. "
                "Trying fallback with pypdf..."
            )
            try:
                # Fallback to pypdf
                with open(self.file_path, 'rb') as file:
                    pdf_reader = pypdf.PdfReader(file)
                    text_parts = []
                    for page in tqdm(pdf_reader.pages, desc="Extracting text (pypdf)"):
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)

                    self.text_content = "\n\n".join(text_parts)
                    logger.info(
                        f"Successfully extracted {len(self.text_content)} characters (pypdf)"
                    )
                    return self.text_content

            except Exception as e2:
                logger.error(f"Both extraction methods failed for {self.file_path}")
                raise Exception(
                    f"PDF extraction failed. pdfplumber error: {str(e1)}. "
                    f"pypdf error: {str(e2)}"
                )

    def extract_tables(self) -> List[Dict]:
        """Extract tables from PDF using pdfplumber.

        Returns:
            List of tables with metadata:
            {
                "table": List[List[str]],
                "page_number": int,
                "bbox": (x0, top, x1, bottom)
            }
        """
        try:
            logger.info(f"Extracting tables from PDF: {self.file_path}")
            with pdfplumber.open(self.file_path) as pdf:
                for page_num, page in enumerate(tqdm(pdf.pages, desc="Extracting tables")):
                    page_tables = page.extract_tables()
                    found_tables = page.find_tables()
                    
                    for idx, table in enumerate(page_tables):
                        if table and len(table) > 0:
                            table_data = {
                                "table": table,
                                "page_number": page_num + 1
                            }
                            
                            # Get bbox if available
                            if found_tables and idx < len(found_tables):
                                table_data["bbox"] = found_tables[idx].bbox
                            
                            self.tables.append(table_data)

            logger.info(f"Successfully extracted {len(self.tables)} tables")
            return self.tables

        except Exception as e:
            logger.warning(f"Error extracting tables from {self.file_path}: {str(e)}")
            return []

    def to_text_chunks(
        self,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[Dict[str, any]]:
        """Split text into chunks with overlap.

        Args:
            chunk_size: Target size for each chunk in characters.
            overlap: Number of characters to overlap between chunks.

        Returns:
            List of chunks with metadata:
            {
                "text": "...",
                "metadata": {
                    "source_file": "...",
                    "chunk_index": int,
                    "char_start": int,
                    "char_end": int
                }
            }
        """
        if not self.text_content:
            logger.warning("No text loaded. Calling extract_text() first.")
            self.extract_text()

        chunks = []
        source_filename = self.file_path.name

        logger.info("Converting PDF to text chunks...")

        # Add table content to text if available
        full_text = self.text_content
        if self.tables:
            table_text = "\n\n--- TABLES ---\n\n"
            for idx, table_data in enumerate(self.tables):
                table = table_data["table"]
                table_text += f"Table {idx + 1} (Page {table_data['page_number']}):\n"
                for row in table:
                    table_text += " | ".join(str(cell) if cell else "" for cell in row) + "\n"
                table_text += "\n"
            full_text = self.text_content + "\n\n" + table_text

        # Split into chunks with overlap
        char_idx = 0
        chunk_idx = 0
        while char_idx < len(full_text):
            chunk_end = min(char_idx + chunk_size, len(full_text))
            chunk_text = full_text[char_idx:chunk_end]

            chunk = {
                "text": chunk_text,
                "metadata": {
                    "source_file": source_filename,
                    "chunk_index": chunk_idx,
                    "char_start": char_idx,
                    "char_end": chunk_end - 1,
                }
            }
            chunks.append(chunk)

            # Move to next chunk with overlap
            char_idx = chunk_end - overlap
            chunk_idx += 1

            # Avoid infinite loop
            if overlap >= chunk_size:
                logger.warning("Overlap >= chunk_size, setting overlap to 0")
                char_idx = chunk_end
                overlap = 0

        logger.info(f"Generated {len(chunks)} text chunks from PDF")
        return chunks

    def get_page_count(self) -> int:
        """Get the number of pages in the PDF.

        Returns:
            Number of pages.
        """
        try:
            with pdfplumber.open(self.file_path) as pdf:
                return len(pdf.pages)
        except Exception:
            try:
                with open(self.file_path, 'rb') as file:
                    pdf_reader = pypdf.PdfReader(file)
                    return len(pdf_reader.pages)
            except Exception as e:
                logger.error(f"Error getting page count: {str(e)}")
                return 0


if __name__ == "__main__":
    # Example usage
    reader = PDFReader("example.pdf")
    text = reader.extract_text()
    print(f"Extracted {len(text)} characters")
    chunks = reader.to_text_chunks(chunk_size=1000)
    print(f"Generated {len(chunks)} chunks")
    if chunks:
        print("\nFirst chunk:")
        print(chunks[0])

