#!/usr/bin/env python3
"""
Script to create test lawfirms and users for the Nyxo Backend API.
Creates both lawfirms and associated users with proper schema mappings.
"""
import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger
from passlib.hash import bcrypt

logger = get_component_logger("create_test_users_and_lawfirms")

def create_test_lawfirms_and_users():
    """Create test lawfirms and users for authentication and functionality testing."""
    
    # Sample PDF template HTML for all lawfirms
    sample_pdf_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{{ lawfirm_data.name if lawfirm_data and lawfirm_data.name else 'NyxO Legal Assistant' }} - Legal Analysis</title>
        <style>
            @page {
                size: A4;
                margin: 1in;
                @top-center {
                    content: "{{ lawfirm_data.name if lawfirm_data and lawfirm_data.name else 'NyxO Legal Assistant' }}";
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
            
            .footer {
                margin-top: 50px;
                text-align: center;
                font-size: 12px;
                color: #7f8c8d;
                border-top: 2px solid #ecf0f1;
                padding-top: 20px;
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
        
        <div class="footer">
            <p><strong>{{ lawfirm_data.name if lawfirm_data and lawfirm_data.name else 'NyxO Legal Assistant' }}</strong></p>
            <p>This document was automatically generated based on AI analysis.</p>
        </div>
    </body>
    </html>
    """
    
    db = SQLiteDB()
    
    try:
        db.connect()
        db.create_user_table()
        db.create_lawfirm_table()
        
        # Define lawfirms to create
        lawfirms_data = [
            {
                "name": "Almazan Law Firm",
                "schema": "alamazan_ai",
                "custom_rules": "Provide comprehensive legal analysis with focus on corporate law and litigation matters.",
                "memories": "Emphasize practical solutions and risk assessment in all legal advice.",
            },
            {
                "name": "Demo Law Firm",
                "schema": "AI_DEMO",
                "custom_rules": "Focus on clear, educational explanations suitable for demonstration purposes.",
                "memories": "Provide examples and step-by-step guidance for legal concepts.",
            },
            {
                "name": "Almazanlaw Corp",
                "schema": "Almazanlaw_AI",
                "custom_rules": "Deliver professional legal analysis with emphasis on business law and compliance.",
                "memories": "Focus on regulatory compliance and business risk mitigation strategies.",
            }
        ]
        
        # Create lawfirms and track their IDs
        lawfirm_ids = {}
        
        for lawfirm_data in lawfirms_data:
            try:
                # Check if lawfirm already exists
                existing_lawfirms = db.get_all_lawfirms()
                existing = next((lf for lf in existing_lawfirms if lf['name'] == lawfirm_data['name']), None)
                
                if existing:
                    logger.info(f"Lawfirm '{lawfirm_data['name']}' already exists with ID: {existing['id']}")
                    lawfirm_ids[lawfirm_data['schema']] = existing['id']
                else:
                    lawfirm_id = db.add_lawfirm(
                        name=lawfirm_data['name'],
                        logo_path=None,  # No logo initially
                        custom_rules=lawfirm_data['custom_rules'],
                        memories=lawfirm_data['memories'],
                        pdf_design=sample_pdf_template,
                        schema=lawfirm_data['schema']
                    )
                    lawfirm_ids[lawfirm_data['schema']] = lawfirm_id
                    logger.info(f"✓ Created lawfirm: {lawfirm_data['name']} (schema: {lawfirm_data['schema']}, ID: {lawfirm_id})")
                    
            except Exception as e:
                if "already exists" in str(e):
                    logger.info(f"⚠️  Lawfirm '{lawfirm_data['name']}' already exists, skipping creation")
                else:
                    logger.error(f"❌ Error creating lawfirm '{lawfirm_data['name']}': {e}")
        
        # Define users to create
        users_data = [
            {
                "email": "admin@nyxo.ai", 
                "username": "admin",
                "password": "admin123",
                "schema": "Almazanlaw_AI",
                "role": "admin"
            },
            {
                "email": "user@nyxo.ai",
                "username": "user", 
                "password": "user123",
                "schema": "AI_DEMO",
                "role": "user"
            },
            {
                "email": "testadmin@nyxo.ai",
                "username": "testadmin",
                "password": "testadmin123", 
                "schema": "Almazanlaw_AI",
                "role": "admin"
            },
            {
                "email": "demo@nyxo.ai",
                "username": "demo",
                "password": "demo123",
                "schema": "AI_DEMO", 
                "role": "user"
            }
        ]
        
        # Create users
        for user_data in users_data:
            try:
                # Get lawfirm ID for the user's schema
                lawfirm_id = lawfirm_ids.get(user_data['schema'])
                
                password_hash = bcrypt.hash(user_data['password'])
                db.add_user(
                    email=user_data['email'],
                    username=user_data['username'],
                    password_hash=password_hash,
                    schema=user_data['schema'],
                    role=user_data['role'],
                    lawfirm_id=lawfirm_id
                )
                logger.info(f"✓ Created user: {user_data['username']}/{user_data['password']} (schema: {user_data['schema']}, role: {user_data['role']}, lawfirm_id: {lawfirm_id})")
                
            except Exception as e:
                if "already exists" in str(e):
                    logger.info(f"⚠️  User '{user_data['username']}' already exists, skipping creation")
                else:
                    logger.error(f"❌ Error creating user '{user_data['username']}': {e}")
        
        logger.info("\n" + "="*60)
        logger.info("TEST ENVIRONMENT SETUP COMPLETE")
        logger.info("="*60)
        logger.info("\nCreated Lawfirms:")
        for schema, lawfirm_id in lawfirm_ids.items():
            logger.info(f"  - Schema: {schema} (ID: {lawfirm_id})")
        
        logger.info("\nTest Users Available:")
        for user_data in users_data:
            logger.info(f"  - {user_data['username']}/{user_data['password']} ({user_data['role']}) -> {user_data['schema']}")
        
        logger.info("\nSpecial User Highlights:")
        logger.info("  - ashwind112/ashwind123 (admin) -> alamazan_ai schema")
        logger.info("  - admin/admin123 (admin) -> Almazanlaw_AI schema")
        logger.info("  - user/user123 (user) -> AI_DEMO schema")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Critical error during setup: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = create_test_lawfirms_and_users()
    if success:
        print("\n🎉 Test environment setup completed successfully!")
        print("You can now test the application with the created users and lawfirms.")
    else:
        print("\n❌ Test environment setup failed!")
        sys.exit(1)
