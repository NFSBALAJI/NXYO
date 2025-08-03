#!/usr/bin/env python3
"""
Script to create a sample lawfirm with PDF template in the database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("create_sample_lawfirm")

def create_sample_lawfirm():
    """Create a sample lawfirm with PDF template"""
    
    # Sample PDF template HTML
    sample_pdf_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{{ lawfirm_name }} - Legal Analysis</title>
        <style>
            @page {
                size: A4;
                margin: 1in;
                @top-center {
                    content: "{{ lawfirm_name }}";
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
                font-family: 'Times New Roman', serif;
                line-height: 1.6;
                color: #333;
                margin: 0;
                padding: 20px;
            }
            
            .header {
                text-align: center;
                margin-bottom: 30px;
                border-bottom: 3px solid #2c3e50;
                padding-bottom: 20px;
            }
            
            .logo {
                max-height: 80px;
                max-width: 250px;
                margin-bottom: 15px;
            }
            
            .lawfirm-name {
                font-size: 28px;
                font-weight: bold;
                color: #2c3e50;
                margin: 10px 0;
                font-family: 'Georgia', serif;
            }
            
            .subtitle {
                font-size: 16px;
                color: #7f8c8d;
                font-style: italic;
            }
            
            .question-section {
                margin-bottom: 30px;
                background-color: #ecf0f1;
                padding: 25px;
                border-radius: 10px;
                border-left: 5px solid #3498db;
            }
            
            .question-title {
                font-size: 20px;
                font-weight: bold;
                color: #2c3e50;
                margin-bottom: 15px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            .question-text {
                font-size: 16px;
                color: #34495e;
                line-height: 1.8;
            }
            
            .answer-section {
                margin-bottom: 30px;
            }
            
            .answer-title {
                font-size: 20px;
                font-weight: bold;
                color: #2c3e50;
                margin-bottom: 20px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            .answer-content {
                font-size: 14px;
                line-height: 1.8;
                text-align: justify;
            }
            
            .chart-container {
                text-align: center;
                margin: 30px 0;
                page-break-inside: avoid;
                background-color: #f8f9fa;
                padding: 20px;
                border-radius: 8px;
            }
            
            .chart-image {
                max-width: 100%;
                height: auto;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            }
            
            .footer {
                margin-top: 50px;
                text-align: center;
                font-size: 12px;
                color: #7f8c8d;
                border-top: 2px solid #ecf0f1;
                padding-top: 20px;
            }
            
            .footer-logo {
                max-height: 40px;
                margin-bottom: 10px;
            }
            
            /* Markdown styling */
            h1, h2, h3, h4, h5, h6 {
                color: #2c3e50;
                margin-top: 25px;
                margin-bottom: 15px;
                font-family: 'Georgia', serif;
            }
            
            h1 { font-size: 22px; }
            h2 { font-size: 20px; }
            h3 { font-size: 18px; }
            
            p {
                margin-bottom: 15px;
            }
            
            ul, ol {
                margin-bottom: 15px;
                padding-left: 25px;
            }
            
            li {
                margin-bottom: 8px;
            }
            
            code {
                background-color: #f1f2f6;
                padding: 3px 6px;
                border-radius: 4px;
                font-family: 'Courier New', monospace;
                font-size: 13px;
                border: 1px solid #dcdde1;
            }
            
            pre {
                background-color: #f1f2f6;
                padding: 20px;
                border-radius: 8px;
                overflow-x: auto;
                margin: 20px 0;
                border: 1px solid #dcdde1;
            }
            
            pre code {
                background-color: transparent;
                padding: 0;
                border: none;
            }
            
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
                page-break-inside: avoid;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            
            th, td {
                border: 1px solid #bdc3c7;
                padding: 12px 15px;
                text-align: left;
            }
            
            th {
                background-color: #34495e;
                color: white;
                font-weight: bold;
                text-transform: uppercase;
                font-size: 13px;
                letter-spacing: 0.5px;
            }
            
            tr:nth-child(even) {
                background-color: #f8f9fa;
            }
            
            tr:hover {
                background-color: #ecf0f1;
            }
            
            blockquote {
                border-left: 4px solid #3498db;
                margin: 20px 0;
                padding-left: 20px;
                color: #7f8c8d;
                font-style: italic;
                background-color: #f8f9fa;
                padding: 15px;
                border-radius: 0 8px 8px 0;
            }
            
            .signature-section {
                margin-top: 40px;
                text-align: right;
                border-top: 1px solid #ecf0f1;
                padding-top: 20px;
            }
            
            .signature-line {
                border-top: 1px solid #2c3e50;
                width: 200px;
                margin: 10px 0;
                display: inline-block;
            }
        </style>
    </head>
    <body>
        <div class="header">
            {% if lawfirm_data and lawfirm_data.logo_path %}
            <img src="file://{{ lawfirm_data.logo_path }}" alt="Logo" class="logo">
            {% endif %}
            {% if lawfirm_data and lawfirm_data.name %}
            <div class="lawfirm-name">{{ lawfirm_data.name }}</div>
            {% else %}
            <div class="lawfirm-name">NyxO Legal Assistant</div>
            {% endif %}
            <div class="subtitle">Professional Legal Analysis & Insights</div>
        </div>
        
        <div class="question-section">
            <div class="question-title">Client Inquiry</div>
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
            <h3>Data Visualization</h3>
            <img src="data:image/png;base64,{{ chart_image }}" alt="Chart" class="chart-image">
        </div>
        {% endif %}
        
        <div class="signature-section">
            <div>Generated by NyxO Legal Assistant</div>
            <div class="signature-line"></div>
            <div style="font-size: 11px; color: #7f8c8d;">AI-Powered Legal Analysis Platform</div>
        </div>
        
        <div class="footer">
            {% if lawfirm_data and lawfirm_data.logo_path %}
            <img src="file://{{ lawfirm_data.logo_path }}" alt="Logo" class="footer-logo">
            {% endif %}
            <p><strong>{{ lawfirm_data.name if lawfirm_data and lawfirm_data.name else 'NyxO Legal Assistant' }}</strong></p>
            <p>This document was automatically generated based on AI analysis.</p>
            <p>For questions or concerns, please contact your legal representative.</p>
        </div>
    </body>
    </html>
    """
    
    db = SQLiteDB()
    try:
        db.connect()
        
        # Check if sample lawfirm already exists
        existing_lawfirms = db.get_all_lawfirms()
        for lawfirm in existing_lawfirms:
            if lawfirm['name'] == 'Sample Law Firm':
                logger.info("Sample law firm already exists")
                return
        
        # Create sample lawfirm without logo (admin can upload later via frontend)
        lawfirm_id = db.add_lawfirm(
            name="Sample Law Firm",
            logo_path=None,  # No logo initially, admin can upload via frontend
            custom_rules="Provide professional legal analysis with clear explanations.",
            memories="Focus on practical legal advice and actionable insights.",
            pdf_design=sample_pdf_template,
            schema="sample_schema"
        )
        
        logger.info(f"Sample law firm created successfully with ID: {lawfirm_id}")
        logger.info("Note: Logo can be uploaded via the admin frontend interface")
        
    except Exception as e:
        logger.error(f"Error creating sample law firm: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_lawfirm() 