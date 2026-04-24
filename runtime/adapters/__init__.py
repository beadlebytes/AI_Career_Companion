"""Model adapters — model-agnostic LLM call layer.

Each adapter implements the BaseAdapter contract from base.py.
Selection is driven by config/models.yaml; no skill imports an adapter directly.
"""
from .base import BaseAdapter, AdapterError, ModelCall, ModelResponse
from .factory import get_adapter

__all__ = ["BaseAdapter", "AdapterError", "ModelCall", "ModelResponse", "get_adapter"]
