"""Safe opt-in repair helpers for NoxForge (expanded in V22 Phase 5)."""

from __future__ import annotations

from typing import Any


def plan_repairs(doctor_report: dict[str, Any]) -> list[dict[str, Any]]:
    """Return structured safe repair candidates from a Doctor JSON report."""
    remediations = doctor_report.get("remediations", [])
    if not isinstance(remediations, list):
        return []
    return [item for item in remediations if isinstance(item, dict) and item.get("safeAutoFix")]
