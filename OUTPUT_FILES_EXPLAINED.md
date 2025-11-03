# DSR Output Files Explained

## Overview

The DSR Template Population System generates **two complementary output files** after processing your source documents:

1. **populated_template.json** - Clean, production-ready DSR template
2. **population_report.json** - Detailed extraction audit trail

---

## 1. populated_template.json

### Purpose
The **clean, validated output** containing only high-confidence extracted values. This is the file you'll use for:
- Regulatory submissions
- Final DSR reports
- Integration into other systems
- Human review and approval

### Structure
```json
{
  "header_information": {
    "title": "Header Information",
    "fields": {}  // Only fields with confidence > threshold
  },
  "executive_summary": {
    "title": "Executive Summary",
    "fields": {
      "regulatory_actions": "CAPA"  // High-confidence value
    }
  },
  ...
}
```

### Key Characteristics
✅ **Clean & Simple**: Only contains successfully extracted data  
✅ **Production-Ready**: No metadata, confidence scores, or flags  
✅ **Structured**: Matches your DSR template exactly  
✅ **High-Quality**: Fields below confidence threshold are excluded  

### Example from Your Run
- Study: C-906289-002
- Total patients: 1,257
- Infections by type: Grade 1-3 distributions
- Protocol deviations: lab issues
- Risk mitigation actions: CAPA, retraining

---

## 2. population_report.json

### Purpose
The **comprehensive audit trail** with detailed extraction metadata. Use this for:
- Understanding extraction confidence
- Identifying what needs manual review
- Debugging extraction issues
- Quality assurance
- Development/testing

### Structure
```json
{
  "summary": {
    "total_fields": 36,
    "populated_fields": 20,
    "fields_needing_review": 16,
    "population_rate": 0.56,
    "average_confidence": 0.55
  },
  
  "detailed_results": {
    "section_name": {
      "field_name": {
        "value": "extracted_value",
        "confidence": 0.95,
        "sources": ["file1.xlsx", "file2.pdf"],
        "reasoning": "GPT-4's explanation of extraction",
        "needs_review": false
      }
    }
  },
  
  "fields_for_review": [
    {
      "section": "header_information",
      "field": "drug_safety_report_number",
      "confidence": 0.0,
      "value": null,
      "sources": [...],
      "reasoning": "Why extraction failed..."
    }
  ]
}
```

### Components

#### A. Summary Statistics
- **Total fields**: All fields in your template
- **Populated fields**: Successfully extracted (confidence > threshold)
- **Fields needing review**: Low confidence or null values
- **Population rate**: % successfully populated
- **Average confidence**: Mean confidence across all fields

#### B. Detailed Results
Every single field extraction attempt with:
- **Value**: What was extracted (or null)
- **Confidence**: 0.0 to 1.0 confidence score
- **Sources**: Which documents provided the data
- **Reasoning**: GPT-4's explanation of the extraction
- **Needs review**: Boolean flag for manual review

#### C. Fields for Review
A curated list of only the low-confidence fields that require human attention.

---

## Comparison Table

| Aspect | populated_template.json | population_report.json |
|--------|------------------------|------------------------|
| **Size** | ~94 lines (your run) | ~558 lines (your run) |
| **Use Case** | Production, submission | QA, debugging, auditing |
| **Contents** | Extracted values only | Full extraction metadata |
| **Field Count** | 20 populated fields | All 36 fields analyzed |
| **Confidence** | Only high-confidence | All confidence scores |
| **Includes** | Raw data values | Confidence, sources, reasoning |
| **Review Flags** | None (auto-filtered) | Yes, in `fields_for_review` |
| **Audience** | Regulators, final users | Developers, QA, auditors |

---

## Your Current Run Results

### populated_template.json ✅
**20 of 36 fields successfully extracted** with high confidence:
- Study information (ID: 1257, name: C-906289-002)
- Patient counts (1,257 patients)
- Adverse events by grade (1-3)
- Infections by MedDRA PT (6 types)
- Serious cases (2)
- Neutropenia events (2)
- Protocol deviation details
- Risk mitigation actions

### population_report.json 📊
**16 fields flagged for review** including:
- Header fields (report number, drug name, title, dates)
- Executive summary fields (signal description, purpose)
- Statistical results (not found in data)
- Conclusion fields (assessment, recommendations)

**Why so many flags?**
Your source documents are protocol deviation logs and adverse event data, not a full DSR. These technical documents don't contain high-level assessments that a complete DSR would have.

---

## Workflow Recommendation

1. **Review populated_template.json** first
   - Check if the high-confidence data looks correct
   - This is your baseline extracted data

2. **Examine population_report.json** for context
   - See what couldn't be extracted
   - Understand the confidence levels
   - Review GPT-4's reasoning

3. **Manually fill gaps**
   - Use the "fields_for_review" list
   - Add missing header information
   - Complete executive summaries
   - Fill in statistical analyses

4. **Validate final output**
   - Ensure all required fields are populated
   - Verify regulatory compliance
   - Cross-check against source documents

---

## Example Use Cases

### Use populated_template.json when:
- Submitting to regulatory agencies
- Generating final DSR reports
- Creating dashboards/visualizations
- Integrating with other systems
- Sharing with non-technical stakeholders

### Use population_report.json when:
- Debugging extraction issues
- Understanding why a field wasn't populated
- Auditing the AI's decisions
- Improving extraction hints
- Training new users on the system
- Performing QA checks

---

## Next Steps

Based on your current results:

1. ✅ **High-Quality Extractions**: Your study data, patient counts, and adverse events were extracted with high confidence
2. 🔍 **Manual Review Needed**: Add header information and executive summaries manually
3. 📝 **Consider**: Adding a PDF DSR document to improve extraction of high-level fields

The system worked as designed—it extracted what was present in your technical documents and flagged what was missing! 🎯

