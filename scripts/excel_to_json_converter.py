#!/usr/bin/env python3
"""
One-time script to convert NyxO Business Terms Mapping Excel file to JSON.
Uses the 'Common Terms' sheet with column A as 'term' key, column B as 'meaning' key, and column C as 'technical_details' key in the JSON output.
Handles multi-line content in all columns.
Generates JSON with the structure: {"contexts": [{"name": "common", "terms": [...]}]}
"""

import pandas as pd
import json
import os
from pathlib import Path

def clean_text(text):
    """Clean and normalize text content."""
    if pd.isna(text) or text is None:
        return ""
    
    # Convert to string and strip whitespace
    text = str(text).strip()
    
    # Handle multi-line content by splitting and rejoining with proper formatting
    if '\n' in text:
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)
    
    return text

def convert_excel_to_json(excel_file_path, output_file_path):
    """
    Convert Excel file to JSON using the 'Common Terms' sheet with columns A, B, and C.
    
    Args:
        excel_file_path (str): Path to the Excel file
        output_file_path (str): Path for the output JSON file
    """
    try:
        # Read the Excel file, specifically the 'Common Terms' sheet
        print(f"Reading Excel file: {excel_file_path}")
        print("Using sheet: 'Common Terms'")
        df = pd.read_excel(excel_file_path, sheet_name='Common Terms')
        
        # Check if the required columns exist
        expected_columns = ['Terminology', 'Meaning', 'Technical Explanations']
        missing_columns = [col for col in expected_columns if col not in df.columns]
        
        if missing_columns:
            print(f"Error: Missing required columns: {missing_columns}")
            print(f"Available columns: {df.columns.tolist()}")
            return False
        
        # Get column names for reference
        column_names = df.columns.tolist()
        print(f"Excel columns: {column_names}")
        
        # Extract the required columns
        terminology_col = df['Terminology']
        meaning_col = df['Meaning']
        technical_explanations_col = df['Technical Explanations']
        
        # Create terms array
        terms_data = []
        
        for index, (term, meaning, technical_details) in enumerate(zip(terminology_col, meaning_col, technical_explanations_col)):
            # Clean the text
            term_clean = clean_text(term)
            meaning_clean = clean_text(meaning)
            technical_details_clean = clean_text(technical_details)
            
            # Skip rows where all three fields are empty
            if not term_clean and not meaning_clean and not technical_details_clean:
                continue
            
            # Create entry
            entry = {
                "term": term_clean,
                "meaning": meaning_clean,
                "technical_details": technical_details_clean
            }
            
            terms_data.append(entry)
        
        # Create the final JSON structure with contexts
        json_data = {
            "contexts": [
                {
                    "name": "common",
                    "terms": terms_data
                }
            ]
        }
        
        # Write to JSON file
        with open(output_file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        print(f"Successfully converted {len(terms_data)} entries to JSON")
        print(f"Output saved to: {output_file_path}")
        
        # Print first few entries as preview
        print("\nPreview of first 3 entries:")
        for i, entry in enumerate(terms_data[:3]):
            print(f"\nEntry {i+1}:")
            print(f"  Term: {entry['term']}")
            print(f"  Meaning: {entry['meaning']}")
            print(f"  Technical Details: {entry['technical_details']}")
        
        return True
        
    except FileNotFoundError:
        print(f"Error: Excel file not found at {excel_file_path}")
        return False
    except Exception as e:
        print(f"Error processing Excel file: {str(e)}")
        return False

def main():
    """Main function to run the conversion."""
    # Get the script directory
    script_dir = Path(__file__).parent
    docs_dir = script_dir.parent / "docs"
    
    # Define file paths - use the newer Excel file with Common and Uncommon terms
    excel_file = docs_dir / "NyxO - Business Terms Mapping(Common and Uncommon) (1).xlsx"
    output_file = docs_dir / "business_terms_mapping.json"
    
    print("NyxO Business Terms Excel to JSON Converter")
    print("=" * 50)
    print(f"Input Excel file: {excel_file}")
    print(f"Sheet: Common Terms")
    print(f"Output JSON file: {output_file}")
    print(f"JSON Structure: {{\"contexts\": [{{\"name\": \"common\", \"terms\": [...]}}]}}")
    print()
    
    # Check if Excel file exists
    if not excel_file.exists():
        print(f"Error: Excel file not found at {excel_file}")
        print("Please ensure the Excel file is in the docs directory.")
        return
    
    # Convert Excel to JSON
    success = convert_excel_to_json(str(excel_file), str(output_file))
    
    if success:
        print("\nConversion completed successfully!")
    else:
        print("\nConversion failed!")

if __name__ == "__main__":
    main() 