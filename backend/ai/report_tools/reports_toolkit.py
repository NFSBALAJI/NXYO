"""
Reports Toolkit
Provides a comprehensive toolkit for law firm reporting and analytics.
Exposes all available report tools with filtering capabilities.
"""

from typing import List
from langchain_core.tools import BaseTool, BaseToolkit, tool
from backend.ai.report_tools.operations import (
    get_billed_and_collected_by_matters_report,
    get_firm_overview_report,
    get_billed_vs_collected_by_user,
    get_attorney_utilization_rate_report,
    get_monthly_revenue_performance_by_practice_area,
    get_wip_matters_report,
    get_avg_case_value_by_practice_area,
    get_rolling_avg_total_monthly_expenses_report,
    get_employee_head_count_report,
    get_yoy_billed_and_collected_report
)

from backend.ai.report_tools.employee_dashboard import (
    get_employee_tiles_report,
    get_average_rate_by_practice_area_report,
    get_top_5_billed_clients_report,
    get_monthly_revenue_performance_report,
    get_employee_task_tracker_report
)

from backend.ai.report_tools.client_dashboard import (
    get_client_overview_report,
    get_billed_and_collection_by_matters_client_report,
    get_accounts_receivable_aging_client_report,
    get_hours_worked_by_employee_client_report
)

from backend.ai.report_tools.firm_outstanding import (
    get_firm_level_accounts_receivable_report,
    get_accounts_receivable_aging_report,
    get_outstanding_amount_by_clients_report,
    get_outstanding_amount_by_practice_area_report,
    get_accounts_receivable_aging_details_report
)

from backend.ai.report_tools.firm_performance import (
    get_firm_performance_employee_cost_report,
    get_firm_performance_key_kpis_report,
    get_firm_performance_as_of_date_report,
    get_firm_performance_last_week_to_date_report,
    get_firm_performance_month_to_date_report,
    get_firm_performance_ytd_productive_hours_by_user_report,
    get_firm_performance_by_activity_type_report,
    get_firm_performance_average_hours_spend_on_each_matter_report
)

from backend.ai.report_tools.partner_dashboard import (
    get_partner_dashboard_kpi_tiles_report,
    get_partners_opened_pending_closed_matters_report,
    get_avg_rate_by_practice_area_partner_report,
    get_revenue_by_top_clients_for_partner_report,
    get_employee_hours_matters_originated_by_partner_report,
    get_partner_accounts_receivable_aging_report
)

from backend.ai.report_tools.wip_trust_dashboard import (
    get_trust_overview_report,
    get_trust_shortfall_report,
    get_trust_aging_report
)

from backend.ai.report_tools.flat_fee_reports import (
    get_flat_fee_tile_report,
    get_flat_fee_allocation_report,
    get_flat_fee_profitability_report,
    get_percentage_allocation_of_flat_fees_report,
    get_flat_fee_profitability_across_matter_types_report,
    get_number_of_flat_fee_matters_closed_per_month_report,
    get_flat_fee_matter_type_analysis_report,
    get_flat_fee_matter_at_risk_report
)


@tool
def get_report_description(report_name: str) -> str:
    """
    Get the description of a specific report tool by its name.
    
    Args:
        report_name: The name of the report tool (e.g., 'get_firm_overview_report')
        
    Returns:
        The description of the report tool, or an error message if not found
    """
    # Create a temporary toolkit instance to get the tool
    print(f"DEBUG: GET REPORT DESCRIPTION TOOL : {report_name}")
    toolkit = ReportsToolkit()
    tool = toolkit.get_tool_by_name(report_name)
    
    if tool is None:
        return f"Report '{report_name}' not found. Available reports: {', '.join(toolkit.get_tool_names())}"
    
    return tool.description


class ReportsToolkit(BaseToolkit):
    """
    Comprehensive toolkit for law firm reporting and analytics.
    
    Provides access to all report tools with advanced filtering capabilities
    supporting nested AND/OR conditions for complex data analysis.
    """
    
    def __init__(self):
        """Initialize the reports toolkit with all available report tools."""
        self._tools = [
            # Operations Dashboard Tools
            get_firm_overview_report,
            get_billed_vs_collected_by_user,
            get_attorney_utilization_rate_report,
            get_monthly_revenue_performance_by_practice_area,
            get_wip_matters_report,
            get_avg_case_value_by_practice_area,
            get_rolling_avg_total_monthly_expenses_report,
            get_employee_head_count_report,
            get_yoy_billed_and_collected_report,
            get_billed_and_collected_by_matters_report,
            # Employee Dashboard Tools
            get_employee_tiles_report,
            get_average_rate_by_practice_area_report,
            get_top_5_billed_clients_report,
            get_monthly_revenue_performance_report,
            get_employee_task_tracker_report,
            
            # Client Dashboard Tools
            get_client_overview_report,
            get_billed_and_collection_by_matters_client_report,
            get_accounts_receivable_aging_client_report,
            get_hours_worked_by_employee_client_report,
            
            # Firm Outstanding Tools
            get_firm_level_accounts_receivable_report,
            get_accounts_receivable_aging_report,
            get_outstanding_amount_by_clients_report,
            get_outstanding_amount_by_practice_area_report,
            get_accounts_receivable_aging_details_report,
            
            # Firm Performance Tools
            get_firm_performance_key_kpis_report,
            get_firm_performance_as_of_date_report,
            get_firm_performance_last_week_to_date_report,
            get_firm_performance_month_to_date_report,
            get_firm_performance_ytd_productive_hours_by_user_report,
            get_firm_performance_by_activity_type_report,
            get_firm_performance_average_hours_spend_on_each_matter_report,
            get_firm_performance_employee_cost_report,
            # Partner Dashboard Tools
            get_partner_dashboard_kpi_tiles_report,
            get_partners_opened_pending_closed_matters_report,
            get_avg_rate_by_practice_area_partner_report,
            get_revenue_by_top_clients_for_partner_report,
            get_employee_hours_matters_originated_by_partner_report,
            get_partner_accounts_receivable_aging_report,
            
            # WIP & Trust Dashboard Tools
            get_trust_overview_report,
            get_trust_shortfall_report,
            get_trust_aging_report,
            
            # Flat Fee Reports Tools
            get_flat_fee_tile_report,
            get_flat_fee_allocation_report,
            get_flat_fee_profitability_report,
            get_percentage_allocation_of_flat_fees_report,
            get_flat_fee_profitability_across_matter_types_report,
            get_number_of_flat_fee_matters_closed_per_month_report,
            get_flat_fee_matter_type_analysis_report,
            get_flat_fee_matter_at_risk_report,
            
            # Utility Tools
            get_report_description
        ]
    
    def get_tools(self) -> List[BaseTool]:
        """
        Get all available report tools.
        
        Returns:
            List of all report tools with filtering capabilities
        """
        return self._tools
    
    def get_tool_names(self) -> List[str]:
        """
        Get names of all available report tools.
        
        Returns:
            List of tool names
        """
        return [tool.name for tool in self._tools]
    
    def get_tool_descriptions(self) -> dict:
        """
        Get descriptions of all available report tools.
        
        Returns:
            Dictionary mapping tool names to their descriptions
        """
        return {tool.name: tool.description for tool in self._tools}
    
    def get_tool_by_name(self, name: str) -> BaseTool:
        """
        Get a specific tool by name.
        
        Args:
            name: Name of the tool to retrieve
            
        Returns:
            The requested tool, or None if not found
        """
        for tool in self._tools:
            if tool.name == name:
                return tool
        return None


def create_reports_toolkit() -> ReportsToolkit:
    """
    Factory function to create a reports toolkit instance.
    
    Returns:
        ReportsToolkit instance with all available report tools
    """
    return ReportsToolkit()


# Pre-configured toolkit instance for easy import
reports_toolkit = create_reports_toolkit()


# Export commonly used items
__all__ = [
    'ReportsToolkit',
    'create_reports_toolkit',
    'reports_toolkit',
    'get_report_description'
]
