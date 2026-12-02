from . import simulated  # noqa: F401  (registra o coletor "simulated")
from .registry import create_collector, register_collector

__all__ = ["create_collector", "register_collector"]
