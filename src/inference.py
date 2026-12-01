"""
Meditron — Inference Pipeline.
Orchestrates all 6 detection models (YOLOv8 + RF-DETR Large) to process an OPG image end-to-end:
teeth detection → finding detection → tooth-finding matching → adequacy.
"""

import io
from typing import List, Tuple
from PIL import Image

from src.schemas import FindingRecord, ToothDetection
from src.matching import match_finding_to_tooth, match_adequacy_to_finding, iou


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_adequacy_label(raw_label: str) -> str:
    """Normalize adequacy class names (e.g., 'inadequate_rct') to 'Adequate' or 'Inadequate'."""
    lower = str(raw_label).strip().lower()
    if "inadequate" in lower:
        return "Inadequate"
    if "adequate" in lower:
        return "Adequate"
    return "N/A"


def resolve_teeth_to_fdi(
    teeth_raw: list,
    class_map: dict,
    img_width: int,
    img_height: int,
) -> List[ToothDetection]:
    """
    Convert raw tooth detections into ToothDetection objects with FDI numbers (11-48).
    Supports both direct FDI labels ('11'-'48') and position labels ('position_1'-'position_8')
    resolved into quadrants using the dental arch midline and occlusal plane.
    """
    if not teeth_raw:
        return []

    parsed = []
    centers_x = []
    centers_y = []
    pos1_x = []

    for cls_id, conf, bbox in teeth_raw:
        raw_label = str(class_map.get(str(cls_id), class_map.get(cls_id, "Unassigned")))
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        centers_x.append(cx)
        centers_y.append(cy)
        if raw_label.startswith("position_"):
            pos_num = raw_label.split("_", 1)[1]
            if pos_num == "1":
                pos1_x.append(cx)
        parsed.append((raw_label, conf, bbox, cx, cy))

    # Estimate occlusal plane (mid_y) and dental midline (mid_x)
    if len(centers_y) >= 4:
        mid_y = (min(centers_y) + max(centers_y)) / 2.0
        upper_y = [y for y in centers_y if y < mid_y]
        lower_y = [y for y in centers_y if y >= mid_y]
        if upper_y and lower_y:
            mid_y = (sum(upper_y) / len(upper_y) + sum(lower_y) / len(lower_y)) / 2.0
    else:
        mid_y = img_height / 2.0

    if pos1_x:
        mid_x = sum(pos1_x) / len(pos1_x)
    elif len(centers_x) >= 4:
        mid_x = (min(centers_x) + max(centers_x)) / 2.0
    else:
        mid_x = img_width / 2.0

    detected_teeth: List[ToothDetection] = []
    for raw_label, conf, bbox, cx, cy in parsed:
        if raw_label.startswith("position_"):
            pos_num = raw_label.split("_", 1)[1]
            if pos_num in {"1", "2", "3", "4", "5", "6", "7", "8"}:
                if cy < mid_y:
                    quadrant = "1" if cx < mid_x else "2"
                else:
                    quadrant = "4" if cx < mid_x else "3"
                fdi_label = f"{quadrant}{pos_num}"
            else:
                fdi_label = "Unassigned"
        else:
            fdi_label = raw_label

        detected_teeth.append(
            ToothDetection(tooth_fdi=fdi_label, bbox=bbox, confidence=conf)
        )
    return detected_teeth


def _run_detector(
    model,
    image_bytes: bytes,
    conf: float = 0.35,
    iou_nms: float = 0.45,
    framework: str = "yolo",
) -> list:
    """
    Run a YOLOv8 or RF-DETR detection model and return raw detections.
    Returns list of (class_id, confidence, (x1, y1, x2, y2)).
    """
    if model is None:
        return []

    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        detections = []

        if framework == "rfdetr_large":
            det = model.predict(img, threshold=conf)
            if det is None or len(det.xyxy) == 0:
                return []
            for cls_id, confidence, box in zip(det.class_id, det.confidence, det.xyxy):
                x1, y1, x2, y2 = box.tolist()
                detections.append(
                    (int(cls_id), float(confidence), (int(x1), int(y1), int(x2), int(y2)))
                )
        else:
            results = model.predict(img, conf=conf, iou=iou_nms, verbose=False)
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    detections.append(
                        (cls_id, confidence, (int(x1), int(y1), int(x2), int(y2)))
                    )
        return detections
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Full Inference Pipeline
# ---------------------------------------------------------------------------

def run_inference_pipeline(
    image_bytes: bytes,
    models: dict,
    config: dict,
) -> Tuple[List[FindingRecord], List[ToothDetection]]:
    """
    Run all 6 models on a single OPG image and return matched findings.

    Args:
        image_bytes: Raw bytes of the OPG image.
        models: Dict of model_name -> loaded model (or None).
        config: Full config dict from config.yaml.

    Returns:
        (findings, detected_teeth) — lists of FindingRecord and ToothDetection.
    """
    model_configs = config.get("models", {})
    match_config = config.get("matching", {})

    # --- Step 1: Detect all teeth ---
    img_w, img_h = Image.open(io.BytesIO(image_bytes)).size
    teeth_cfg = model_configs.get("teeth_detector", {})
    teeth_raw = _run_detector(
        models.get("teeth_detector"),
        image_bytes,
        conf=teeth_cfg.get("confidence", 0.40),
        iou_nms=teeth_cfg.get("iou_nms", 0.45),
        framework=teeth_cfg.get("framework", "yolo"),
    )
    teeth_class_map = teeth_cfg.get("class_map", {})
    detected_teeth = resolve_teeth_to_fdi(teeth_raw, teeth_class_map, img_w, img_h)

    findings: List[FindingRecord] = []

    # --- Step 2: Detect RCT ---
    rct_cfg = model_configs.get("rct_detector", {})
    rct_raw = _run_detector(
        models.get("rct_detector"),
        image_bytes,
        conf=rct_cfg.get("confidence", 0.35),
        iou_nms=rct_cfg.get("iou_nms", 0.45),
        framework=rct_cfg.get("framework", "rfdetr_large"),
    )
    for cls_id, conf, bbox in rct_raw:
        tooth_fdi = match_finding_to_tooth(
            bbox, detected_teeth, category="RCT",
            iof_threshold=match_config.get("iof_threshold", 0.30),
            iou_threshold=match_config.get("iou_threshold", 0.20),
        ) or "Unassigned"
        findings.append(FindingRecord(
            category="RCT",
            tooth_fdi=tooth_fdi,
            adequacy="N/A",
            source="AI",
            confidence=conf,
            bbox=bbox,
        ))

    # --- Step 3: Detect Coronal Restoration ---
    cr_cfg = model_configs.get("coronal_restoration", {})
    cr_raw = _run_detector(
        models.get("coronal_restoration"),
        image_bytes,
        conf=cr_cfg.get("confidence", 0.35),
        iou_nms=cr_cfg.get("iou_nms", 0.45),
        framework=cr_cfg.get("framework", "rfdetr_large"),
    )
    for cls_id, conf, bbox in cr_raw:
        tooth_fdi = match_finding_to_tooth(
            bbox, detected_teeth, category="Coronal Restoration",
            iof_threshold=match_config.get("iof_threshold", 0.30),
            iou_threshold=match_config.get("iou_threshold", 0.20),
        ) or "Unassigned"
        findings.append(FindingRecord(
            category="Coronal Restoration",
            tooth_fdi=tooth_fdi,
            adequacy="N/A",
            source="AI",
            confidence=conf,
            bbox=bbox,
        ))

    # --- Step 4: Detect Lesion ---
    lesion_cfg = model_configs.get("lesion_detector", {})
    lesion_raw = _run_detector(
        models.get("lesion_detector"),
        image_bytes,
        conf=lesion_cfg.get("confidence", 0.30),
        iou_nms=lesion_cfg.get("iou_nms", 0.45),
        framework=lesion_cfg.get("framework", "yolo"),
    )
    for cls_id, conf, bbox in lesion_raw:
        tooth_fdi = match_finding_to_tooth(
            bbox, detected_teeth, category="Lesion",
            iof_threshold=match_config.get("iof_threshold", 0.30),
            iou_threshold=match_config.get("iou_threshold", 0.20),
            apical_expansion_ratio=match_config.get("apical_expansion_ratio", 0.40),
        ) or "Unassigned"
        findings.append(FindingRecord(
            category="Lesion",
            tooth_fdi=tooth_fdi,
            adequacy="N/A",
            source="AI",
            confidence=conf,
            bbox=bbox,
        ))

    # --- Step 5: RCT Adequacy ---
    rct_adeq_cfg = model_configs.get("rct_adequacy", {})
    rct_adeq_raw = _run_detector(
        models.get("rct_adequacy"),
        image_bytes,
        conf=rct_adeq_cfg.get("confidence", 0.35),
        iou_nms=rct_adeq_cfg.get("iou_nms", 0.45),
        framework=rct_adeq_cfg.get("framework", "rfdetr_large"),
    )
    rct_adeq_class_map = rct_adeq_cfg.get("class_map", {1: "adequate_rct", 2: "inadequate_rct"})
    _assign_best_adequacy(
        findings, rct_adeq_raw, rct_adeq_class_map,
        category="RCT", iou_threshold=match_config.get("iou_threshold", 0.20),
    )

    # --- Step 6: Coronal Restoration Adequacy ---
    rest_adeq_cfg = model_configs.get("restoration_adequacy", {})
    rest_adeq_raw = _run_detector(
        models.get("restoration_adequacy"),
        image_bytes,
        conf=rest_adeq_cfg.get("confidence", 0.35),
        iou_nms=rest_adeq_cfg.get("iou_nms", 0.45),
        framework=rest_adeq_cfg.get("framework", "rfdetr_large"),
    )
    rest_adeq_class_map = rest_adeq_cfg.get(
        "class_map", {1: "adequate_restoration", 2: "inadequate_restoration"}
    )
    _assign_best_adequacy(
        findings, rest_adeq_raw, rest_adeq_class_map,
        category="Coronal Restoration", iou_threshold=match_config.get("iou_threshold", 0.20),
    )

    return findings, detected_teeth


def _assign_best_adequacy(
    findings: List[FindingRecord],
    adequacy_raw: list,
    class_map: dict,
    category: str,
    iou_threshold: float = 0.20,
) -> None:
    """
    Assign the highest-scoring (IoU * confidence) adequacy prediction
    to each matching finding in the given category.
    """
    best_scores: dict[str, float] = {}
    for cls_id, conf, bbox in adequacy_raw:
        raw_label = class_map.get(str(cls_id), class_map.get(cls_id, ""))
        adequacy_label = _normalize_adequacy_label(raw_label)
        if adequacy_label == "N/A":
            continue

        matched_id = match_adequacy_to_finding(
            bbox, findings, category=category, iou_threshold=iou_threshold,
        )
        if not matched_id:
            continue

        target = next((f for f in findings if f.finding_id == matched_id), None)
        if target is None or target.bbox is None:
            continue

        score = iou(bbox, target.bbox) * conf
        if score > best_scores.get(matched_id, -1.0):
            best_scores[matched_id] = score
            target.adequacy = adequacy_label


def run_batch_sequential(
    images_bytes_list: List[bytes],
    config: dict,
    progress_callback=None,
) -> List[Tuple[List[FindingRecord], List[ToothDetection]]]:
    """
    Low-memory batch inference: loads ONE model at a time, runs it across all
    uploaded OPG images, and unloads it before loading the next model.
    Ideal for memory-constrained environments like Streamlit Community Cloud (1 GB RAM).
    """
    from src.model_loader import (
        load_model_uncached,
        unload_model,
        resolve_hf_repo_id,
    )

    if not images_bytes_list:
        return []

    model_configs = config.get("models", {})
    match_config = config.get("matching", {})
    hf_repo_id = resolve_hf_repo_id(config)

    n = len(images_bytes_list)
    img_sizes = [Image.open(io.BytesIO(b)).size for b in images_bytes_list]
    batch_teeth: List[List[ToothDetection]] = [[] for _ in range(n)]
    batch_findings: List[List[FindingRecord]] = [[] for _ in range(n)]

    stages = [
        ("teeth_detector", "Detecting FDI teeth"),
        ("rct_detector", "Detecting RCT"),
        ("coronal_restoration", "Detecting Coronal Restorations"),
        ("lesion_detector", "Detecting Lesions"),
        ("rct_adequacy", "Checking RCT Adequacy"),
        ("restoration_adequacy", "Checking Restoration Adequacy"),
    ]

    for stage_idx, (model_key, stage_label) in enumerate(stages, start=1):
        if progress_callback:
            progress_callback((stage_idx - 1) / len(stages), f"Step {stage_idx}/6: {stage_label}...")

        cfg = model_configs.get(model_key, {})
        framework = cfg.get("framework", "yolo")
        conf = cfg.get("confidence", 0.35)
        iou_nms = cfg.get("iou_nms", 0.45)
        path = cfg.get("path", f"models/{model_key}.pt")
        num_classes = cfg.get("num_classes")

        model = load_model_uncached(
            path,
            framework=framework,
            num_classes=num_classes,
            hf_repo_id=hf_repo_id,
        )
        try:
            for i, img_bytes in enumerate(images_bytes_list):
                raw = _run_detector(model, img_bytes, conf=conf, iou_nms=iou_nms, framework=framework)

                if model_key == "teeth_detector":
                    img_w, img_h = img_sizes[i]
                    batch_teeth[i] = resolve_teeth_to_fdi(raw, cfg.get("class_map", {}), img_w, img_h)

                elif model_key == "rct_detector":
                    for _, c, bbox in raw:
                        tooth_fdi = match_finding_to_tooth(
                            bbox, batch_teeth[i], category="RCT",
                            iof_threshold=match_config.get("iof_threshold", 0.30),
                            iou_threshold=match_config.get("iou_threshold", 0.20),
                        ) or "Unassigned"
                        batch_findings[i].append(FindingRecord(
                            category="RCT", tooth_fdi=tooth_fdi, adequacy="N/A",
                            source="AI", confidence=c, bbox=bbox,
                        ))

                elif model_key == "coronal_restoration":
                    for _, c, bbox in raw:
                        tooth_fdi = match_finding_to_tooth(
                            bbox, batch_teeth[i], category="Coronal Restoration",
                            iof_threshold=match_config.get("iof_threshold", 0.30),
                            iou_threshold=match_config.get("iou_threshold", 0.20),
                        ) or "Unassigned"
                        batch_findings[i].append(FindingRecord(
                            category="Coronal Restoration", tooth_fdi=tooth_fdi, adequacy="N/A",
                            source="AI", confidence=c, bbox=bbox,
                        ))

                elif model_key == "lesion_detector":
                    for _, c, bbox in raw:
                        tooth_fdi = match_finding_to_tooth(
                            bbox, batch_teeth[i], category="Lesion",
                            iof_threshold=match_config.get("iof_threshold", 0.30),
                            iou_threshold=match_config.get("iou_threshold", 0.20),
                            apical_expansion_ratio=match_config.get("apical_expansion_ratio", 0.40),
                        ) or "Unassigned"
                        batch_findings[i].append(FindingRecord(
                            category="Lesion", tooth_fdi=tooth_fdi, adequacy="N/A",
                            source="AI", confidence=c, bbox=bbox,
                        ))

                elif model_key == "rct_adequacy":
                    _assign_best_adequacy(
                        batch_findings[i], raw,
                        cfg.get("class_map", {1: "adequate_rct", 2: "inadequate_rct"}),
                        category="RCT", iou_threshold=match_config.get("iou_threshold", 0.20),
                    )

                elif model_key == "restoration_adequacy":
                    _assign_best_adequacy(
                        batch_findings[i], raw,
                        cfg.get("class_map", {1: "adequate_restoration", 2: "inadequate_restoration"}),
                        category="Coronal Restoration", iou_threshold=match_config.get("iou_threshold", 0.20),
                    )
        finally:
            unload_model(model)

    if progress_callback:
        progress_callback(1.0, "✅ Analysis complete!")

    return list(zip(batch_findings, batch_teeth))
