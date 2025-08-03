"""
PDF Generator for Nyxo Backend

Handles PDF generation from HTML templates with support for charts and custom styling.
"""

import base64
import json
import os
from typing import Optional, Dict, Any
from jinja2 import Template
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import io
import numpy as np

from backend.logging.logging_config import get_component_logger

logger = get_component_logger("pdf_generator")


class PDFGenerator:
    def __init__(self):
        self.default_template = self._get_default_template()
        self.font_config = FontConfiguration()
    
    def _get_default_template(self) -> str:
        """Get the default HTML template for PDF generation"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>NyxO Response</title>
            <style>
                @page {
                    size: A4;
                    margin: 1in;
                                    @top-center {
                    content: "Legal Analysis";
                    font-size: 10pt;
                    color: #666;
                }
                    @bottom-center {
                        content: "Page " counter(page) " of " counter(pages);
                        font-size: 10pt;
                        color: #666;
                    }
                }
                
                body {
                    font-family: 'Arial', sans-serif;
                    line-height: 1.6;
                    color: #333;
                    margin: 0;
                    padding: 20px;
                }
                
                .header {
                    text-align: center;
                    margin-bottom: 30px;
                    border-bottom: 2px solid #273469;
                    padding-bottom: 20px;
                }
                
                .logo {
                    max-height: 60px;
                    max-width: 200px;
                    margin-bottom: 10px;
                }
                
                .lawfirm-name {
                    font-size: 24px;
                    font-weight: bold;
                    color: #273469;
                    margin: 10px 0;
                }
                
                .question-section {
                    margin-bottom: 30px;
                    background-color: #f8f9fa;
                    padding: 20px;
                    border-radius: 8px;
                    border-left: 4px solid #273469;
                }
                
                .question-title {
                    font-size: 18px;
                    font-weight: bold;
                    color: #273469;
                    margin-bottom: 10px;
                }
                
                .question-text {
                    font-size: 16px;
                    color: #555;
                }
                
                .answer-section {
                    margin-bottom: 30px;
                }
                
                .answer-title {
                    font-size: 18px;
                    font-weight: bold;
                    color: #273469;
                    margin-bottom: 15px;
                }
                
                .answer-content {
                    font-size: 14px;
                    line-height: 1.8;
                }
                
                .chart-container {
                    text-align: center;
                    margin: 20px 0;
                    page-break-inside: avoid;
                }
                
                .chart-image {
                    max-width: 100%;
                    height: auto;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                }
                
                .footer {
                    margin-top: 40px;
                    text-align: center;
                    font-size: 12px;
                    color: #666;
                    border-top: 1px solid #ddd;
                    padding-top: 20px;
                }
                
                /* Markdown styling */
                h1, h2, h3, h4, h5, h6 {
                    color: #273469;
                    margin-top: 20px;
                    margin-bottom: 10px;
                }
                
                h1 { font-size: 20px; }
                h2 { font-size: 18px; }
                h3 { font-size: 16px; }
                
                p {
                    margin-bottom: 12px;
                }
                
                ul, ol {
                    margin-bottom: 12px;
                    padding-left: 20px;
                }
                
                li {
                    margin-bottom: 5px;
                }
                
                code {
                    background-color: #f4f4f4;
                    padding: 2px 4px;
                    border-radius: 3px;
                    font-family: 'Courier New', monospace;
                    font-size: 13px;
                }
                
                pre {
                    background-color: #f4f4f4;
                    padding: 15px;
                    border-radius: 5px;
                    overflow-x: auto;
                    margin: 15px 0;
                }
                
                pre code {
                    background-color: transparent;
                    padding: 0;
                }
                
                table {
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                    page-break-inside: avoid;
                    font-size: 12px;
                }
                
                /* Keep detailed data sections with their tables on the same page */
                .detailed-data-section {
                    page-break-inside: avoid;
                    page-break-after: auto;
                }
                
                .detailed-data-section h3 {
                    page-break-after: avoid;
                }
                
                .detailed-data-section table {
                    page-break-before: avoid;
                }
                
                th, td {
                    border: 1px solid #ddd;
                    padding: 10px 12px;
                    text-align: left;
                    vertical-align: top;
                }
                
                th {
                    background-color: #f8f9fa;
                    font-weight: bold;
                    color: #273469;
                    font-size: 13px;
                }
                
                tr:nth-child(even) {
                    background-color: #f9f9f9;
                }
                
                tr:hover {
                    background-color: #f5f5f5;
                }
                
                blockquote {
                    border-left: 4px solid #273469;
                    margin: 15px 0;
                    padding-left: 15px;
                    color: #666;
                    font-style: italic;
                }
            </style>
        </head>
        <body>
            <div class="header">
                {% if logo_base64 %}
                <img src="{{ logo_base64 }}" alt="Logo" class="logo">
                {% endif %}
                {% if lawfirm_data and lawfirm_data.name %}
                <div class="lawfirm-name">{{ lawfirm_data.name }}</div>
                {% else %}
                <div class="lawfirm-name">Legal Analysis</div>
                {% endif %}
                <div style="font-size: 14px; color: #666;">Professional Legal Analysis</div>
            </div>
            
            <div class="question-section">
                <div class="question-title">Question</div>
                <div class="question-text">{{ question }}</div>
            </div>
            
            <div class="answer-section">
                <div class="answer-title">Legal Analysis</div>
                <div class="answer-content">
                    {{ answer_html | safe }}
                </div>
            </div>
            
            {% if chart_image %}
            <div class="chart-container">
                <img src="data:image/png;base64,{{ chart_image }}" alt="Chart" class="chart-image">
            </div>
            {% endif %}
            
            <div class="footer">
                <p>Generated by Legal Analysis Platform</p>
                <p>This document was automatically generated based on AI analysis.</p>
            </div>
        </body>
        </html>
        """
    
    def _create_chart_from_table_data(self, table_data: str) -> Optional[Dict[str, Any]]:
        """Create chart data from markdown table data"""
        try:
            import re
            
            # Parse the table data
            lines = table_data.strip().split('\n')
            if len(lines) < 3:  # Need header, separator, and at least one data row
                return None
            
            # Extract headers (first line)
            header_line = lines[0].strip()
            headers = [cell.strip() for cell in header_line.split('|')[1:-1]]
            
            # Extract data rows (skip header and separator lines)
            data_rows = []
            for line in lines[2:]:  # Skip header and separator
                if line.strip() and '|' in line:
                    cells = [cell.strip() for cell in line.split('|')[1:-1]]
                    data_rows.append(cells)
            
            if not data_rows:
                return None
            
            # Find numeric columns (for chart values)
            numeric_columns = []
            for i, header in enumerate(headers):
                # Check if this column contains numeric data
                try:
                    for row in data_rows:
                        if i < len(row):
                            # Remove currency symbols and commas, then try to convert
                            value_str = row[i].replace('$', '').replace(',', '').strip()
                            float(value_str)
                            numeric_columns.append(i)
                            break
                except (ValueError, IndexError):
                    continue
            
            if not numeric_columns:
                return None
            
            # Use the first numeric column for values
            value_col_idx = numeric_columns[0]
            label_col_idx = 0 if value_col_idx != 0 else 1 if len(headers) > 1 else 0
            
            # Extract labels and values
            labels = []
            values = []
            
            for row in data_rows:
                if len(row) > max(label_col_idx, value_col_idx):
                    label = row[label_col_idx]
                    try:
                        value_str = row[value_col_idx].replace('$', '').replace(',', '').strip()
                        value = float(value_str)
                        labels.append(label)
                        values.append(value)
                    except (ValueError, IndexError):
                        continue
            
            if not labels or not values:
                return None
            
            # Create chart configuration
            chart_config = {
                'type': 'bar',
                'data': {
                    'labels': labels,
                    'datasets': [{
                        'label': headers[value_col_idx] if value_col_idx < len(headers) else 'Values',
                        'data': values,
                        'backgroundColor': [
                            '#273469', '#4A90E2', '#7ED321', '#F5A623', '#D0021B',
                            '#9013FE', '#50E3C2', '#B8E986', '#F8E71C', '#FF6B6B'
                        ] * (len(values) // 10 + 1)  # Repeat colors if needed
                    }]
                }
            }
            
            return chart_config
            
        except Exception as e:
            logger.error(f"Error creating chart from table data: {str(e)}")
            return None
    
    def _render_chart(self, chart_data: Dict[str, Any]) -> Optional[str]:
        """Render chart data to a base64 encoded PNG image"""
        try:
            if not chart_data:
                return None
            
            # If chart_data is a string, try to parse it as JSON
            if isinstance(chart_data, str):
                try:
                    chart_data = json.loads(chart_data)
                except json.JSONDecodeError:
                    # If it's not JSON, try to create chart from table data
                    chart_config = self._create_chart_from_table_data(chart_data)
                    if chart_config:
                        chart_data = chart_config
                    else:
                        return None
            
            if not chart_data or 'type' not in chart_data:
                return None
            
            chart_type = chart_data['type']
            data = chart_data.get('data', {})
            
            # Clear any existing plots
            plt.clf()
            
            if chart_type == 'bar':
                labels = data.get('labels', [])
                datasets = data.get('datasets', [])
                
                if datasets and len(datasets) > 0:
                    dataset = datasets[0]
                    values = dataset.get('data', [])
                    colors = dataset.get('backgroundColor', ['#273469'] * len(values))
                    
                    plt.figure(figsize=(12, 8))
                    bars = plt.bar(labels, values, color=colors)
                    plt.title(dataset.get('label', 'Chart'), fontsize=16, fontweight='bold')
                    plt.xlabel('Categories')
                    plt.ylabel('Values')
                    plt.xticks(rotation=45, ha='right')
                    plt.tight_layout()
                    
            elif chart_type == 'line':
                labels = data.get('labels', [])
                datasets = data.get('datasets', [])
                
                if datasets and len(datasets) > 0:
                    plt.figure(figsize=(12, 8))
                    for dataset in datasets:
                        values = dataset.get('data', [])
                        color = dataset.get('borderColor', '#273469')
                        label = dataset.get('label', 'Data')
                        plt.plot(labels, values, color=color, label=label, linewidth=2, marker='o')
                    
                    plt.title('Line Chart', fontsize=16, fontweight='bold')
                    plt.xlabel('Categories')
                    plt.ylabel('Values')
                    plt.legend()
                    plt.xticks(rotation=45, ha='right')
                    plt.tight_layout()
                    
            elif chart_type == 'pie':
                labels = data.get('labels', [])
                datasets = data.get('datasets', [])
                
                if datasets and len(datasets) > 0:
                    dataset = datasets[0]
                    values = dataset.get('data', [])
                    colors = dataset.get('backgroundColor', plt.cm.Set3(np.linspace(0, 1, len(values))))
                    
                    plt.figure(figsize=(10, 10))
                    plt.pie(values, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
                    plt.title(dataset.get('label', 'Pie Chart'), fontsize=16, fontweight='bold')
                    plt.axis('equal')
                    plt.tight_layout()
            
            # Save to bytes buffer
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
            buffer.seek(0)
            
            # Convert to base64
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            buffer.close()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            logger.error(f"Error rendering chart: {str(e)}")
            return None
    
    def _convert_markdown_to_html(self, markdown_text: str) -> str:
        """Convert markdown text to HTML for PDF rendering"""
        import re
        
        html = markdown_text
        
        # First, let's find and process "Detailed Data" sections to keep them together
        # Split the text into lines to process content more carefully
        lines = html.split('\n')
        processed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Check if this line is a "Detailed Data" heading
            if line in ['**Detailed Data:**', 'Detailed Data:']:
                # Start a detailed data section container
                processed_lines.append('<div class="detailed-data-section">')
                processed_lines.append(f'<h3>{line.replace("**", "")}</h3>')
                i += 1
                
                # Look for the next table that follows
                while i < len(lines):
                    next_line = lines[i].strip()
                    
                    # Check if this line starts a table
                    if next_line.startswith('|') and next_line.endswith('|') and '|' in next_line[1:-1]:
                        # This is a table, process it
                        table_lines = [next_line]
                        i += 1
                        
                        # Look for the separator line
                        if i < len(lines) and re.match(r'^\|[\s\-|]+\|$', lines[i].strip()):
                            i += 1  # Skip separator
                            
                            # Collect all data rows
                            while i < len(lines):
                                data_line = lines[i].strip()
                                if data_line.startswith('|') and data_line.endswith('|') and '|' in data_line[1:-1]:
                                    table_lines.append(data_line)
                                    i += 1
                                else:
                                    break
                            
                            # Convert the collected table lines to HTML
                            if len(table_lines) >= 2:  # At least header and one data row
                                html_table = self._convert_table_lines_to_html(table_lines)
                                processed_lines.append(html_table)
                                processed_lines.append('</div>')  # Close the detailed data section
                                break
                            else:
                                # Not a valid table, add lines as-is
                                processed_lines.extend(table_lines)
                                processed_lines.append('</div>')  # Close the detailed data section
                                break
                        else:
                            # No separator found, not a table
                            processed_lines.append(next_line)
                            processed_lines.append('</div>')  # Close the detailed data section
                            i += 1
                            break
                    else:
                        # Not a table, add the line and continue looking
                        processed_lines.append(next_line)
                        i += 1
                        
                        # If we hit another heading or significant content, close the section
                        if next_line.startswith('#') or next_line.startswith('**') or next_line.startswith('*'):
                            processed_lines.append('</div>')  # Close the detailed data section
                            break
            else:
                # Check if this line starts a table (has pipes and looks like a header)
                if line.startswith('|') and line.endswith('|') and '|' in line[1:-1]:
                    # This might be the start of a table
                    table_lines = [line]
                    i += 1
                    
                    # Look for the separator line
                    if i < len(lines) and re.match(r'^\|[\s\-|]+\|$', lines[i].strip()):
                        i += 1  # Skip separator
                        
                        # Collect all data rows
                        while i < len(lines):
                            data_line = lines[i].strip()
                            if data_line.startswith('|') and data_line.endswith('|') and '|' in data_line[1:-1]:
                                table_lines.append(data_line)
                                i += 1
                            else:
                                break
                        
                        # Convert the collected table lines to HTML
                        if len(table_lines) >= 2:  # At least header and one data row
                            html_table = self._convert_table_lines_to_html(table_lines)
                            processed_lines.append(html_table)
                        else:
                            # Not a valid table, add lines as-is
                            processed_lines.extend(table_lines)
                    else:
                        # No separator found, not a table
                        processed_lines.append(line)
                        i += 1
                else:
                    # Not a table line, add as-is
                    processed_lines.append(line)
                    i += 1
        
        html = '\n'.join(processed_lines)
        
        # Headers
        html = re.sub(r'^### (.*?)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.*?)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.*?)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        

        

        # Bold
        html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)
        
        # Italic
        html = re.sub(r'\*(.*?)\*', r'<em>\1</em>', html)
        
        # Code blocks
        html = re.sub(r'```(.*?)```', r'<pre><code>\1</code></pre>', html, flags=re.DOTALL)
        
        # Inline code
        html = re.sub(r'`(.*?)`', r'<code>\1</code>', html)
        
        # Lists
        html = re.sub(r'^\s*[-*]\s+(.*?)$', r'<li>\1</li>', html, flags=re.MULTILINE)
        html = re.sub(r'^\s*\d+\.\s+(.*?)$', r'<li>\1</li>', html, flags=re.MULTILINE)
        
        # Wrap lists in ul/ol tags
        html = re.sub(r'(<li>.*?</li>)', r'<ul>\1</ul>', html, flags=re.DOTALL)
        
        # Links
        html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', html)
        
        # Line breaks (but not for tables, headers, lists)
        # Split by double newlines to preserve paragraph structure
        paragraphs = html.split('\n\n')
        processed_paragraphs = []
        
        for para in paragraphs:
            if para.strip():
                # Don't process if it's already HTML (tables, headers, etc.)
                if not re.search(r'<[^>]+>', para):
                    para = para.replace('\n', '<br>')
                    para = f'<p>{para}</p>'
                processed_paragraphs.append(para)
        
        html = '\n\n'.join(processed_paragraphs)
        
        return html
    
    def _convert_table_lines_to_html(self, table_lines):
        """Convert table lines to HTML table"""
        if len(table_lines) < 2:
            return '\n'.join(table_lines)
        
        # Parse header
        header_cells = [cell.strip() for cell in table_lines[0].split('|')[1:-1]]
        
        # Parse data rows
        data_rows = []
        for line in table_lines[1:]:
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            if len(cells) == len(header_cells):  # Ensure row has correct number of cells
                data_rows.append(cells)
        
        # Generate HTML table
        html_table = '<table>\n<thead>\n<tr>\n'
        for cell in header_cells:
            html_table += f'<th>{cell}</th>\n'
        html_table += '</tr>\n</thead>\n<tbody>\n'
        
        for row in data_rows:
            html_table += '<tr>\n'
            for cell in row:
                html_table += f'<td>{cell}</td>\n'
            html_table += '</tr>\n'
        
        html_table += '</tbody>\n</table>'
        return html_table
    
    def generate_pdf(self, question: str, answer: str, 
                    chart_data: Optional[Dict[str, Any]] = None,
                    lawfirm_data: Optional[Dict[str, Any]] = None) -> bytes:
        """Generate PDF from the provided data"""
        try:
            # Convert logo to base64 if available
            logo_base64 = None
            if lawfirm_data and lawfirm_data.get('logo_path'):
                try:
                    import base64
                    with open(lawfirm_data['logo_path'], 'rb') as logo_file:
                        logo_data = logo_file.read()
                        # Determine file extension to get MIME type
                        import os
                        file_ext = os.path.splitext(lawfirm_data['logo_path'])[1].lower()
                        mime_type = {
                            '.png': 'image/png',
                            '.jpg': 'image/jpeg',
                            '.jpeg': 'image/jpeg',
                            '.gif': 'image/gif',
                            '.bmp': 'image/bmp',
                            '.svg': 'image/svg+xml'
                        }.get(file_ext, 'image/png')
                        logo_base64 = f"data:{mime_type};base64,{base64.b64encode(logo_data).decode('utf-8')}"
                        logger.info(f"Successfully converted logo to base64: {lawfirm_data['logo_path']}")
                except Exception as e:
                    logger.warning(f"Failed to convert logo to base64: {str(e)}")
                    logo_base64 = None
            
            # Render chart if provided
            chart_image = None
            if chart_data:
                chart_image = self._render_chart(chart_data)
            
            # If no chart data provided, try to extract table data from answer and create chart
            if not chart_image:
                import re
                # Look for table pattern in the answer
                table_pattern = r'(\|.*\|[\r\n]+\|[\s\-|]+\|[\r\n]+(?:\|.*\|[\r\n]+)+)'
                table_match = re.search(table_pattern, answer, re.MULTILINE)
                if table_match:
                    table_data = table_match.group(1)
                    chart_config = self._create_chart_from_table_data(table_data)
                    if chart_config:
                        chart_image = self._render_chart(chart_config)
            
            # Convert markdown answer to HTML
            answer_html = self._convert_markdown_to_html(answer)
            
            # Use custom template if lawfirm has one, otherwise use default
            template_html = self.default_template
            if lawfirm_data and lawfirm_data.get('pdf_design'):
                template_html = lawfirm_data['pdf_design']
                logger.info(f"Using custom PDF template for lawfirm: {lawfirm_data.get('name', 'Unknown')}")
                logger.info(f"Custom template length: {len(template_html)} characters")
            else:
                logger.info("Using default PDF template")
                if lawfirm_data:
                    logger.info(f"Lawfirm {lawfirm_data.get('name', 'Unknown')} has no custom PDF design")
                else:
                    logger.info("No lawfirm data provided")
            
            # Render template
            template = Template(template_html)
            html_content = template.render(
                question=question,
                answer_html=answer_html,
                chart_image=chart_image,
                lawfirm_data=lawfirm_data,
                logo_base64=logo_base64
            )
            
            # Generate PDF
            html_doc = HTML(string=html_content)
            css = CSS(string='', font_config=self.font_config)
            
            pdf_bytes = html_doc.write_pdf(
                stylesheets=[css],
                font_config=self.font_config
            )
            
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"Error generating PDF: {str(e)}")
            raise Exception(f"Failed to generate PDF: {str(e)}") 