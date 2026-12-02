"""Registry de modelos: escolha por nome (settings.detection.model)."""
from ..settings import DetectionSettings
from .linear_baseline import LinearBaseline, RidgeBaseline

MODEL_REGISTRY = {cls.name: cls for cls in (LinearBaseline, RidgeBaseline)}


def create_model(settings: DetectionSettings):
    try:
        return MODEL_REGISTRY[settings.model](settings)
    except KeyError:
        raise ValueError(f"Modelo desconhecido: {settings.model!r}. Opções: {sorted(MODEL_REGISTRY)}") from None
