"""
Excel Generator for Nyxo Backend

Handles Excel generation from table data extracted from responses.
"""

import re
import io
from typing import Optional, List, Dict, Any
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from backend.logging.logging_config import get_component_logger

logger = get_component_logger("excel_generator")


class ExcelGenerator:
    def __init__(self):
        self.table_data = []
    
    def _extract_table_data(self, text: str) -> List[Dict[str, Any]]:
        """Extract table data from markdown text"""
        tables = []
        
        # Pattern to match markdown tables with optional leading whitespace
        # Matches: | header1 | header2 | header3 |
        #          |---------|---------|---------|
        #          | data1   | data2   | data3   |
        table_pattern = r'(\s*\|.*\|[\r\n]+\s*\|[\s\-|]+\|[\r\n]+(?:\s*\|.*\|[\r\n]+)+)'
        
        table_matches = re.finditer(table_pattern, text, re.MULTILINE)
        
        for match in table_matches:
            table_text = match.group(1)
            table_data = self._parse_markdown_table(table_text)
            if table_data:
                tables.append(table_data)
                logger.info(f"Successfully parsed table with {len(table_data['headers'])} headers and {len(table_data['data'])} rows")
        
        logger.info(f"Total tables found: {len(tables)}")
        return tables
    
    def _parse_markdown_table(self, table_text: str) -> Optional[Dict[str, Any]]:
        """Parse a single markdown table into structured data"""
        try:
            lines = table_text.strip().split('\n')
            if len(lines) < 3:  # Need header, separator, and at least one data row
                return None
            
            # Extract headers (first line)
            header_line = lines[0].strip()
            headers = [cell.strip() for cell in header_line.split('|')[1:-1]]
            
            # Validate separator line (second line)
            separator_line = lines[1].strip()
            if not re.match(r'^\|[\s\-|]+\|$', separator_line):
                return None
            
            # Extract data rows (skip header and separator lines)
            data_rows = []
            for line in lines[2:]:
                if line.strip() and '|' in line:
                    cells = [cell.strip() for cell in line.split('|')[1:-1]]
                    # Ensure row has correct number of cells
                    if len(cells) == len(headers):
                        data_rows.append(cells)
            
            if not data_rows:
                return None
            
            return {
                'headers': headers,
                'data': data_rows
            }
            
        except Exception as e:
            logger.error(f"Error parsing markdown table: {str(e)}")
            return None
    
    def _create_excel_workbook(self, tables: List[Dict[str, Any]]) -> bytes:
        """Create Excel workbook from table data"""
        try:
            wb = Workbook()
            
            # Define styles
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="273469", end_color="273469", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")
            
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Create a sheet for each table
            for i, table in enumerate(tables):
                if i == 0:
                    ws = wb.active
                    ws.title = f"Table_{i+1}"
                else:
                    ws = wb.create_sheet(title=f"Table_{i+1}")
                
                headers = table['headers']
                data = table['data']
                
                # Add headers
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = border
                
                # Add data
                for row_idx, row_data in enumerate(data, 2):
                    for col_idx, cell_value in enumerate(row_data, 1):
                        cell = ws.cell(row=row_idx, column=col_idx, value=cell_value)
                        cell.border = border
                        cell.alignment = Alignment(horizontal="left", vertical="center")
                
                # Auto-adjust column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
                    ws.column_dimensions[column_letter].width = adjusted_width
            
            # Save to bytes buffer
            buffer = io.BytesIO()
            wb.save(buffer)
            buffer.seek(0)
            
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Error creating Excel workbook: {str(e)}")
            raise Exception(f"Failed to create Excel workbook: {str(e)}")
    
    def generate_excel(self, answer: str) -> bytes:
        """Generate Excel file from table data in the answer"""
        try:
            # Extract table data from the answer
            tables = self._extract_table_data(answer)
            
            if not tables:
                raise Exception("No table data found in the response")
            
            logger.info(f"Found {len(tables)} table(s) in the response")
            
            # Create Excel workbook
            excel_content = self._create_excel_workbook(tables)
            
            return excel_content
            
        except Exception as e:
            logger.error(f"Error generating Excel: {str(e)}")
            raise Exception(f"Failed to generate Excel: {str(e)}") 