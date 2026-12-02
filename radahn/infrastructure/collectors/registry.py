"""Registry de coletores. Um coletor novo = uma classe com `collect(ts, **ctx) -> list[Sample]`
registrada com @register_collector("nome"); depois basta RADAHN_COLLECTOR=nome."""
from __future__ import annotations

from typing import Callable

_REGISTRY: dict[str, Callable] = {}


def register_collector(name: str):
    def deco(factory):
        _REGISTRY[name] = factory
        return factory
    return deco


def create_collector(name: str, **kwargs):
    try:
        return _REGISTRY[name](**kwargs)
    except KeyError:
        raise ValueError(f"Coletor desconhecido: {name!r}. Opções: {sorted(_REGISTRY)}") from None
