"""GPT-based field extractor for DSR templates.

This module uses OpenAI's GPT-4 to extract specific fields from clinical
safety documents with confidence scoring.
"""

import json
import logging
from typing import Any, Dict, List

from openai import OpenAI

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GPTExtractor:
    """Extracts field values using GPT-4 with structured outputs."""

    def __init__(
        self,
        openai_api_key: str,
        model: str = "gpt-4-turbo-preview",
        temperature: float = 0.1
    ):
        """Initialize GPT extractor.

        Args:
            openai_api_key: OpenAI API key.
            model: Model to use (default: gpt-4-turbo-preview).
            temperature: Sampling temperature (default: 0.1 for consistency).
        """
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        self.temperature = temperature

    def extract_field(
        self,
        field_name: str,
        field_description: str,
        context_chunks: List[Dict[str, Any]],
        field_type: str = "text",
        extraction_hints: List[str] = None
    ) -> Dict[str, Any]:
        """Extract a field value from context chunks.

        Args:
            field_name: Name of the field to extract.
            field_description: Description of what the field contains.
            context_chunks: Relevant document chunks with 'text' and 'metadata'.
            field_type: Type of field (text, long_text, integer, date, table).
            extraction_hints: Optional keywords to guide extraction.

        Returns:
            Dictionary with:
            {
                "value": Any,  # Extracted value
                "confidence": float,  # 0.0-1.0
                "sources": List[str],  # Source files
                "reasoning": str  # Explanation of extraction
            }
        """
        try:
            logger.info(f"Extracting field: {field_name}")

            # Prepare context
            context_text = self._prepare_context(context_chunks)
            hints_text = ""
            if extraction_hints:
                hints_text = f"\nKeywords to look for: {', '.join(extraction_hints)}"

            # Build prompt
            system_prompt = self._get_system_prompt(field_type)
            user_prompt = self._get_user_prompt(
                field_name, field_description, context_text, hints_text
            )

            # Call OpenAI API
            logger.debug(f"Calling {self.model} for field: {field_name}")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"}
            )

            # Parse response
            response_content = response.choices[0].message.content
            result = json.loads(response_content)

            # Get unique sources
            sources = list(set([
                chunk["metadata"].get("source_file", "unknown")
                for chunk in context_chunks
            ]))

            # Ensure all required fields are present
            extracted_result = {
                "value": result.get("value"),
                "confidence": float(result.get("confidence", 0.0)),
                "sources": sources if not result.get("sources") else result["sources"],
                "reasoning": result.get("reasoning", "")
            }

            logger.info(
                f"Extracted {field_name}: {str(extracted_result['value'])[:50]}... "
                f"(confidence: {extracted_result['confidence']:.2f})"
            )

            return extracted_result

        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response for {field_name}: {str(e)}")
            return self._get_empty_result(field_name)

        except Exception as e:
            logger.error(f"Error extracting field {field_name}: {str(e)}")
            return self._get_empty_result(field_name)

    def _prepare_context(self, context_chunks: List[Dict[str, Any]]) -> str:
        """Prepare context text from chunks.

        Args:
            context_chunks: List of context chunks.

        Returns:
            Formatted context string.
        """
        context_parts = []
        for idx, chunk in enumerate(context_chunks):
            metadata = chunk.get("metadata", {})
            source = metadata.get("source_file", "Unknown")
            chunk_idx = metadata.get("chunk_index", idx)

            context_parts.append(
                f"\n--- Context {idx + 1} (from {source}, chunk {chunk_idx}) ---\n"
                f"{chunk['text']}"
            )

        return "\n".join(context_parts)

    def _get_system_prompt(self, field_type: str) -> str:
        """Get system prompt based on field type.

        Args:
            field_type: Type of field to extract.

        Returns:
            System prompt string.
        """
        base_prompt = (
            "You are an expert at extracting information from clinical safety documents. "
            "Your task is to carefully analyze the provided context and extract the "
            "requested information with high accuracy."
        )

        type_guidance = {
            "text": "Extract a short text value (single word or phrase).",
            "long_text": "Extract a longer text passage or description.",
            "integer": "Extract a numeric integer value.",
            "date": "Extract a date in ISO format (YYYY-MM-DD).",
            "table": "Extract tabular data as JSON array of arrays."
        }

        guidance = type_guidance.get(field_type, type_guidance["text"])

        return f"{base_prompt} {guidance}"

    def _get_user_prompt(
        self,
        field_name: str,
        field_description: str,
        context_text: str,
        hints_text: str
    ) -> str:
        """Build user prompt for field extraction.

        Args:
            field_name: Name of the field.
            field_description: Description of the field.
            context_text: Formatted context.
            hints_text: Optional extraction hints.

        Returns:
            User prompt string.
        """
        prompt = f"""Extract the value for the field: "{field_name}"

Field description: {field_description}
{hints_text}

Context from documents:
{context_text}

Return your response as JSON with the following structure:
{{
    "value": <extracted value or null if not found>,
    "confidence": <0.0-1.0 based on how certain you are about the extraction>,
    "reasoning": <brief explanation of how you extracted this value>
}}

If you cannot find the information with reasonable certainty, set confidence to 0.0 and value to null."""

        return prompt

    def _get_empty_result(self, field_name: str) -> Dict[str, Any]:
        """Return empty result when extraction fails.

        Args:
            field_name: Name of the field.

        Returns:
            Empty result dictionary.
        """
        return {
            "value": None,
            "confidence": 0.0,
            "sources": [],
            "reasoning": f"Extraction failed for {field_name}"
        }

    def batch_extract(
        self,
        fields_to_extract: List[Dict[str, Any]],
        shared_context: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """Extract multiple fields using shared context.

        Args:
            fields_to_extract: List of field dictionaries with:
                name, description, type, extraction_hints.
            shared_context: Context chunks to use for all extractions.

        Returns:
            Dictionary mapping field names to extraction results.
        """
        results = {}
        logger.info(f"Batch extracting {len(fields_to_extract)} fields")

        for field in fields_to_extract:
            result = self.extract_field(
                field_name=field["name"],
                field_description=field.get("description", ""),
                context_chunks=shared_context,
                field_type=field.get("type", "text"),
                extraction_hints=field.get("extraction_hints", [])
            )
            results[field["name"]] = result

        return results


if __name__ == "__main__":
    # Example usage
    import os
    from dotenv import load_dotenv

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("OPENAI_API_KEY not found in environment")
    else:
        extractor = GPTExtractor(openai_api_key=api_key)

        # Example extraction
        context = [
            {
                "text": "The drug ABC123 was studied in 250 patients.",
                "metadata": {"source_file": "study_report.pdf"}
            }
        ]

        result = extractor.extract_field(
            field_name="total_patients",
            field_description="Total number of patients in the study",
            context_chunks=context,
            field_type="integer",
            extraction_hints=["patient", "study", "number"]
        )

        print(f"\nExtraction result:")
        print(json.dumps(result, indent=2))

