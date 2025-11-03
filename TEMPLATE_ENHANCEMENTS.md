# DSR Template Enhancements

## Overview
The DSR template has been enhanced to better align with real-world Drug Safety Reports, particularly those focused on infection safety signals (as seen in the Pralsetinib example).

## New Sections Added

### 1. Laboratory Abnormalities (New Section)
**Location:** Between "patient_narratives" and "risk_assessment"

**Fields:**
- `neutropenia_events`: Number of neutropenia events observed
- `lymphopenia_events`: Number of lymphopenia events observed  
- `laboratory_abnormalities_summary`: Summary of clinically significant lab abnormalities

**Rationale:** Many safety signals involve hematologic abnormalities that predispose patients to infections. This section captures these key laboratory findings.

## Enhanced Sections

### 2. Clinical Data Summary
**Added Fields:**
- `study_id`: Study protocol number (e.g., BO42864, BO42863)
  - **Why:** Adds specificity beyond study names
- `adverse_events_by_grade`: Distribution table of AEs by severity (Grade 1-5)
  - **Why:** Critical for regulatory reporting
- `meddra_coding`: MedDRA Preferred Terms for key adverse events
  - **Why:** Required for standardized medical coding
- `infections_by_meddra_pt`: Distribution table of infections by MedDRA Preferred Term
  - **Why:** Essential for detailed infection analysis

**Enhanced Extraction Hints:**
- `study_name`: Added "AcceleRET-Lung", "ARROW" as examples
- `total_patients`: Added "n=" as alternative to "N="

### 3. Patient Narratives
**Added Fields:**
- `fatal_infections_count`: Number of Grade 5 fatal infections
- `life_threatening_infections_count`: Number of Grade 4 infections
- `severe_infections_count`: Number of Grade 3 infections
- `opportunistic_infections_count`: Number of opportunistic infections

**Rationale:** Grade-specific infection counts are standard in safety reporting and allow for precise risk stratification.

## Template Structure

The complete template now includes **7 sections**:

1. **header_information** - Report identifiers and metadata
2. **executive_summary** - Signal description, purpose, labeling
3. **clinical_data_summary** - Study data, AEs, statistics
4. **patient_narratives** - Case counts by severity and type
5. **laboratory_abnormalities** ⭐ NEW
6. **risk_assessment** - Severity, frequency, causality
7. **conclusions** - Assessment and recommendations

## Field Statistics

- **Total Sections:** 7
- **Total Fields:** 40+ fields
- **Required Fields:** 11
- **Optional Fields:** 29+

## Alignment with Real DSRs

This enhanced template now captures key elements typically found in regulatory DSRs:

✅ **Drug Information:** INN, trade name, report numbers  
✅ **Study Details:** Names, IDs, patient counts  
✅ **Adverse Events:** By grade, MedDRA coding, distributions  
✅ **Infection-Specific:** Fatal, life-threatening, opportunistic counts  
✅ **Laboratory Data:** Neutropenia, lymphopenia events  
✅ **Statistical Analysis:** Results, time-to-event  
✅ **Risk Assessment:** Severity, frequency, causality  
✅ **Regulatory Output:** Conclusions, recommendations

## Extraction Guidance

Each field includes:
- **Type:** text, long_text, integer, date, or table
- **Description:** What the field should contain
- **Extraction Hints:** Keywords to guide GPT-4 extraction

This comprehensive hint system helps the LLM locate and extract the right information from complex clinical documents.

## Compatibility

✅ Fully backward compatible with existing code  
✅ No breaking changes to main.py or field_populator.py  
✅ Enhanced extraction hints improve accuracy  
✅ New optional fields won't fail on older documents

## Next Steps

The system is now ready to process real-world DSR documents with:
- Multiple clinical studies
- Grade-stratified adverse events
- MedDRA-coded data
- Laboratory abnormalities
- Infection-specific analysis

All fields are properly typed and include extraction hints optimized for clinical safety documents.

