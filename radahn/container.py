"""Composition root: ÚNICO lugar que conhece as implementações concretas e as liga.
Trocar SQLite, o coletor, o modelo ou as regras é mudar aqui (ou via settings)."""
from __future__ import annotations

from dataclasses import dataclass

from .application.rules import NewDeviceRule, UnknownDeviceTrafficRule, ZScoreRule
from .application.services import DetectionService, DeviceService, IngestionService, MaintenanceService
from .demo import DemoService
from .infrastructure.collectors import create_collector
from .infrastructure.sqlite.database import Database
from .infrastructure.sqlite.repositories import (SqliteDeviceRepository, SqliteEventRepository,
                                                 SqliteTrafficRepository)
from .logging_config import configure_logging
from .ml import create_model
from .settings import Settings


@dataclass
class Container:
    settings: Settings
    db: Database
    devices: SqliteDeviceRepository
    traffic: SqliteTrafficRepository
    events: SqliteEventRepository
    ingestion: IngestionService
    device_service: DeviceService
    detection: DetectionService
    maintenance: MaintenanceService
    demo: DemoService

    def create_collector(self, **kwargs):
        return create_collector(self.settings.collector, **kwargs)


def build_container(settings: Settings | None = None) -> Container:
    s = settings or Settings.from_env()
    configure_logging(s.log_level)
    db = Database(s.db_path)
    db.migrate()
    devices, traffic, events = SqliteDeviceRepository(db), SqliteTrafficRepository(db), SqliteEventRepository(db)
    ingestion = IngestionService(devices, traffic)
    rules = [ZScoreRule(s.detection), UnknownDeviceTrafficRule(s.detection), NewDeviceRule()]
    return Container(
        settings=s, db=db, devices=devices, traffic=traffic, events=events, ingestion=ingestion,
        device_service=DeviceService(devices),
        detection=DetectionService(devices, traffic, events, lambda: create_model(s.detection), rules, s),
        maintenance=MaintenanceService(traffic, s.retention_days),
        demo=DemoService(devices, traffic, ingestion, db.reset, s.interval_minutes))
