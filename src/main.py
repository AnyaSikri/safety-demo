"""Main entry point for DSR Template Population System.

This module orchestrates the entire pipeline:
1. Document ingestion (Excel, PDF)
2. Document indexing (embeddings + ChromaDB)
3. Template population (GPT extraction)
4. Report generation
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv
from tqdm import tqdm

from src.ingestion.document_indexer import DocumentIndexer
from src.ingestion.excel_reader import ExcelReader
from src.ingestion.pdf_reader import PDFReader
from src.population.field_populator import FieldPopulator
from src.population.gpt_extractor import GPTExtractor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config() -> Dict[str, any]:
    """Load configuration from config file.

    Returns:
        Configuration dictionary.
    """
    config_path = Path("config/openai_config.json")
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                logger.info("Configuration loaded from config/openai_config.json")
                return config
        except Exception as e:
            logger.warning(f"Error loading config: {str(e)}")
    else:
        logger.info("No config file found, using defaults")

    return {
        "model": "gpt-4-turbo-preview",
        "embedding_model": "text-embedding-3-small",
        "collection_name": "dsr_documents",
        "confidence_threshold": 0.7
    }


def process_source_documents(
    source_dir: Path,
    indexer: DocumentIndexer
) -> int:
    """Process all source documents and index them.

    Args:
        source_dir: Directory containing source documents.
        indexer: DocumentIndexer instance.

    Returns:
        Number of documents processed.
    """
    logger.info(f"Processing documents from: {source_dir}")

    if not source_dir.exists():
        logger.error(f"Source directory does not exist: {source_dir}")
        return 0

    all_chunks = []
    excel_extensions = {'.xlsx', '.xls'}
    pdf_extensions = {'.pdf'}

    # Find all supported files
    excel_files = [
        f for f in source_dir.rglob("*")
        if f.suffix.lower() in excel_extensions
    ]
    pdf_files = [
        f for f in source_dir.rglob("*")
        if f.suffix.lower() in pdf_extensions
    ]

    logger.info(f"Found {len(excel_files)} Excel files and {len(pdf_files)} PDF files")

    # Process Excel files
    for excel_file in tqdm(excel_files, desc="Processing Excel files"):
        try:
            logger.info(f"Processing Excel: {excel_file.name}")
            reader = ExcelReader(str(excel_file))
            chunks = reader.to_text_chunks(chunk_size=5)
            all_chunks.extend(chunks)
            logger.info(f"  Added {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"Error processing {excel_file}: {str(e)}")

    # Process PDF files
    for pdf_file in tqdm(pdf_files, desc="Processing PDF files"):
        try:
            logger.info(f"Processing PDF: {pdf_file.name}")
            reader = PDFReader(str(pdf_file))
            reader.extract_text()
            chunks = reader.to_text_chunks(chunk_size=1000, overlap=200)
            all_chunks.extend(chunks)
            logger.info(f"  Added {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"Error processing {pdf_file}: {str(e)}")

    # Index all chunks
    if all_chunks:
        logger.info(f"Indexing {len(all_chunks)} total chunks")
        indexer.index_documents(all_chunks)
        return len(excel_files) + len(pdf_files)
    else:
        logger.warning("No chunks to index")
        return 0


def load_template_schema(template_path: Path) -> Dict[str, any]:
    """Load DSR template schema.

    Args:
        template_path: Path to template JSON file.

    Returns:
        Template schema dictionary.

    Raises:
        FileNotFoundError: If template file doesn't exist.
        json.JSONDecodeError: If template is invalid JSON.
    """
    if not template_path.exists():
        raise FileNotFoundError(
            f"Template file not found: {template_path}"
        )

    try:
        with open(template_path, 'r') as f:
            schema = json.load(f)
            logger.info(f"Template schema loaded: {template_path}")
            return schema
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing template JSON: {str(e)}")
        raise


def main() -> None:
    """Main execution function."""
    logger.info("="*60)
    logger.info("DSR Template Population System")
    logger.info("="*60)

    # Load environment variables
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY not found in environment. "
            "Please set it in .env file."
        )

    # Load configuration
    config = load_config()

    # Initialize paths
    base_path = Path(__file__).parent.parent
    source_dir = base_path / "data" / "source_documents"
    template_path = base_path / "data" / "templates" / "dsr_template.json"
    output_dir = base_path / "data" / "output"

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize document indexer
    logger.info("Initializing document indexer...")
    indexer = DocumentIndexer(
        openai_api_key=api_key,
        collection_name=config.get("collection_name", "dsr_documents")
    )

    # Check if collection is empty and needs indexing
    collection_info = indexer.get_collection_info()
    if collection_info.get("count", 0) == 0:
        logger.info("Collection is empty, processing source documents...")

        # Process all source documents
        num_processed = process_source_documents(source_dir, indexer)
        logger.info(f"Processed {num_processed} documents")

        if num_processed == 0:
            logger.error("No documents processed. Please add files to data/source_documents/")
            return

        # Check collection info again
        collection_info = indexer.get_collection_info()
        logger.info(f"Indexed documents: {collection_info}")
    else:
        logger.info(
            f"Using existing indexed documents: "
            f"{collection_info.get('count', 0)} chunks"
        )

    # Load template schema
    logger.info("Loading template schema...")
    template_schema = load_template_schema(template_path)

    # Initialize GPT extractor
    logger.info("Initializing GPT extractor...")
    extractor = GPTExtractor(
        openai_api_key=api_key,
        model=config.get("model", "gpt-4-turbo-preview"),
        temperature=0.1
    )

    # Initialize field populator
    logger.info("Initializing field populator...")
    populator = FieldPopulator(
        indexer=indexer,
        extractor=extractor,
        template_schema=template_schema
    )

    # Populate template
    logger.info("Starting template population...")
    populated_template = populator.populate_template(
        confidence_threshold=config.get("confidence_threshold", 0.7)
    )

    # Save populated template (JSON)
    template_output_path = output_dir / "populated_template.json"
    populator.save_populated_template(str(template_output_path))

    # Save populated template (DOCX)
    template_docx_path = output_dir / "populated_template.docx"
    populator.save_populated_template_docx(str(template_docx_path))

    # Generate and save report
    report_output_path = output_dir / "population_report.json"
    populator.generate_report(str(report_output_path))

    logger.info("="*60)
    logger.info("Processing complete!")
    logger.info(f"Outputs saved to: {output_dir}")
    logger.info("="*60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        raise

