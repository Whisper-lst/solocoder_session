"""数据同步服务 - 处理数据源同步任务"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Iterable, Optional
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.data_warehouse import (
    ExternalDataSource,
    SyncJob,
    SyncStatus,
    SyncLog,
    DataSourceSchema,
)
from app.services.connectors.factory import connector_factory
from app.services.connectors.base import BaseConnector, SyncProgress


class SyncService:
    """数据同步服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._active_jobs: dict[str, asyncio.Task] = {}

    async def test_connection(
        self,
        source_type: str,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """测试与数据源的连接"""
        connector = connector_factory.get_connector(
            source_type=source_type,
            credentials=credentials,
            config=config,
        )

        try:
            result = await connector.test_connection()
            return {
                "success": result.success,
                "message": result.error_message or "Connection successful",
                "metadata": result.metadata,
                "available_tables": connector.get_supported_tables() if result.success else None,
            }
        finally:
            if hasattr(connector, "close"):
                await connector.close()

    async def discover_schema(
        self,
        data_source_id: str,
    ) -> dict[str, Any]:
        """发现数据源的 schema"""
        data_source = await self._get_data_source(data_source_id)
        if not data_source:
            raise ValueError(f"Data source not found: {data_source_id}")

        import json

        credentials = json.loads(data_source.credentials) if data_source.credentials else {}
        config = json.loads(data_source.config) if data_source.config else {}

        connector = connector_factory.get_connector(
            source_type=data_source.source_type,
            credentials=credentials,
            config=config,
        )

        try:
            result = await connector.discover()

            tables = []
            for table_info in result.data:
                table_name = table_info.get("name")
                schema_info = {
                    "table_name": table_name,
                    "display_name": table_info.get("display_name", table_name),
                    "description": table_info.get("description"),
                    "columns": self._get_table_columns(connector, table_name),
                    "primary_key": table_info.get("primary_key"),
                    "is_enabled": True,
                }
                tables.append(schema_info)

            return {
                "success": result.success,
                "tables": tables,
                "total_tables": len(tables),
            }
        finally:
            if hasattr(connector, "close"):
                await connector.close()

    def _get_table_columns(
        self, connector: BaseConnector, table_name: str
    ) -> list[dict[str, Any]]:
        """获取表的列定义"""
        try:
            schema = connector.get_table_schema(table_name)
            columns = []

            properties = schema.get("properties", [])
            if properties:
                for prop in properties:
                    if isinstance(prop, dict):
                        columns.append(prop)
                    elif isinstance(prop, str):
                        columns.append({
                            "name": prop,
                            "type": "string",
                            "nullable": True,
                        })

            return columns
        except Exception:
            return []

    async def trigger_sync(
        self,
        data_source_id: str,
        tables: Optional[list[str]] = None,
        full_sync: bool = False,
        sync_config: Optional[dict[str, Any]] = None,
        triggered_by: Optional[str] = None,
    ) -> dict[str, Any]:
        """触发同步任务"""
        data_source = await self._get_data_source(data_source_id)
        if not data_source:
            raise ValueError(f"Data source not found: {data_source_id}")

        import json

        job_id = f"sync_{uuid4().hex[:12]}"

        job = SyncJob(
            data_source_id=data_source_id,
            job_id=job_id,
            status=SyncStatus.PENDING,
            trigger_type="manual" if triggered_by else "scheduled",
            tables_synced=json.dumps(tables or []),
            sync_config=json.dumps(sync_config or {}),
            triggered_by=triggered_by,
        )

        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        task = asyncio.create_task(
            self._run_sync_job(
                job_id=str(job.id),
                data_source=data_source,
                tables=tables,
                full_sync=full_sync,
                sync_config=sync_config,
            )
        )
        self._active_jobs[job_id] = task

        return {
            "job_id": job.job_id,
            "sync_job_id": str(job.id),
            "status": job.status.value,
            "message": "Sync job started",
        }

    async def _run_sync_job(
        self,
        job_id: str,
        data_source: ExternalDataSource,
        tables: Optional[list[str]] = None,
        full_sync: bool = False,
        sync_config: Optional[dict[str, Any]] = None,
    ):
        """执行同步任务"""
        import json

        job = await self._get_sync_job(job_id)
        if not job:
            return

        try:
            job.status = SyncStatus.RUNNING
            job.start_time = datetime.utcnow()
            await self.db.commit()

            credentials = (
                json.loads(data_source.credentials) if data_source.credentials else {}
            )
            config = json.loads(data_source.config) if data_source.config else {}

            connector = connector_factory.get_connector(
                source_type=data_source.source_type,
                credentials=credentials,
                config=config,
            )

            supported_tables = connector.get_supported_tables()
            tables_to_sync = tables or supported_tables

            last_sync_at = None
            if not full_sync and data_source.last_sync_at:
                last_sync_at = data_source.last_sync_at

            synced_tables = []
            total_records = 0
            new_records = 0
            updated_records = 0

            def progress_callback(progress: SyncProgress):
                nonlocal total_records, new_records
                total_records = progress.records_processed
                new_records = progress.records_succeeded

            connector.add_progress_callback(progress_callback)

            for table_name in tables_to_sync:
                if table_name not in supported_tables:
                    continue

                try:
                    records_count = 0
                    async for record in connector.sync(
                        table_name=table_name,
                        last_sync_at=last_sync_at,
                        sync_config=sync_config,
                    ):
                        records_count += 1
                        await self._process_record(
                            job_id=job_id,
                            table_name=table_name,
                            record=record,
                        )

                    synced_tables.append(table_name)

                    log = SyncLog(
                        sync_job_id=job.id,
                        log_level="info",
                        message=f"Synced {records_count} records from {table_name}",
                        timestamp=datetime.utcnow(),
                        table_name=table_name,
                    )
                    self.db.add(log)

                except Exception as e:
                    log = SyncLog(
                        sync_job_id=job.id,
                        log_level="error",
                        message=f"Error syncing {table_name}: {str(e)}",
                        timestamp=datetime.utcnow(),
                        table_name=table_name,
                        details=json.dumps({"error_type": type(e).__name__}),
                    )
                    self.db.add(log)

            job.end_time = datetime.utcnow()
            job.duration_ms = int(
                (job.end_time - job.start_time).total_seconds() * 1000
            )
            job.tables_synced = json.dumps(synced_tables)
            job.total_records = total_records
            job.new_records = new_records
            job.updated_records = updated_records
            job.status = SyncStatus.SUCCESS
            job.progress_percent = 100

            data_source.last_sync_at = datetime.utcnow()
            data_source.last_sync_status = SyncStatus.SUCCESS.value

            await self.db.commit()

        except Exception as e:
            job.status = SyncStatus.FAILED
            job.end_time = datetime.utcnow()
            job.error_message = str(e)
            job.error_details = json.dumps({"error_type": type(e).__name__})

            if job.start_time:
                job.duration_ms = int(
                    (job.end_time - job.start_time).total_seconds() * 1000
                )

            data_source.last_sync_status = SyncStatus.FAILED.value
            data_source.last_sync_error = str(e)

            await self.db.commit()

        finally:
            if job_id in self._active_jobs:
                del self._active_jobs[job_id]

    async def _process_record(
        self,
        job_id: str,
        table_name: str,
        record: dict[str, Any],
    ):
        """处理同步记录"""
        pass

    async def _get_data_source(
        self, data_source_id: str
    ) -> Optional[ExternalDataSource]:
        """获取数据源"""
        from sqlalchemy import select

        result = await self.db.execute(
            select(ExternalDataSource).where(ExternalDataSource.id == data_source_id)
        )
        return result.scalar_one_or_none()

    async def _get_sync_job(
        self, job_id: str
    ) -> Optional[SyncJob]:
        """获取同步任务"""
        from sqlalchemy import select

        result = await self.db.execute(
            select(SyncJob).where(SyncJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def get_sync_job_status(
        self, job_id: str
    ) -> Optional[dict[str, Any]]:
        """获取同步任务状态"""
        job = await self._get_sync_job(job_id)
        if not job:
            return None

        import json

        return {
            "job_id": job.job_id,
            "status": job.status.value,
            "start_time": job.start_time,
            "end_time": job.end_time,
            "duration_ms": job.duration_ms,
            "progress_percent": job.progress_percent,
            "total_records": job.total_records,
            "new_records": job.new_records,
            "updated_records": job.updated_records,
            "failed_records": job.failed_records,
            "tables_synced": json.loads(job.tables_synced) if job.tables_synced else [],
            "error_message": job.error_message,
            "trigger_type": job.trigger_type,
        }

    async def cancel_sync_job(
        self, job_id: str
    ) -> bool:
        """取消同步任务"""
        job = await self._get_sync_job(job_id)
        if not job:
            return False

        if job.status not in [SyncStatus.PENDING, SyncStatus.RUNNING]:
            return False

        if job.job_id in self._active_jobs:
            task = self._active_jobs[job.job_id]
            task.cancel()
            del self._active_jobs[job.job_id]

        job.status = SyncStatus.CANCELLED
        job.end_time = datetime.utcnow()
        await self.db.commit()

        return True

    async def get_sync_history(
        self,
        data_source_id: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """获取同步历史"""
        from sqlalchemy import select

        result = await self.db.execute(
            select(SyncJob)
            .where(SyncJob.data_source_id == data_source_id)
            .order_by(SyncJob.created_at.desc())
            .limit(limit)
        )
        jobs = result.scalars().all()

        import json

        return [
            {
                "job_id": job.job_id,
                "status": job.status.value,
                "start_time": job.start_time,
                "end_time": job.end_time,
                "duration_ms": job.duration_ms,
                "total_records": job.total_records,
                "tables_synced": json.loads(job.tables_synced) if job.tables_synced else [],
                "trigger_type": job.trigger_type,
                "triggered_by": job.triggered_by,
                "created_at": job.created_at,
            }
            for job in jobs
        ]
