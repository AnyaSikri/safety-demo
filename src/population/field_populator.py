"""Field populator for DSR templates.

This module orchestrates the template population process by coordinating
document search and field extraction.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from tqdm import tqdm

from src.ingestion.document_indexer import DocumentIndexer
from src.population.gpt_extractor import GPTExtractor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FieldPopulator:
    """Populates DSR templates by extracting fields from indexed documents."""

    def __init__(
        self,
        indexer: DocumentIndexer,
        extractor: GPTExtractor,
        template_schema: Dict[str, Any]
    ):
        """Initialize field populator.

        Args:
            indexer: DocumentIndexer instance for semantic search.
            extractor: GPTExtractor instance for field extraction.
            template_schema: Template schema dictionary.
        """
        self.indexer = indexer
        self.extractor = extractor
        self.template_schema = template_schema
        self.populated_template = {}
        self.extraction_results = {}

    def populate_template(self, confidence_threshold: float = 0.7) -> Dict[str, Any]:
        """Populate the template with extracted field values.

        Args:
            confidence_threshold: Minimum confidence to accept a field value.

        Returns:
            Populated template dictionary.
        """
        logger.info("Starting template population...")

        self.populated_template = {}
        self.extraction_results = {}

        # Process each section in the template
        for section_name, section_data in tqdm(
            self.template_schema.items(),
            desc="Processing sections"
        ):
            logger.info(f"Processing section: {section_name}")
            fields = section_data.get("fields", {})

            section_results = {}

            # Process each field in the section
            for field_name, field_config in fields.items():
                logger.info(f"  Extracting field: {field_name}")

                # Create search query
                query = self._create_search_query(field_name, field_config)

                # Search for relevant context
                context_chunks = self.indexer.search(
                    query=query,
                    n_results=5
                )

                if not context_chunks:
                    logger.warning(f"  No context found for {field_name}")
                    section_results[field_name] = {
                        "value": None,
                        "confidence": 0.0,
                        "sources": [],
                        "reasoning": "No relevant context found",
                        "needs_review": True
                    }
                    continue

                # Extract field value
                extraction_result = self.extractor.extract_field(
                    field_name=field_name,
                    field_description=field_config.get("description", ""),
                    context_chunks=context_chunks,
                    field_type=field_config.get("type", "text"),
                    extraction_hints=field_config.get("extraction_hints", [])
                )

                # Check confidence threshold
                extraction_result["needs_review"] = (
                    extraction_result["confidence"] < confidence_threshold
                )

                section_results[field_name] = extraction_result

                logger.info(
                    f"  {field_name}: "
                    f"confidence={extraction_result['confidence']:.2f}, "
                    f"needs_review={extraction_result['needs_review']}"
                )

            # Store results
            self.extraction_results[section_name] = section_results

            # Build populated template (only high-confidence fields)
            self.populated_template[section_name] = {
                "title": section_data.get("title", ""),
                "fields": {
                    field_name: field_data["value"]
                    for field_name, field_data in section_results.items()
                    if not field_data["needs_review"]
                }
            }

        logger.info("Template population complete")
        return self.populated_template

    def get_fields_for_review(self) -> List[Dict[str, Any]]:
        """Get list of fields that need manual review.

        Returns:
            List of fields with low confidence scores.
        """
        review_fields = []

        for section_name, section_results in self.extraction_results.items():
            for field_name, field_data in section_results.items():
                if field_data.get("needs_review", False):
                    review_fields.append({
                        "section": section_name,
                        "field": field_name,
                        "confidence": field_data["confidence"],
                        "value": field_data["value"],
                        "sources": field_data["sources"],
                        "reasoning": field_data["reasoning"]
                    })

        return review_fields

    def generate_report(self, output_path: str) -> None:
        """Generate detailed population report.

        Args:
            output_path: Path to save the report.
        """
        logger.info(f"Generating report: {output_path}")

        # Calculate statistics
        total_fields = 0
        populated_fields = 0
        review_fields_count = 0
        total_confidence = 0.0

        for section_results in self.extraction_results.values():
            for field_data in section_results.values():
                total_fields += 1
                total_confidence += field_data.get("confidence", 0.0)
                
                if not field_data.get("needs_review", False):
                    populated_fields += 1
                else:
                    review_fields_count += 1

        avg_confidence = (
            total_confidence / total_fields if total_fields > 0 else 0.0
        )

        # Get fields for review
        fields_for_review = self.get_fields_for_review()

        # Build report
        report = {
            "summary": {
                "total_fields": total_fields,
                "populated_fields": populated_fields,
                "fields_needing_review": review_fields_count,
                "population_rate": populated_fields / total_fields if total_fields > 0 else 0.0,
                "average_confidence": avg_confidence
            },
            "detailed_results": self.extraction_results,
            "fields_for_review": fields_for_review
        }

        # Save report
        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)

        logger.info(f"Report saved: {output_path}")

        # Print summary
        print("\n" + "="*60)
        print("POPULATION REPORT SUMMARY")
        print("="*60)
        print(f"Total fields: {total_fields}")
        print(f"Populated fields: {populated_fields}")
        print(f"Fields needing review: {review_fields_count}")
        print(f"Population rate: {populated_fields / total_fields * 100:.1f}%")
        print(f"Average confidence: {avg_confidence:.2f}")
        print("="*60)

        if fields_for_review:
            print("\nFields requiring manual review:")
            for field in fields_for_review:
                print(f"  - {field['section']}.{field['field']}: "
                      f"confidence={field['confidence']:.2f}")

    def save_populated_template(self, output_path: str) -> None:
        """Save populated template to file.

        Args:
            output_path: Path to save the template.
        """
        logger.info(f"Saving populated template: {output_path}")

        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(self.populated_template, f, indent=2)

        logger.info(f"Template saved: {output_path}")

    def save_populated_template_docx(self, output_path: str) -> None:
        """Save populated template as a formatted Word document.

        Args:
            output_path: Path to save the DOCX file.
        """
        logger.info(f"Generating DOCX template: {output_path}")

        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)

        # Create document
        doc = Document()

        # Title
        title = doc.add_heading('Drug Safety Report', level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Process each section
        for section_name, section_data in self.populated_template.items():
            # Section heading
            doc.add_heading(section_data.get('title', section_name), level=2)

            # Fields
            fields = section_data.get('fields', {})
            if not fields:
                p = doc.add_paragraph('No data extracted for this section.')
                p.style = 'Intense Quote'
                continue

            # Create table for fields
            if len(fields) > 0:
                table = doc.add_table(rows=1, cols=2)
                table.style = 'Light Grid Accent 1'

                # Header row
                header_cells = table.rows[0].cells
                header_cells[0].text = 'Field'
                header_cells[1].text = 'Value'

                # Format header
                for cell in header_cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.bold = True
                            run.font.color.rgb = RGBColor(255, 255, 255)

                # Add data rows
                for field_name, field_value in fields.items():
                    row_cells = table.add_row().cells
                    row_cells[0].text = field_name.replace('_', ' ').title()
                    
                    # Format value based on type
                    if isinstance(field_value, list):
                        if all(isinstance(row, list) for row in field_value):
                            # Table data - format as a proper table
                            if len(field_value) > 0:
                                # Create nested table for better formatting
                                nested_table = row_cells[1].add_table(rows=len(field_value), cols=len(field_value[0]))
                                nested_table.style = 'Light List Accent 1'
                                for i, row in enumerate(field_value):
                                    for j, cell_val in enumerate(row):
                                        nested_table.rows[i].cells[j].text = str(cell_val)
                            else:
                                row_cells[1].text = 'No data'
                        else:
                            value_text = ', '.join(map(str, field_value))
                            row_cells[1].text = value_text
                    elif isinstance(field_value, dict):
                        value_text = json.dumps(field_value, indent=2)
                        row_cells[1].text = value_text
                    elif field_value is None:
                        row_cells[1].text = 'N/A'
                    else:
                        # Handle long text
                        value_str = str(field_value)
                        row_cells[1].text = value_str
                        # Enable word wrap for long text
                        cell = row_cells[1]
                        for paragraph in cell.paragraphs:
                            paragraph_format = paragraph.paragraph_format
                            paragraph_format.space_after = Pt(6)

                # Set column widths
                table.columns[0].width = Inches(2.5)
                table.columns[1].width = Inches(4.5)

            doc.add_paragraph()  # Spacing between sections

        # Save document
        doc.save(output_path)
        logger.info(f"DOCX template saved: {output_path}")

    def _create_search_query(
        self,
        field_name: str,
        field_config: Dict[str, Any]
    ) -> str:
        """Create search query for field extraction.

        Args:
            field_name: Name of the field.
            field_config: Field configuration dictionary.

        Returns:
            Search query string.
        """
        # Start with field name
        query_parts = [field_name]

        # Add description keywords
        description = field_config.get("description", "")
        # Extract important words (simplified)
        description_words = [
            word.lower() for word in description.split()
            if len(word) > 3 and word.lower() not in ["this", "that", "with", "from"]
        ]
        query_parts.extend(description_words[:3])  # Limit to 3

        # Add extraction hints
        hints = field_config.get("extraction_hints", [])
        query_parts.extend(hints)

        # Combine into query
        query = " ".join(query_parts[:10])  # Limit total query length

        return query


if __name__ == "__main__":
    # Example usage
    import os
    from dotenv import load_dotenv

    from src.ingestion.document_indexer import DocumentIndexer
    from src.population.gpt_extractor import GPTExtractor

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("OPENAI_API_KEY not found in environment")
    else:
        # Initialize components
        indexer = DocumentIndexer(openai_api_key=api_key)
        extractor = GPTExtractor(openai_api_key=api_key)

        # Load template schema
        with open("data/templates/dsr_template.json", 'r') as f:
            schema = json.load(f)

        # Create populator
        populator = FieldPopulator(
            indexer=indexer,
            extractor=extractor,
            template_schema=schema
        )

        # Populate template
        populated = populator.populate_template(confidence_threshold=0.7)

        # Generate report
        populator.generate_report("data/output/population_report.json")
        populator.save_populated_template("data/output/populated_template.json")

