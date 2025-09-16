"""
utils.py - Utility functions for Nyxo Backend API
"""
from dotenv import load_dotenv
import os
import smtplib
from email.mime.text import MIMEText
from backend.logging.logging_config import get_component_logger
logger = get_component_logger("utils")

def convert_nodes_to_user_message(node_names):
    """Convert workflow node names to user-friendly progress messages."""
    if not node_names:
        return None
    node_mappings = {
        'choose_category': 'Nyxo is analyzing your question...',
        'choose_role_to_answer_query': 'Nyxo is preparing to answer...',
        'choose_query_type': 'Nyxo found the best approach',
        'database_node': 'Nyxo is searching the database...',
        'create_grpah_node': 'Nyxo is creating visualizations...',
        'create_graph_node': 'Nyxo is creating visualizations...',
        'final_answer_node_data_base': 'Nyxo is formulating the final answer...',
        'final_answer_node': 'Nyxo is formulating the final answer...',
        'validate_output_of_query': 'Nyxo is validating the results...',
        'further_questions_node': 'Nyxo is generating follow-up questions...',
        'create_planned_answer_node': 'Nyxo is analyzing and planning response...',
        'general_query_answer': 'Nyxo is researching your question...',
        'create_analysis_plan': 'Nyxo is creating analysis plan...',
        'parallel_step_executor': 'Nyxo is executing analysis steps...',
        'consolidate_analysis': 'Nyxo is consolidating analysis results...',
        'final_analysis_answer': 'Nyxo is preparing comprehensive analysis...',
        'explorer_node': 'Nyxo is exploring information...',
        'synthesizer_node': 'Nyxo is synthesizing findings...',
        'create_sections_node': 'Nyxo is creating report sections...',
        'report_based_answer_report_selection_node': '🤔 Nyxo is deciding which report to use...',
        'report_based_answer_report_selection_reflection_node': '🙄 Nyxo is validating on report selection Making sure correct reports are selecte...',
    }
    primary_node = node_names[0] if node_names else None
    return node_mappings.get(primary_node, 'Nyxo is processing your request...')

def send_email(to_email, subject, body):
    load_dotenv()
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.office365.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_USER_PASS = os.getenv('SMTP_USER_PASS', '')
    msg = MIMEText(body, 'html')
    msg['Subject'] = subject
    msg['From'] = SMTP_USER
    msg['To'] = to_email

    # Office 365 SMTP setup
    smtp = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
    smtp.ehlo()
    smtp.starttls()
    logger.info(f"logging in to SMTP server {SMTP_SERVER} as {SMTP_USER}")
    smtp.login(SMTP_USER, SMTP_USER_PASS)
    smtp.sendmail(msg['From'], [msg['To']], msg.as_string())
    smtp.quit()