# Quick Start Guide

Get your DSR Template Population System up and running in minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Configure OpenAI API Key

```bash
# Copy the example file
cp env.example .env

# Edit .env and add your API key
nano .env  # or use your preferred editor
```

Set `OPENAI_API_KEY=your-actual-api-key-here`

## Step 3: Add Your Documents

Place your source documents in the appropriate directory:

```bash
# Excel files (ADAE, protocol deviations, etc.)
cp your_file.xlsx data/source_documents/

# PDF files (study reports, protocols, etc.)
cp your_report.pdf data/source_documents/
```

## Step 4: Run the System

```bash
python run.py
```

The system will:
1. Process all documents in `data/source_documents/`
2. Create embeddings and index them in ChromaDB
3. Populate the DSR template with extracted data
4. Generate a detailed report

## Step 5: Review Results

Check the output files in `data/output/`:

- **populated_template.json**: The populated DSR template
- **population_report.json**: Detailed extraction report with confidence scores

### Understanding the Report

The population report includes:
- **Summary Statistics**: Total fields, population rate, average confidence
- **Detailed Results**: Extraction details for each field
- **Fields for Review**: Low-confidence fields requiring manual verification

### Example Output

```json
{
  "summary": {
    "total_fields": 25,
    "populated_fields": 20,
    "fields_needing_review": 5,
    "population_rate": 0.8,
    "average_confidence": 0.85
  }
}
```

## Troubleshooting

### No documents processed
- Ensure files are in `data/source_documents/`
- Check file extensions (`.xlsx`, `.xls`, `.pdf`)
- Verify file permissions

### API errors
- Confirm your OpenAI API key is correct
- Check your API usage limits
- Ensure you have credits/quota

### Low confidence scores
- Add more source documents
- Ensure source documents contain relevant information
- Adjust confidence threshold in `config/openai_config.json`

### ChromaDB errors
- Delete `chroma_db/` directory and rerun
- Check disk space availability

## Advanced Usage

### Custom Confidence Threshold

Edit `config/openai_config.json`:

```json
{
  "confidence_threshold": 0.8
}
```

### Using Different GPT Model

```json
{
  "model": "gpt-4"
}
```

### Reset Index

To reprocess all documents:

```bash
rm -rf chroma_db/
python run.py
```

## Next Steps

- Review the detailed README.md for comprehensive documentation
- Customize the DSR template in `data/templates/dsr_template.json`
- Explore the source code to understand the implementation

## Support

For issues or questions:
1. Check the logs for error messages
2. Review the README.md troubleshooting section
3. Check OpenAI API status
4. Verify all prerequisites are met

Happy extracting! 🚀

