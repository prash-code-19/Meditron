"""
Meditron — Model Loader.
Supports both:
  1. Local weights in `models/*.pt`
  2. Automatic download from Hugging Face Model Hub when local weights are absent
  3. Cached loading (@st.cache_resource) or uncached single-model loading for low-memory mode.
"""

import gc
import os
from typing import Optional
import streamlit as st


def _model_exists(path: str) -> bool:
    """Check if a model weight file exists locally."""
    return os.path.isfile(path)


def resolve_hf_repo_id(config: dict) -> str:
    """Resolve Hugging Face repo ID from Streamlit secrets, env var, or config.yaml."""
    try:
        secret_val = st.secrets.get("HF_REPO_ID", "")
        if secret_val:
            return str(secret_val).strip()
    except Exception:
        pass

    env_val = os.environ.get("HF_REPO_ID", "").strip()
    if env_val:
        return env_val

    return str(config.get("deployment", {}).get("hf_repo_id", "")).strip()


def resolve_hf_token() -> Optional[str]:
    """Resolve optional Hugging Face token (only needed for private repos)."""
    try:
        token = st.secrets.get("HF_TOKEN", "")
        if token:
            return str(token).strip()
    except Exception:
        pass
    token = os.environ.get("HF_TOKEN", "").strip()
    return token or None


def ensure_model_file(model_path: str, hf_repo_id: str = "") -> Optional[str]:
    """
    Ensure `model_path` exists locally. If missing and `hf_repo_id` is set,
    download it from Hugging Face Hub into `model_path`'s directory.
    Returns the local path if available, else None.
    """
    if _model_exists(model_path):
        return model_path

    if not hf_repo_id:
        return None

    try:
        from huggingface_hub import hf_hub_download

        filename = os.path.basename(model_path)
        local_dir = os.path.dirname(model_path) or "models"
        os.makedirs(local_dir, exist_ok=True)
        downloaded = hf_hub_download(
            repo_id=hf_repo_id,
            filename=filename,
            local_dir=local_dir,
            token=resolve_hf_token(),
        )
        return downloaded
    except Exception as e:
        st.warning(f"Failed to download `{os.path.basename(model_path)}` from `{hf_repo_id}`: {e}")
        return None


def load_model_uncached(
    model_path: str,
    framework: str = "yolo",
    num_classes: Optional[int] = None,
    hf_repo_id: str = "",
):
    """
    Load a single detection model without Streamlit caching (for low-memory sequential mode).
    Downloads from Hugging Face Hub if not present locally.
    """
    resolved_path = ensure_model_file(model_path, hf_repo_id=hf_repo_id)
    if not resolved_path:
        return None

    try:
        if framework == "rfdetr_large":
            from rfdetr import RFDETRLarge
            kwargs = {"pretrain_weights": resolved_path}
            if num_classes is not None:
                kwargs["num_classes"] = int(num_classes)
            return RFDETRLarge(**kwargs)
        else:
            from ultralytics import YOLO
            return YOLO(resolved_path)
    except Exception as e:
        st.warning(f"Failed to load model at `{resolved_path}` ({framework}): {e}")
        return None


def unload_model(model) -> None:
    """Release a loaded model from memory."""
    del model
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


@st.cache_resource
def load_model(
    model_path: str,
    framework: str = "yolo",
    num_classes: Optional[int] = None,
    hf_repo_id: str = "",
):
    """Cached wrapper around `load_model_uncached`."""
    return load_model_uncached(
        model_path,
        framework=framework,
        num_classes=num_classes,
        hf_repo_id=hf_repo_id,
    )


@st.cache_resource
def load_all_models(config: dict) -> dict:
    """
    Load all 6 models specified in the config dict.
    Returns a dict of model_name -> loaded model (or None if unavailable).
    """
    models = {}
    hf_repo_id = resolve_hf_repo_id(config)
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
        models[name] = load_model(
            path, framework=framework, num_classes=num_classes, hf_repo_id=hf_repo_id
        )
    return models


def models_available(models: dict) -> bool:
    """Check if at least the core detection models are loaded."""
    core = ["teeth_detector", "rct_detector", "coronal_restoration", "lesion_detector"]
    return all(models.get(name) is not None for name in core)
