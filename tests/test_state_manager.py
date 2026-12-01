"""Unit tests for session state management, manual CRUD, and category transitions."""

import streamlit as st
from src.state_manager import (
    init_session_state,
    add_case,
    get_case,
    clear_all_cases,
    add_finding,
    update_finding,
    delete_finding,
    get_cases_with_category,
    get_no_findings_cases,
    check_duplicate_filenames,
)


def _reset():
    st.session_state.clear()
    init_session_state()


def test_manual_add_moves_no_findings_to_category():
    _reset()
    cid = add_case("patient_01.jpg", b"fake")
    assert len(get_no_findings_cases()) == 1
    assert len(get_cases_with_category("RCT")) == 0

    fid = add_finding(cid, category="RCT", tooth_fdi="36", adequacy="Adequate", source="Manual")
    assert fid is not None
    assert len(get_no_findings_cases()) == 0
    assert len(get_cases_with_category("RCT")) == 1

    delete_finding(cid, fid)
    assert len(get_no_findings_cases()) == 1
    assert len(get_cases_with_category("RCT")) == 0


def test_update_ai_finding_promotes_source_to_modified():
    _reset()
    cid = add_case("patient_02.jpg", b"fake")
    fid = add_finding(cid, category="Coronal Restoration", tooth_fdi="16", adequacy="Adequate", source="AI", confidence=0.85)
    update_finding(cid, fid, adequacy="Inadequate")
    case = get_case(cid)
    assert case.findings[0].adequacy == "Inadequate"
    assert case.findings[0].source == "AI (Modified)"


def test_lesion_enforces_na_adequacy():
    _reset()
    cid = add_case("patient_03.jpg", b"fake")
    fid = add_finding(cid, category="Lesion", tooth_fdi="46", adequacy="Inadequate", source="Manual")
    case = get_case(cid)
    assert case.findings[0].adequacy == "N/A"


def test_duplicate_filename_disambiguation():
    names = ["opg.jpg", "other.png", "opg.jpg", "opg.jpg"]
    assert check_duplicate_filenames(names) == ["opg.jpg", "other.png", "opg_(1).jpg", "opg_(2).jpg"]
