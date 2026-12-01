"""
Meditron — Model Loader.
Cached model loading for all 6 detection models:
  - YOLOv8 (ultralytics): teeth_detector, lesion_detector
  - RF-DETR Large (rfdetr): rct_detector, coronal_restoration, rct_adequacy, restoration_adequacy
Uses @st.cache_resource so models are loaded once per server session.
"""

import streamlit as st
import os
from typing import Optional


def _model_exists(path: str) -> bool:
    """Check if a model weight file exists."""
    return os.path.isfile(path)


@st.cache_resource
def load_model(model_path: str, framework: str = "yolo", num_classes: Optional[int] = None):
    """
    Load a detection model from the given path.
    Supports 'yolo' (ultralytics.YOLO) and 'rfdetr_large' (rfdetr.RFDETRLarge).
    Returns the loaded model object, or None if the file is missing.
    """
    if not _model_exists(model_path):
        return None
    try:
        if framework == "rfdetr_large":
            from rfdetr import RFDETRLarge
            kwargs = {"pretrain_weights": model_path}
            if num_classes is not None:
                kwargs["num_classes"] = int(num_classes)
            return RFDETRLarge(**kwargs)
        else:
            from ultralytics import YOLO
            return YOLO(model_path)
    except Exception as e:
        st.warning(f"Failed to load model at `{model_path}` ({framework}): {e}")
        return None


@st.cache_resource
def load_all_models(config: dict) -> dict:
    """
    Load all 6 models specified in the config dict.
    Returns a dict of model_name -> loaded model (or None if unavailable).
    """
    models = {}
    model_names = [
        "teeth_detector",
        "rct_detector",
        "coronal_restoration",
        "lesion_detector",
        "rct_adequacy",
        "restoration_adequacy",
    ]
    for name in model_names:
        model_config = config.get("models", {}).get(name, {})
        path = model_config.get("path", f"models/{name}.pt")
        framework = model_config.get("framework", "yolo")
        num_classes = model_config.get("num_classes")
        models[name] = load_model(path, framework=framework, num_classes=num_classes)
    return models


def models_available(models: dict) -> bool:
    """Check if at least the core detection models are loaded."""
    core = ["teeth_detector", "rct_detector", "coronal_restoration", "lesion_detector"]
    return all(models.get(name) is not None for name in core)
