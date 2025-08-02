#!/usr/bin/env python3
"""
One-time script to convert NyxO Business Terms Mapping Excel file to JSON.
Uses column D as 'term' key, column E as 'meaning' key, and column F as 'technical_details' key in the JSON output.
Handles multi-line content in all columns.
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
    Convert Excel file to JSON using columns D, E, and F.
    
    Args:
        excel_file_path (str): Path to the Excel file
        output_file_path (str): Path for the output JSON file
    """
    try:
        # Read the Excel file
        print(f"Reading Excel file: {excel_file_path}")
        df = pd.read_excel(excel_file_path)
        
        # Check if columns D, E, and F exist (index 3, 4, and 5 in pandas)
        if len(df.columns) < 6:
            print("Error: Excel file doesn't have enough columns. Need at least 6 columns (A-F).")
            return False
        
        # Get column names for reference
        column_names = df.columns.tolist()
        print(f"Excel columns: {column_names}")
        
        # Extract columns D, E, and F (index 3, 4, and 5)
        column_d = df.iloc[:, 3]  # Column D
        column_e = df.iloc[:, 4]  # Column E
        column_f = df.iloc[:, 5]  # Column F
        
        # Create JSON data
        json_data = []
        
        for index, (term, meaning, technical_details) in enumerate(zip(column_d, column_e, column_f)):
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
            
            json_data.append(entry)
        
        # Write to JSON file
        with open(output_file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        print(f"Successfully converted {len(json_data)} entries to JSON")
        print(f"Output saved to: {output_file_path}")
        
        # Print first few entries as preview
        print("\nPreview of first 3 entries:")
        for i, entry in enumerate(json_data[:3]):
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
    
    # Define file paths
    excel_file = docs_dir / "NyxO - Business Terms Mapping.xlsx"
    output_file = docs_dir / "business_terms_mapping.json"
    
    print("NyxO Business Terms Excel to JSON Converter")
    print("=" * 50)
    print(f"Input Excel file: {excel_file}")
    print(f"Output JSON file: {output_file}")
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