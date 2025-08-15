#!/usr/bin/env python3
"""
One-time script to convert NyxO Business Terms Mapping Excel file to JSON.
Uses the 'Custom Terms By Context' sheet with column C as 'term' key, column D as 'meaning' key, and column E as 'technical_details' key in the JSON output.
Handles multi-line content in all columns and context inheritance.
Generates JSON with the structure: {"contexts": [{"name": "context_name", "terms": [...]}]}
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

def process_common_terms_sheet(excel_file_path):
    """
    Process the 'Common Terms' sheet to extract common context terms.
    
    Args:
        excel_file_path (str): Path to the Excel file
        
    Returns:
        list: Terms data for common context
    """
    try:
        print("Processing 'Common Terms' sheet...")
        df = pd.read_excel(excel_file_path, sheet_name='Common Terms')
        
        # Check if the required columns exist
        expected_columns = ['Terminology', 'Meaning', 'Technical Explanations']
        missing_columns = [col for col in expected_columns if col not in df.columns]
        
        if missing_columns:
            print(f"Warning: Missing required columns in Common Terms sheet: {missing_columns}")
            print(f"Available columns: {df.columns.tolist()}")
            return []
        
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
        
        print(f"Processed {len(terms_data)} terms from Common Terms sheet")
        return terms_data
        
    except Exception as e:
        print(f"Error processing Common Terms sheet: {str(e)}")
        return []

def process_custom_terms_by_context_sheet(excel_file_path):
    """
    Process the 'Custom Terms By Context' sheet to extract context-specific terms.
    
    Args:
        excel_file_path (str): Path to the Excel file
        
    Returns:
        dict: Dictionary of context names to terms data
    """
    try:
        print("Processing 'Custom Terms By Context' sheet...")
        df = pd.read_excel(excel_file_path, sheet_name='Custom Terms By Context')
        
        # Get column names for reference
        column_names = df.columns.tolist()
        print(f"Excel columns: {column_names}")
        
        # Check that we have at least 5 columns (A, B, C, D, E)
        if len(df.columns) < 5:
            print(f"Warning: Expected at least 5 columns, but found {len(df.columns)}")
            print(f"Available columns: {column_names}")
            return {}
        
        # Extract the required columns by index (C=2, D=3, E=4)
        context_col = df.iloc[:, 0]  # Column A: Context Name
        terminology_col = df.iloc[:, 2]  # Column C: Terminology
        meaning_col = df.iloc[:, 3]  # Column D: Meaning
        technical_explanations_col = df.iloc[:, 4]  # Column E: Technical Explanation
        
        # Group data by context
        contexts_data = {}
        current_context = None
        
        for index, (context, term, meaning, technical_details) in enumerate(zip(context_col, terminology_col, meaning_col, technical_explanations_col)):
            # Handle context inheritance
            if pd.notna(context) and str(context).strip():
                current_context = clean_text(context)
            
            # Skip rows where we don't have a current context
            if not current_context:
                continue
            
            # Clean the text
            term_clean = clean_text(term)
            meaning_clean = clean_text(meaning)
            technical_details_clean = clean_text(technical_details)
            
            # Skip rows where all three fields are empty
            if not term_clean and not meaning_clean and not technical_details_clean:
                continue
            
            # Initialize context if not exists
            if current_context not in contexts_data:
                contexts_data[current_context] = []
            
            # Create entry
            entry = {
                "term": term_clean,
                "meaning": meaning_clean,
                "technical_details": technical_details_clean
            }
            
            contexts_data[current_context].append(entry)
        
        custom_terms_count = sum(len(terms) for terms in contexts_data.values())
        print(f"Processed {custom_terms_count} terms across {len(contexts_data)} contexts from Custom Terms By Context sheet")
        return contexts_data
        
    except Exception as e:
        print(f"Error processing Custom Terms By Context sheet: {str(e)}")
        return {}

def convert_excel_to_json(excel_file_path, output_file_path):
    """
    Convert Excel file to JSON using both 'Common Terms' and 'Custom Terms By Context' sheets.
    
    Args:
        excel_file_path (str): Path to the Excel file
        output_file_path (str): Path for the output JSON file
    """
    try:
        print(f"Reading Excel file: {excel_file_path}")
        
        # Process both sheets
        common_terms = process_common_terms_sheet(excel_file_path)
        custom_contexts = process_custom_terms_by_context_sheet(excel_file_path)
        
        # Create the final JSON structure with contexts
        contexts_list = []
        
        # Add common context first
        if common_terms:
            contexts_list.append({
                "name": "common",
                "terms": common_terms
            })
        
        # Add custom contexts
        for context_name, terms in custom_contexts.items():
            contexts_list.append({
                "name": context_name,
                "terms": terms
            })
        
        json_data = {
            "contexts": contexts_list
        }
        
        # Write to JSON file
        with open(output_file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        total_terms = len(common_terms) + sum(len(terms) for terms in custom_contexts.values())
        total_contexts = (1 if common_terms else 0) + len(custom_contexts)
        print(f"\nSuccessfully converted {total_terms} entries across {total_contexts} contexts to JSON")
        print(f"Output saved to: {output_file_path}")
        
        # Print summary by context
        print("\nSummary by context:")
        if common_terms:
            print(f"  common: {len(common_terms)} terms")
        for context_name, terms in custom_contexts.items():
            print(f"  {context_name}: {len(terms)} terms")
        
        # Print first entry from common and first custom context as preview
        print("\nPreview:")
        if common_terms:
            entry = common_terms[0]
            print(f"\nContext: common")
            print(f"  Term: {entry['term'][:100]}{'...' if len(entry['term']) > 100 else ''}")
            print(f"  Meaning: {entry['meaning'][:100]}{'...' if len(entry['meaning']) > 100 else ''}")
            print(f"  Technical Details: {entry['technical_details'][:100]}{'...' if len(entry['technical_details']) > 100 else ''}")
        
        # Show first custom context as well
        if custom_contexts:
            first_custom_context = list(custom_contexts.items())[0]
            context_name, terms = first_custom_context
            if terms:
                entry = terms[0]
                print(f"\nContext: {context_name}")
                print(f"  Term: {entry['term'][:100]}{'...' if len(entry['term']) > 100 else ''}")
                print(f"  Meaning: {entry['meaning'][:100]}{'...' if len(entry['meaning']) > 100 else ''}")
                print(f"  Technical Details: {entry['technical_details'][:100]}{'...' if len(entry['technical_details']) > 100 else ''}")
        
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
    print(f"Sheets: 'Common Terms' + 'Custom Terms By Context'")
    print(f"Output JSON file: {output_file}")
    print(f"Common Terms: A=term, B=meaning, C=technical_details")
    print(f"Custom Terms: C=term, D=meaning, E=technical_details")
    print(f"JSON Structure: {{\"contexts\": [{{\"name\": \"common\", \"terms\": [...]}}, {{\"name\": \"context_name\", \"terms\": [...]}}]}}")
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