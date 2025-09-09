#!/usr/bin/env python3
"""
Script to read NyxO - LawKPIs Dashboard Details Excel file and update 
dashboard_views_and_queries.json with report descriptions from column J.

This script:
1. Reads the Excel file containing dashboard details
2. Extracts report names and descriptions from columns A and J respectively
3. Updates the existing dashboard_views_and_queries.json file with the descriptions
4. Preserves all existing data while adding/updating report_descriptions fields
"""

import pandas as pd
import json
import os
from pathlib import Path
import sys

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

def read_excel_dashboard_details(excel_file_path):
    """
    Read the Excel file and extract report names and descriptions from all dashboard sheets.
    
    Args:
        excel_file_path (str): Path to the Excel file
        
    Returns:
        dict: Dictionary mapping report names to descriptions
    """
    try:
        print(f"Reading Excel file: {excel_file_path}")
        
        # Read the Excel file
        excel_file = pd.ExcelFile(excel_file_path)
        print(f"Available sheets: {excel_file.sheet_names}")
        
        # Process all sheets that contain "Dashboard" in their name, plus "Firm Performance"
        dashboard_sheets = [sheet for sheet in excel_file.sheet_names if 'dashboard' in sheet.lower()]
        
        # Also include "Firm Performance" sheet specifically
        if 'Firm Performance' in excel_file.sheet_names and 'Firm Performance' not in dashboard_sheets:
            dashboard_sheets.append('Firm Performance')
        
        if not dashboard_sheets:
            print("No dashboard sheets found. Processing all sheets...")
            dashboard_sheets = excel_file.sheet_names
        
        print(f"Processing {len(dashboard_sheets)} sheets: {dashboard_sheets}")
        
        # Create mapping of report names to descriptions
        report_mapping = {}
        
        for sheet_name in dashboard_sheets:
            print(f"\nProcessing sheet: {sheet_name}")
            
            try:
                # Read the sheet
                df = pd.read_excel(excel_file_path, sheet_name=sheet_name)
                
                print(f"  Columns: {df.columns.tolist()}")
                print(f"  Data shape: {df.shape}")
                
                # Check if we have enough columns (at least 10 for column J)
                if len(df.columns) < 10:
                    print(f"  Warning: Expected at least 10 columns, but found {len(df.columns)}")
                    continue
                
                # Extract report names from column A (index 0) and descriptions from column J (index 9)
                report_names = df.iloc[:, 0]  # Column A
                report_descriptions = df.iloc[:, 9]  # Column J
                
                sheet_reports = 0
                
                for index, (name, description) in enumerate(zip(report_names, report_descriptions)):
                    # Clean the text
                    name_clean = clean_text(name)
                    description_clean = clean_text(description)
                    
                    # Skip rows where name is empty or is a header
                    if not name_clean or name_clean.lower() in ['report name', 'report', 'name']:
                        continue
                    
                    # Only add if we have a description
                    if description_clean:
                        report_mapping[name_clean] = description_clean
                        sheet_reports += 1
                        print(f"  Found report: '{name_clean}' -> '{description_clean[:100]}{'...' if len(description_clean) > 100 else ''}'")
                
                print(f"  Extracted {sheet_reports} report descriptions from {sheet_name}")
                
            except Exception as e:
                print(f"  Error processing sheet {sheet_name}: {str(e)}")
                continue
        
        print(f"\nTotal extracted {len(report_mapping)} report descriptions from Excel file")
        return report_mapping
        
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        return {}

def update_dashboard_json(json_file_path, report_mapping):
    """
    Update the dashboard JSON file with report descriptions.
    
    Args:
        json_file_path (str): Path to the JSON file
        report_mapping (dict): Dictionary mapping report names to descriptions
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        print(f"\nReading JSON file: {json_file_path}")
        
        # Read the existing JSON file
        with open(json_file_path, 'r', encoding='utf-8') as f:
            dashboard_data = json.load(f)
        
        # Track updates
        updates_made = 0
        reports_found = 0
        
        # Update each dashboard and report
        for dashboard in dashboard_data.get('dashboards', []):
            dashboard_name = dashboard.get('name', 'Unknown')
            print(f"\nProcessing dashboard: {dashboard_name}")
            
            for report in dashboard.get('reports', []):
                report_name = report.get('name', '')
                reports_found += 1
                
                if report_name in report_mapping:
                    old_description = report.get('report_descriptions', '')
                    new_description = report_mapping[report_name]
                    
                    # Update the description
                    report['report_descriptions'] = new_description
                    updates_made += 1
                    
                    print(f"  Updated: '{report_name}'")
                    if old_description:
                        print(f"    Old: {old_description[:100]}{'...' if len(old_description) > 100 else ''}")
                    print(f"    New: {new_description[:100]}{'...' if len(new_description) > 100 else ''}")
                else:
                    print(f"  No description found for: '{report_name}'")
        
        # Write the updated JSON back to file
        with open(json_file_path, 'w', encoding='utf-8') as f:
            json.dump(dashboard_data, f, indent=2, ensure_ascii=False)
        
        print(f"\nUpdate Summary:")
        print(f"  Total reports processed: {reports_found}")
        print(f"  Reports updated: {updates_made}")
        print(f"  Reports without descriptions: {reports_found - updates_made}")
        
        return True
        
    except Exception as e:
        print(f"Error updating JSON file: {str(e)}")
        return False

def find_excel_file():
    """
    Find the Excel file containing dashboard details.
    
    Returns:
        str: Path to the Excel file, or None if not found
    """
    # Look in common locations
    search_paths = [
        Path(__file__).parent.parent / "docs",
        Path(__file__).parent.parent,
        Path(__file__).parent
    ]
    
    # Common file name patterns
    file_patterns = [
        "*Dashboard*Details*.xlsx",
        "*LawKPIs*Dashboard*.xlsx",
        "*NyxO*Dashboard*.xlsx",
        "*Dashboard*.xlsx"
    ]
    
    for search_path in search_paths:
        if search_path.exists():
            for pattern in file_patterns:
                matches = list(search_path.glob(pattern))
                if matches:
                    return str(matches[0])
    
    return None

def main():
    """Main function to run the update process."""
    print("NyxO Dashboard Descriptions Updater")
    print("=" * 50)
    
    # Find the Excel file
    excel_file_path = find_excel_file()
    
    if not excel_file_path:
        print("Error: Could not find Excel file with dashboard details.")
        print("Please ensure the Excel file is in one of these locations:")
        print("  - docs/ directory")
        print("  - project root directory")
        print("  - scripts/ directory")
        print("\nExpected file name patterns:")
        print("  - *Dashboard*Details*.xlsx")
        print("  - *LawKPIs*Dashboard*.xlsx")
        print("  - *NyxO*Dashboard*.xlsx")
        return
    
    print(f"Found Excel file: {excel_file_path}")
    
    # Define paths
    script_dir = Path(__file__).parent
    json_file_path = script_dir.parent / "json_data" / "dashboard_views_and_queries.json"
    
    print(f"JSON file: {json_file_path}")
    
    # Check if JSON file exists
    if not json_file_path.exists():
        print(f"Error: JSON file not found at {json_file_path}")
        return
    
    # Read Excel file and extract descriptions
    report_mapping = read_excel_dashboard_details(excel_file_path)
    
    if not report_mapping:
        print("No report descriptions found in Excel file.")
        return
    
    # Update the JSON file
    success = update_dashboard_json(str(json_file_path), report_mapping)
    
    if success:
        print("\nUpdate completed successfully!")
    else:
        print("\nUpdate failed!")

if __name__ == "__main__":
    main()
