# DSR (Drug Safety Report) Template Population System

An intelligent system that automatically populates DSR templates by extracting information from Excel and PDF source documents using OpenAI's GPT-4 and embeddings.

## Features

- **Multi-Format Support**: Processes Excel files (ADAE, protocol deviations) and PDF files (study reports, protocols)
- **Intelligent Extraction**: Uses GPT-4-turbo-preview for accurate field extraction with confidence scoring
- **Semantic Search**: Leverages ChromaDB vector database with OpenAI embeddings for context retrieval
- **Quality Assurance**: Flags low-confidence fields for manual review
- **Comprehensive Reporting**: Generates detailed reports with extraction statistics

## System Requirements

- Python 3.9 or higher
- OpenAI API key
- 8GB+ RAM (for processing large documents)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd safety_drug_pipeline
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp env.example .env
# Edit .env and add your OPENAI_API_KEY
```

## Usage

1. **Prepare your source documents**:
   - Place Excel files (`.xlsx`, `.xls`) in `data/source_documents/`
   - Place PDF files (`.pdf`) in `data/source_documents/`

2. **Run the system**:
```bash
python run.py
```

3. **Review outputs**:
   - `data/output/populated_template.json` - Populated DSR template
   - `data/output/population_report.json` - Detailed extraction report with confidence scores

## Project Structure

```
dsr-template-populator/
├── config/
│   └── openai_config.json          # Configuration file (optional)
├── data/
│   ├── source_documents/           # Input Excel/PDF files
│   ├── templates/
│   │   └── dsr_template.json      # DSR template schema
│   └── output/                     # Generated results
├── src/
│   ├── ingestion/
│   │   ├── excel_reader.py        # Excel file processing
│   │   ├── pdf_reader.py          # PDF file processing
│   │   └── document_indexer.py    # Vector database indexing
│   ├── population/
│   │   ├── gpt_extractor.py       # GPT-4 field extraction
│   │   └── field_populator.py     # Template population logic
│   └── main.py                     # Main orchestration
├── requirements.txt
├── .env                            # Environment variables
├── run.py                          # Entry point
└── README.md
```

## How It Works

1. **Document Ingestion**: Reads all Excel and PDF files from source directories
2. **Text Chunking**: Converts documents into manageable text chunks with metadata
3. **Embedding Generation**: Creates embeddings for all chunks using OpenAI's text-embedding-3-small
4. **Vector Indexing**: Stores embeddings in ChromaDB for semantic search
5. **Field Extraction**: For each template field:
   - Performs semantic search to find relevant context
   - Uses GPT-4 to extract the field value
   - Assigns a confidence score
6. **Quality Control**: Flags fields below confidence threshold for manual review
7. **Report Generation**: Creates detailed reports with statistics

## Configuration

Edit `config/openai_config.json` (optional):
```json
{
  "model": "gpt-4-turbo-preview",
  "embedding_model": "text-embedding-3-small",
  "collection_name": "dsr_documents",
  "confidence_threshold": 0.7
}
```

## Customizing the Template

The DSR template is defined in `data/templates/dsr_template.json`. Each field includes:
- `type`: text, long_text, integer, date, or table
- `required`: true or false
- `description`: What the field should contain
- `extraction_hints`: Keywords to guide extraction

To customize, edit the template JSON file.

## Error Handling

The system includes comprehensive error handling:
- Graceful fallbacks for corrupted PDFs
- Continue processing even if individual fields fail
- Detailed logging for debugging

## Logging

All operations are logged to console with:
- Progress indicators (using tqdm)
- Success/warning/error messages
- Summary statistics

## Limitations

- Requires OpenAI API access (costs apply)
- Processing time depends on document count and size
- Quality depends on source document quality
- Manual review recommended for all outputs

## Next Steps

- Add document caching to avoid reprocessing unchanged files
- Implement batch processing for large document sets
- Add support for more document formats (Word, CSV)
- Export to additional formats (Excel, Word)

## License

[Your License Here]

## Support

For issues or questions, please [create an issue](link-to-issues) or contact the development team.

