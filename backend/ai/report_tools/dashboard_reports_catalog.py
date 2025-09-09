from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Union
import json


class DashboardReportsCatalog:
    """
    Loader and accessor for dashboard reports defined in
    `json_data/dashboard_views_and_queries.json`.

    Provides convenience methods to fetch queries and fields by view name,
    list reports by dashboard, and access all report details.
    """

    def __init__(self, json_path: Optional[Union[str, Path]] = None) -> None:
        self._json_path: Path = self._resolve_json_path(json_path)
        self._dashboards: List[dict] = []
        self._dashboard_name_to_reports: Dict[str, List[dict]] = {}
        self._view_name_to_reports: Dict[str, List[dict]] = {}
        self._load()

    def _resolve_json_path(self, json_path: Optional[Union[str, Path]]) -> Path:
        if json_path is not None:
            return Path(json_path)

        # Try to resolve relative to this file by walking up to find json_data
        here = Path(__file__).resolve()
        candidates: List[Path] = []
        for parent in [
            here.parent,  # .../report_tools
            here.parent.parent,  # .../ai
            here.parent.parent.parent,  # .../backend
            here.parent.parent.parent.parent,  # .../nyxo-backend (repo root)
        ]:
            candidates.append(parent / "json_data" / "dashboard_views_and_queries.json")

        for candidate in candidates:
            if candidate.exists():
                return candidate

        # Fallback to repo-root style default (useful if working directory is repo root)
        fallback = Path("json_data/dashboard_views_and_queries.json").resolve()
        if fallback.exists():
            return fallback

        raise FileNotFoundError(
            "dashboard_views_and_queries.json not found. Provide json_path explicitly or place it under json_data/."
        )

    def _load(self) -> None:
        with open(self._json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        dashboards = data.get("dashboards", [])
        if not isinstance(dashboards, list):
            raise ValueError("Invalid dashboards JSON: 'dashboards' should be a list")

        self._dashboards = dashboards
        self._dashboard_name_to_reports.clear()
        self._view_name_to_reports.clear()

        for dashboard in dashboards:
            dashboard_name = str(dashboard.get("name", "")).strip()
            reports: List[dict] = dashboard.get("reports", []) or []
            enriched: List[dict] = []
            for report in reports:
                # Normalize and store an enriched copy including dashboard name
                view_name = str(report.get("view_name", "")).strip()
                enriched_report = {
                    "dashboard": dashboard_name,
                    "name": report.get("name", ""),
                    "view_name": view_name,
                    "query": report.get("query", ""),
                    "fields": report.get("fields", ""),
                    "report_descriptions": report.get("report_descriptions", ""),
                }
                enriched.append(enriched_report)

                if view_name:
                    key = view_name.lower()
                    if key not in self._view_name_to_reports:
                        self._view_name_to_reports[key] = []
                    self._view_name_to_reports[key].append(enriched_report)

            self._dashboard_name_to_reports[dashboard_name] = enriched

    def get_report_query_by_view_name(self, view_name: str) -> Optional[str]:
        """
        Return the SQL query for a report by its view name.

        Args:
            view_name: Report view name (e.g., 'EZX_LAW_AR_AGING')

        Returns:
            The report query string if found, otherwise None.
        """
        key = str(view_name or "").strip().lower()
        if not key:
            return None
        reports = self._view_name_to_reports.get(key)
        if not reports:
            return None
        return str(reports[0].get("query", "")) or None

    def get_available_fields_by_view_name(self, view_name: str) -> Optional[str]:
        """
        Return the available fields string for a report by its view name.

        Args:
            view_name: Report view name

        Returns:
            The raw fields string as stored in JSON, or None if not found.
        """
        key = str(view_name or "").strip().lower()
        if not key:
            return None
        reports = self._view_name_to_reports.get(key)
        if not reports:
            return None
        fields = reports[0].get("fields", "")
        return str(fields) if fields is not None else None

    def get_reports_in_dashboard(self, dashboard_name: str) -> List[dict]:
        """
        Return all reports for a given dashboard.

        Args:
            dashboard_name: Dashboard name as defined in JSON (sheet name)

        Returns:
            List of report dictionaries. Each item includes:
            dashboard, name, view_name, query, fields, report_descriptions
        """
        name = str(dashboard_name or "").strip()
        return list(self._dashboard_name_to_reports.get(name, []))

    def get_all_report_details(self) -> List[dict]:
        """
        Return a flattened list of all report details across all dashboards.

        Returns:
            List of report dictionaries. Each item includes:
            dashboard, name, view_name, query, fields, report_descriptions
        """
        all_reports: List[dict] = []
        for reports in self._dashboard_name_to_reports.values():
            all_reports.extend(reports)
        return all_reports

    def get_view_name_by_report_name(self, report_name: str) -> Optional[str]:
        """
        Return the view name for a given report name.
        """
        for reports in self._dashboard_name_to_reports.values():
            for report in reports:
                if report.get("name") == report_name:
                    return report.get("view_name")
        return None
    def get_available_fields_by_report_name(self, report_name: str) -> Optional[str]:
        """
        Return the available fields for a given report name.
        """
        for reports in self._dashboard_name_to_reports.values():
            for report in reports:
                if report.get("name") == report_name:
                    return report.get("fields")
        return None
    def get_report_query_by_report_name(self, report_name: str) -> Optional[str]:
        """
        Return the query for a given report name.
        """
        for reports in self._dashboard_name_to_reports.values():
            for report in reports:
                if report.get("name") == report_name:
                    return report.get("query")
        return None
        

    @property
    def json_path(self) -> Path:
        return self._json_path


