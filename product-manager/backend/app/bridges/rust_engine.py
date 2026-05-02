"""
Python-Rust 桥接层 - 用于调用高性能 Rust 数据处理引擎
"""
import importlib.util
import os
import sys
from pathlib import Path
from typing import Any, Optional

try:
    import data_engine

    RUST_ENGINE_AVAILABLE = True
except ImportError:
    RUST_ENGINE_AVAILABLE = False
    data_engine = None


class RustEngine:
    """Rust 高性能数据处理引擎的 Python 包装器"""

    def __init__(self):
        self._available = RUST_ENGINE_AVAILABLE
        self._engine: Optional[Any] = None

        if self._available and data_engine:
            self._engine = data_engine.AnalyticsEngine()

    @property
    def available(self) -> bool:
        return self._available

    def calculate_retention(
        self,
        events: list[dict],
        start_event: str,
        return_event: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """
        计算用户留存分析

        Args:
            events: 事件列表
            start_event: 起始事件名称
            return_event: 返回事件名称
            start_date: 开始日期 (RFC3339 格式)
            end_date: 结束日期 (RFC3339 格式)

        Returns:
            留存分析结果
        """
        if not self._available or data_engine is None:
            return self._fallback_retention(
                events, start_event, return_event, start_date, end_date
            )

        rust_events = [
            data_engine.Event(
                project_id=e.get("project_id", ""),
                session_id=e.get("session_id", ""),
                event_name=e.get("event_name", ""),
                event_type=e.get("event_type", "custom"),
                user_id=e.get("user_id"),
            )
            for e in events
        ]

        result = self._engine.calculate_retention(
            rust_events, start_event, return_event, start_date, end_date
        )

        return self._retention_result_to_dict(result)

    def calculate_funnel(
        self,
        events: list[dict],
        steps: list[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """
        计算漏斗分析

        Args:
            events: 事件列表
            steps: 漏斗步骤列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            漏斗分析结果
        """
        if not self._available or data_engine is None:
            return self._fallback_funnel(events, steps, start_date, end_date)

        rust_events = [
            data_engine.Event(
                project_id=e.get("project_id", ""),
                session_id=e.get("session_id", ""),
                event_name=e.get("event_name", ""),
                event_type=e.get("event_type", "custom"),
                user_id=e.get("user_id"),
            )
            for e in events
        ]

        result = self._engine.calculate_funnel(
            rust_events, steps, start_date, end_date
        )

        return self._funnel_result_to_dict(result)

    def process_event_batch(self, events: list[dict]) -> int:
        """
        批量处理事件（验证和去重）

        Args:
            events: 事件列表

        Returns:
            有效事件数量
        """
        if not self._available or data_engine is None:
            return self._fallback_process(events)

        return data_engine.process_event_batch(events)

    def _fallback_retention(
        self,
        events: list[dict],
        start_event: str,
        return_event: str,
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> dict:
        """Rust 引擎不可用时的 Python 回退实现"""
        from datetime import datetime, timedelta
        from collections import defaultdict

        user_first_event = {}
        user_return_events = defaultdict(list)

        for event in events:
            if event.get("event_name") == start_event:
                user_id = event.get("user_id") or event.get("session_id")
                ts = event.get("timestamp")
                if user_id and ts:
                    if user_id not in user_first_event or ts < user_first_event[user_id]:
                        user_first_event[user_id] = ts

            if event.get("event_name") == return_event:
                user_id = event.get("user_id") or event.get("session_id")
                ts = event.get("timestamp")
                if user_id and ts:
                    user_return_events[user_id].append(ts)

        cohorts = defaultdict(set)
        for user_id, first_ts in user_first_event.items():
            cohort_date = first_ts[:10]
            cohorts[cohort_date].add(user_id)

        cohort_data = []
        for cohort_date in sorted(cohorts.keys()):
            cohort_users = cohorts[cohort_date]
            cohort_size = len(cohort_users)

            retention_rates = [1.0]
            retention_counts = [cohort_size]

            for week in range(1, 12):
                returning = 0
                for user_id in cohort_users:
                    if user_id in user_return_events:
                        for return_ts in user_return_events[user_id]:
                            try:
                                first_dt = datetime.fromisoformat(first_ts.replace("Z", "+00:00"))
                                return_dt = datetime.fromisoformat(return_ts.replace("Z", "+00:00"))
                                days_diff = (return_dt - first_dt).days
                                week_start = week * 7
                                week_end = (week + 1) * 7
                                if week_start <= days_diff < week_end:
                                    returning += 1
                                    break
                            except (ValueError, TypeError):
                                continue

                retention_counts.append(returning)
                retention_rates.append(returning / cohort_size if cohort_size > 0 else 0.0)

            cohort_data.append({
                "cohort_date": cohort_date,
                "cohort_size": cohort_size,
                "retention_rates": retention_rates,
                "retention_counts": retention_counts,
            })

        return {
            "start_event": start_event,
            "return_event": return_event,
            "start_date": start_date or "",
            "end_date": end_date or "",
            "cohorts": cohort_data,
            "total_users": len(user_first_event),
        }

    def _fallback_funnel(
        self,
        events: list[dict],
        steps: list[str],
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> dict:
        """Rust 引擎不可用时的 Python 回退实现"""
        from collections import defaultdict

        user_events = defaultdict(list)
        step_set = set(steps)

        for event in events:
            event_name = event.get("event_name")
            if event_name in step_set:
                user_id = event.get("user_id") or f"anon:{event.get('session_id')}"
                ts = event.get("timestamp")
                if user_id and ts:
                    user_events[user_id].append((event_name, ts))

        for user_id in user_events:
            user_events[user_id].sort(key=lambda x: x[1])

        step_counts = [0] * len(steps)
        users_at_step = [set() for _ in range(len(steps))]

        for user_id, user_event_list in user_events.items():
            step_idx = 0
            first_step_time = None

            for event_name, event_time in user_event_list:
                if step_idx >= len(steps):
                    break

                if event_name == steps[step_idx]:
                    if step_idx == 0:
                        first_step_time = event_time

                    users_at_step[step_idx].add(user_id)
                    step_idx += 1

        for i in range(len(steps)):
            step_counts[i] = len(users_at_step[i])

        funnel_steps = []
        total_users = step_counts[0] if steps else 0

        for i, step in enumerate(steps):
            count = step_counts[i]
            conversion_from_start = count / total_users if total_users > 0 else 0.0
            if i == 0:
                conversion_from_previous = 1.0
                drop_off = 0.0
            else:
                conversion_from_previous = count / step_counts[i - 1] if step_counts[i - 1] > 0 else 0.0
                drop_off = 1.0 - conversion_from_previous

            funnel_steps.append({
                "step": i + 1,
                "event_name": step,
                "count": count,
                "conversion_from_start": conversion_from_start,
                "conversion_from_previous": conversion_from_previous,
                "drop_off": drop_off,
            })

        conversion_rate = 0.0
        if total_users > 0 and steps:
            conversion_rate = step_counts[-1] / total_users

        return {
            "steps": steps,
            "start_date": start_date or "",
            "end_date": end_date or "",
            "funnel_steps": funnel_steps,
            "total_users": total_users,
            "conversion_rate": conversion_rate,
        }

    def _fallback_process(self, events: list[dict]) -> int:
        """Rust 引擎不可用时的 Python 回退实现"""
        valid_count = 0
        seen_ids = set()

        for event in events:
            event_id = event.get("id")
            if event_id and event_id in seen_ids:
                continue
            if event_id:
                seen_ids.add(event_id)

            if (
                event.get("project_id")
                and event.get("session_id")
                and event.get("event_name")
            ):
                valid_count += 1

        return valid_count

    def _retention_result_to_dict(self, result) -> dict:
        """将 Rust 留存结果转换为 Python 字典"""
        if data_engine is None:
            return {}

        try:
            cohorts_list = []
            for cohort in result.cohorts:
                cohorts_list.append({
                    "cohort_date": cohort.cohort_date,
                    "cohort_size": cohort.cohort_size,
                    "retention_rates": list(cohort.retention_rates),
                    "retention_counts": list(cohort.retention_counts),
                })

            return {
                "start_event": result.start_event,
                "return_event": result.return_event,
                "start_date": result.start_date,
                "end_date": result.end_date,
                "cohorts": cohorts_list,
                "total_users": result.total_users,
            }
        except Exception:
            return {}

    def _funnel_result_to_dict(self, result) -> dict:
        """将 Rust 漏斗结果转换为 Python 字典"""
        if data_engine is None:
            return {}

        try:
            funnel_steps_list = []
            for step in result.funnel_steps:
                funnel_steps_list.append({
                    "step": step.step,
                    "event_name": step.event_name,
                    "count": step.count,
                    "conversion_from_start": step.conversion_from_start,
                    "conversion_from_previous": step.conversion_from_previous,
                    "drop_off": step.drop_off,
                })

            return {
                "steps": list(result.steps),
                "start_date": result.start_date,
                "end_date": result.end_date,
                "funnel_steps": funnel_steps_list,
                "total_users": result.total_users,
                "conversion_rate": result.conversion_rate,
            }
        except Exception:
            return {}


rust_engine = RustEngine()
