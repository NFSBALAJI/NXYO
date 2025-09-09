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

from .firm_outstanding import (
    get_firm_level_accounts_receivable_report,
    get_accounts_receivable_aging_report,
    get_outstanding_amount_by_clients_report,
    get_outstanding_amount_by_practice_area_report,
    get_accounts_receivable_aging_details_report
)

from .firm_performance import (
    get_firm_performance_key_kpis_report,
    get_firm_performance_as_of_date_report,
    get_firm_performance_last_week_to_date_report,
    get_firm_performance_month_to_date_report,
    get_firm_performance_ytd_productive_hours_by_user_report,
    get_firm_performance_by_activity_type_report,
    get_firm_performance_average_hours_spend_on_each_matter_report
)

from .partner_dashboard import (
    get_partner_dashboard_kpi_tiles_report,
    get_opened_pending_closed_matters_report,
    get_avg_rate_by_practice_area_partner_report,
    get_revenue_by_top_clients_report,
    get_employee_hours_matters_originated_by_partner_report,
    get_partner_accounts_receivable_aging_report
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
    
    # Individual report tools - Firm Outstanding
    'get_firm_level_accounts_receivable_report',
    'get_accounts_receivable_aging_report',
    'get_outstanding_amount_by_clients_report',
    'get_outstanding_amount_by_practice_area_report',
    'get_accounts_receivable_aging_details_report',
    
    # Individual report tools - Firm Performance
    'get_firm_performance_key_kpis_report',
    'get_firm_performance_as_of_date_report',
    'get_firm_performance_last_week_to_date_report',
    'get_firm_performance_month_to_date_report',
    'get_firm_performance_ytd_productive_hours_by_user_report',
    'get_firm_performance_by_activity_type_report',
    'get_firm_performance_average_hours_spend_on_each_matter_report',
    
    # Individual report tools - Partner Dashboard
    'get_partner_dashboard_kpi_tiles_report',
    'get_opened_pending_closed_matters_report',
    'get_avg_rate_by_practice_area_partner_report',
    'get_revenue_by_top_clients_report',
    'get_employee_hours_matters_originated_by_partner_report',
    'get_partner_accounts_receivable_aging_report',

]
