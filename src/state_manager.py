"""
Meditron — Streamlit session state management.
Handles initialization, CRUD operations for findings, and category filtering.
"""

import streamlit as st
from typing import List, Optional
from src.schemas import (
    ImageCase, FindingRecord, ToothDetection,
    CATEGORIES, ADEQUACY_CATEGORIES
)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------

def init_session_state():
    """Initialize all required session state variables."""
    defaults = {
        "cases": {},                  # dict[str, ImageCase] keyed by case_id
        "selected_case_id": None,     # str | None
        "view_mode": "gallery",       # "gallery" | "focused"
        "analysis_complete": False,   # Whether batch analysis has been run
        "page_index": {},             # dict[str, int] — pagination per category tab
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------------------------------------------------------------------------
# Case Management
# ---------------------------------------------------------------------------

def add_case(file_name: str, image_bytes: bytes) -> str:
    """Add a new image case to the session. Returns case_id."""
    case = ImageCase(file_name=file_name, image_bytes=image_bytes)
    st.session_state.cases[case.case_id] = case
    return case.case_id


def get_case(case_id: str) -> Optional[ImageCase]:
    """Retrieve a case by its ID."""
    return st.session_state.cases.get(case_id)


def get_all_cases() -> List[ImageCase]:
    """Return all uploaded cases as a list."""
    return list(st.session_state.cases.values())


def clear_all_cases():
    """Remove all cases from the session."""
    st.session_state.cases = {}
    st.session_state.selected_case_id = None
    st.session_state.analysis_complete = False


# ---------------------------------------------------------------------------
# Finding CRUD
# ---------------------------------------------------------------------------

def add_finding(case_id: str, category: str, tooth_fdi: str,
                adequacy: str = "N/A", notes: str = "",
                source: str = "Manual", confidence: Optional[float] = None,
                bbox=None) -> Optional[str]:
    """Add a finding to a case. Returns finding_id or None if case not found."""
    case = get_case(case_id)
    if case is None:
        return None

    # Enforce adequacy rules
    if category not in ADEQUACY_CATEGORIES:
        adequacy = "N/A"

    finding = FindingRecord(
        category=category,
        tooth_fdi=tooth_fdi,
        adequacy=adequacy,
        source=source,
        confidence=confidence,
        bbox=bbox,
        notes=notes,
    )
    case.findings.append(finding)
    return finding.finding_id


def update_finding(case_id: str, finding_id: str, **kwargs):
    """
    Update attributes of a finding. 
    If the source was 'AI' and a user-editable field changed, marks it 'AI (Modified)'.
    """
    case = get_case(case_id)
    if case is None:
        return

    for f in case.findings:
        if f.finding_id == finding_id:
            user_editable = {"tooth_fdi", "adequacy", "notes"}
            changed_user_field = False
            for key, value in kwargs.items():
                if hasattr(f, key):
                    if key in user_editable and getattr(f, key) != value:
                        changed_user_field = True
                    setattr(f, key, value)

            # Promote source to "AI (Modified)" if the finding was AI-detected
            if changed_user_field and f.source == "AI":
                f.source = "AI (Modified)"

            # Enforce adequacy rules
            if f.category not in ADEQUACY_CATEGORIES:
                f.adequacy = "N/A"
            break


def delete_finding(case_id: str, finding_id: str):
    """Remove a finding from a case."""
    case = get_case(case_id)
    if case is None:
        return
    case.findings = [f for f in case.findings if f.finding_id != finding_id]


# ---------------------------------------------------------------------------
# Case Metadata
# ---------------------------------------------------------------------------

def mark_reviewed(case_id: str):
    """Mark a case as reviewed."""
    case = get_case(case_id)
    if case:
        case.review_status = "Reviewed"


def mark_pending(case_id: str):
    """Mark a case as pending review."""
    case = get_case(case_id)
    if case:
        case.review_status = "Pending Review"


def update_clinician_notes(case_id: str, notes: str):
    """Update the clinician notes for a case."""
    case = get_case(case_id)
    if case:
        case.clinician_notes = notes


# ---------------------------------------------------------------------------
# Category Filtering
# ---------------------------------------------------------------------------

def get_cases_with_category(category: str) -> List[ImageCase]:
    """Get all cases that have at least one finding in the given category."""
    return [
        c for c in get_all_cases()
        if any(f.category == category for f in c.findings)
    ]


def get_no_findings_cases() -> List[ImageCase]:
    """Get all cases with zero findings across all categories."""
    return [c for c in get_all_cases() if not c.has_findings]


def get_reviewed_cases() -> List[ImageCase]:
    """Get all cases marked as reviewed."""
    return [c for c in get_all_cases() if c.review_status == "Reviewed"]


def get_pending_cases() -> List[ImageCase]:
    """Get all cases still pending review."""
    return [c for c in get_all_cases() if c.review_status == "Pending Review"]


# ---------------------------------------------------------------------------
# Batch Statistics
# ---------------------------------------------------------------------------

def get_batch_stats() -> dict:
    """Compute aggregate statistics for the current batch."""
    all_cases = get_all_cases()
    all_findings = [f for c in all_cases for f in c.findings]

    rct_findings = [f for f in all_findings if f.category == "RCT"]
    cr_findings = [f for f in all_findings if f.category == "Coronal Restoration"]
    lesion_findings = [f for f in all_findings if f.category == "Lesion"]

    return {
        "total_images": len(all_cases),
        "findings_detected": sum(1 for c in all_cases if c.has_findings),
        "no_findings": sum(1 for c in all_cases if not c.has_findings),
        "reviewed": sum(1 for c in all_cases if c.review_status == "Reviewed"),
        "pending": sum(1 for c in all_cases if c.review_status == "Pending Review"),
        "total_findings": len(all_findings),
        "rct_total": len(rct_findings),
        "rct_adequate": sum(1 for f in rct_findings if f.adequacy == "Adequate"),
        "rct_inadequate": sum(1 for f in rct_findings if f.adequacy == "Inadequate"),
        "cr_total": len(cr_findings),
        "cr_adequate": sum(1 for f in cr_findings if f.adequacy == "Adequate"),
        "cr_inadequate": sum(1 for f in cr_findings if f.adequacy == "Inadequate"),
        "lesion_total": len(lesion_findings),
        "source_ai": sum(1 for f in all_findings if f.source == "AI"),
        "source_modified": sum(1 for f in all_findings if f.source == "AI (Modified)"),
        "source_manual": sum(1 for f in all_findings if f.source == "Manual"),
    }


# ---------------------------------------------------------------------------
# Duplicate Filename Handling
# ---------------------------------------------------------------------------

def check_duplicate_filenames(file_names: List[str]) -> List[str]:
    """
    Disambiguate duplicate filenames in order, returning a 1-to-1 list
    of unique display filenames.
    """
    seen = {}
    disambiguated = []
    for name in file_names:
        if name in seen:
            seen[name] += 1
            base, ext = name.rsplit(".", 1) if "." in name else (name, "")
            disambiguated.append(f"{base}_({seen[name]}).{ext}" if ext else f"{base}_({seen[name]})")
        else:
            seen[name] = 0
            disambiguated.append(name)
    return disambiguated
