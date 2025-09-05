"""
Report Tools Module
Provides comprehensive law firm reporting and analytics capabilities.
"""

from .reports_toolkit import (
    ReportsToolkit,
    create_reports_toolkit,
    reports_toolkit
)

from .operations import (
    get_firm_overview_report,
    get_billed_vs_collected_by_user,
    get_attorney_utilization_rate_report,
    get_monthly_revenue_performance_by_practice_area,
    get_wip_matters_report,
    get_avg_case_value_by_practice_area,
    get_rolling_avg_total_monthly_expenses_report,
    get_employee_head_count_report
)

from .employee_dashboard import (
    get_employee_tiles_report,
    get_average_rate_by_practice_area_report,
    get_top_5_billed_clients_report,
    get_monthly_revenue_performance_report,
    get_employee_task_tracker_report
)

from .dashboard_reports_catalog import DashboardReportsCatalog

__all__ = [
    # Toolkit classes and factory
    'ReportsToolkit',
    'create_reports_toolkit', 
    'reports_toolkit',
    'DashboardReportsCatalog',
    
    # Individual report tools - Operations Dashboard
    'get_firm_overview_report',
    'get_billed_vs_collected_by_user',
    'get_attorney_utilization_rate_report',
    'get_monthly_revenue_performance_by_practice_area',
    'get_wip_matters_report',
    'get_avg_case_value_by_practice_area',
    'get_rolling_avg_total_monthly_expenses_report',
    'get_employee_head_count_report',
    
    # Individual report tools - Employee Dashboard
    'get_employee_tiles_report',
    'get_average_rate_by_practice_area_report',
    'get_top_5_billed_clients_report',
    'get_monthly_revenue_performance_report',
    'get_employee_task_tracker_report',
    

]
