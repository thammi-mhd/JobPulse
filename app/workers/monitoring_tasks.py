import asyncio

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.company_monitor import CompanyMonitor
from app.models.job_source import JobSource
from app.repositories.job_repository import JobRepository
from app.services.monitoring_service import MonitoringService
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.monitoring_tasks.sync_source")
def sync_source(source_id: int) -> int:
    db = SessionLocal()
    try:
        return asyncio.run(
            MonitoringService().sync_source(JobRepository(db), source_id)
        )
    finally:
        db.close()


@celery_app.task(name="app.workers.monitoring_tasks.sync_active_sources")
def sync_active_sources() -> int:
    db = SessionLocal()
    try:
        source_ids = db.execute(
            select(JobSource.id)
            .join(
                CompanyMonitor,
                CompanyMonitor.company_id == JobSource.company_id,
            )
            .where(
                JobSource.is_active.is_(True),
                CompanyMonitor.is_active.is_(True),
            )
            .distinct()
        ).scalars().all()
        count = 0
        for source_id in source_ids:
            count += sync_source(source_id)
        return count
    finally:
        db.close()