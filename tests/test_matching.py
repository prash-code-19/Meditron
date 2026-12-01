"""Unit tests for tooth-to-finding and adequacy spatial matching."""

from src.schemas import ToothDetection, FindingRecord
from src.matching import (
    iou,
    iof,
    expand_bbox_apically,
    match_finding_to_tooth,
    match_adequacy_to_finding,
)


def test_iou_and_iof_basic():
    a = (0, 0, 100, 100)
    b = (50, 0, 150, 100)
    assert round(iou(a, b), 4) == round(5000 / 15000, 4)
    assert round(iof((20, 20, 40, 40), a), 4) == 1.0


def test_match_rct_inside_tooth():
    teeth = [
        ToothDetection(tooth_fdi="36", bbox=(100, 200, 180, 320), confidence=0.9),
        ToothDetection(tooth_fdi="37", bbox=(190, 200, 270, 320), confidence=0.88),
    ]
    rct_bbox = (130, 220, 155, 310)
    assert match_finding_to_tooth(rct_bbox, teeth, category="RCT") == "36"


def test_expand_bbox_apically_maxillary_and_mandibular():
    max_box = expand_bbox_apically((100, 100, 150, 200), "16", expansion_ratio=0.4)
    assert max_box == (100, 60, 150, 200)

    mand_box = expand_bbox_apically((100, 300, 150, 400), "36", expansion_ratio=0.4)
    assert mand_box == (100, 300, 150, 440)


def test_match_periapical_lesion_beyond_apex():
    teeth = [ToothDetection(tooth_fdi="46", bbox=(100, 300, 160, 400), confidence=0.92)]
    # Lesion sits just below root apex (y=400..435)
    lesion_bbox = (110, 400, 150, 435)
    assert match_finding_to_tooth(lesion_bbox, teeth, category="Lesion") == "46"


def test_match_adequacy_to_finding():
    f1 = FindingRecord(finding_id="f1", category="RCT", tooth_fdi="36", bbox=(100, 200, 150, 300))
    f2 = FindingRecord(finding_id="f2", category="Coronal Restoration", tooth_fdi="36", bbox=(100, 200, 150, 240))
    adeq_bbox = (102, 202, 148, 298)
    assert match_adequacy_to_finding(adeq_bbox, [f1, f2], category="RCT") == "f1"


def test_resolve_position_to_fdi_all_quadrants():
    from src.inference import resolve_teeth_to_fdi

    class_map = {i: f"position_{i+1}" for i in range(8)}
    # 1000x500 OPG: Q1 top-left, Q2 top-right, Q4 bottom-left, Q3 bottom-right
    teeth_raw = [
        (0, 0.9, (450, 100, 490, 200)),  # pos 1, upper right -> 11
        (5, 0.9, (150, 100, 210, 200)),  # pos 6, upper right -> 16
        (0, 0.9, (510, 100, 550, 200)),  # pos 1, upper left  -> 21
        (5, 0.9, (790, 100, 850, 200)),  # pos 6, upper left  -> 26
        (0, 0.9, (510, 300, 550, 400)),  # pos 1, lower left  -> 31
        (5, 0.9, (790, 300, 850, 400)),  # pos 6, lower left  -> 36
        (0, 0.9, (450, 300, 490, 400)),  # pos 1, lower right -> 41
        (5, 0.9, (150, 300, 210, 400)),  # pos 6, lower right -> 46
    ]
    resolved = resolve_teeth_to_fdi(teeth_raw, class_map, img_width=1000, img_height=500)
    assert [t.tooth_fdi for t in resolved] == ["11", "16", "21", "26", "31", "36", "41", "46"]


def test_assign_best_adequacy_picks_highest_score_and_1_indexed_ids():
    from src.inference import _assign_best_adequacy

    f = FindingRecord(finding_id="f1", category="RCT", tooth_fdi="36", bbox=(100, 200, 150, 300))
    class_map = {1: "adequate_rct", 2: "inadequate_rct"}
    # Both class 1 (conf 0.40) and class 2 (conf 0.85) overlap the same RCT; class 2 must win
    adequacy_raw = [
        (2, 0.85, (100, 200, 150, 300)),
        (1, 0.40, (100, 200, 150, 300)),
    ]
    _assign_best_adequacy([f], adequacy_raw, class_map, category="RCT", iou_threshold=0.20)
    assert f.adequacy == "Inadequate"
