from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from app.models.dashboard import Dashboard, Widget
from app.core.database import get_redis
from app.services.query_service import QueryService
from app.models.schemas import SQLQuery
import json
import logging

logger = logging.getLogger(__name__)

class DashboardService:
    """仪表盘服务类，负责仪表盘和组件的管理"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = get_redis()
        self.query_service = QueryService(db)
    
    async def create_dashboard(self, name: str, description: Optional[str] = None, 
                                layout: Optional[List[Dict]] = None, 
                                widgets: Optional[List[Dict]] = None,
                                is_default: int = 0) -> Dashboard:
        """创建仪表盘"""
        dashboard = Dashboard(
            name=name,
            description=description,
            layout=layout or [],
            widgets=widgets or [],
            is_default=is_default
        )
        
        self.db.add(dashboard)
        await self.db.commit()
        await self.db.refresh(dashboard)
        
        logger.info(f"创建仪表盘: {name} (ID: {dashboard.id})")
        return dashboard
    
    async def get_dashboard_by_id(self, dashboard_id: int) -> Optional[Dashboard]:
        """根据 ID 获取仪表盘"""
        result = await self.db.execute(
            select(Dashboard).where(Dashboard.id == dashboard_id)
        )
        return result.scalar_one_or_none()
    
    async def get_default_dashboard(self) -> Optional[Dashboard]:
        """获取默认仪表盘"""
        result = await self.db.execute(
            select(Dashboard).where(Dashboard.is_default == 1).limit(1)
        )
        return result.scalar_one_or_none()
    
    async def get_all_dashboards(self) -> List[Dashboard]:
        """获取所有仪表盘"""
        result = await self.db.execute(
            select(Dashboard).order_by(desc(Dashboard.created_at))
        )
        return result.scalars().all()
    
    async def update_dashboard(self, dashboard_id: int, 
                                name: Optional[str] = None,
                                description: Optional[str] = None,
                                layout: Optional[List[Dict]] = None,
                                widgets: Optional[List[Dict]] = None,
                                is_default: Optional[int] = None) -> Optional[Dashboard]:
        """更新仪表盘"""
        dashboard = await self.get_dashboard_by_id(dashboard_id)
        if not dashboard:
            return None
        
        if is_default == 1:
            await self._clear_default_dashboards()
        
        if name is not None:
            dashboard.name = name
        if description is not None:
            dashboard.description = description
        if layout is not None:
            dashboard.layout = layout
        if widgets is not None:
            dashboard.widgets = widgets
        if is_default is not None:
            dashboard.is_default = is_default
        
        dashboard.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(dashboard)
        
        logger.info(f"更新仪表盘: {dashboard.name} (ID: {dashboard_id})")
        return dashboard
    
    async def _clear_default_dashboards(self):
        """清除所有仪表盘的默认状态"""
        result = await self.db.execute(
            select(Dashboard).where(Dashboard.is_default == 1)
        )
        default_dashboards = result.scalars().all()
        
        for dashboard in default_dashboards:
            dashboard.is_default = 0
        
        await self.db.commit()
    
    async def delete_dashboard(self, dashboard_id: int) -> bool:
        """删除仪表盘"""
        dashboard = await self.get_dashboard_by_id(dashboard_id)
        if not dashboard:
            return False
        
        dashboard_name = dashboard.name
        
        await self.db.execute(
            Widget.__table__.delete().where(Widget.dashboard_id == dashboard_id)
        )
        
        await self.db.delete(dashboard)
        await self.db.commit()
        
        logger.info(f"删除仪表盘: {dashboard_name} (ID: {dashboard_id})")
        return True
    
    async def create_widget(self, dashboard_id: int, widget_type: str, title: str,
                             query: str, config: Optional[Dict] = None,
                             position: Optional[Dict] = None) -> Optional[Widget]:
        """创建组件"""
        dashboard = await self.get_dashboard_by_id(dashboard_id)
        if not dashboard:
            return None
        
        widget = Widget(
            dashboard_id=dashboard_id,
            type=widget_type,
            title=title,
            query=query,
            config=config or {},
            position=position or {}
        )
        
        self.db.add(widget)
        await self.db.commit()
        await self.db.refresh(widget)
        
        logger.info(f"创建组件: {title} (类型: {widget_type}, ID: {widget.id})")
        return widget
    
    async def get_widget_by_id(self, widget_id: int) -> Optional[Widget]:
        """根据 ID 获取组件"""
        result = await self.db.execute(
            select(Widget).where(Widget.id == widget_id)
        )
        return result.scalar_one_or_none()
    
    async def get_widgets_by_dashboard(self, dashboard_id: int) -> List[Widget]:
        """获取仪表盘的所有组件"""
        result = await self.db.execute(
            select(Widget).where(Widget.dashboard_id == dashboard_id)
            .order_by(Widget.id)
        )
        return result.scalars().all()
    
    async def update_widget(self, widget_id: int,
                             widget_type: Optional[str] = None,
                             title: Optional[str] = None,
                             query: Optional[str] = None,
                             config: Optional[Dict] = None,
                             position: Optional[Dict] = None) -> Optional[Widget]:
        """更新组件"""
        widget = await self.get_widget_by_id(widget_id)
        if not widget:
            return None
        
        if widget_type is not None:
            widget.type = widget_type
        if title is not None:
            widget.title = title
        if query is not None:
            widget.query = query
        if config is not None:
            widget.config = config
        if position is not None:
            widget.position = position
        
        widget.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(widget)
        
        logger.info(f"更新组件: {widget.title} (ID: {widget_id})")
        return widget
    
    async def delete_widget(self, widget_id: int) -> bool:
        """删除组件"""
        widget = await self.get_widget_by_id(widget_id)
        if not widget:
            return False
        
        widget_title = widget.title
        
        await self.db.delete(widget)
        await self.db.commit()
        
        logger.info(f"删除组件: {widget_title} (ID: {widget_id})")
        return True
    
    async def get_dashboard_data(self, dashboard_id: int) -> Optional[Dict[str, Any]]:
        """获取仪表盘完整数据（包含组件）"""
        dashboard = await self.get_dashboard_by_id(dashboard_id)
        if not dashboard:
            return None
        
        widgets = await self.get_widgets_by_dashboard(dashboard_id)
        
        return {
            "dashboard": dashboard.to_dict(),
            "widgets": [widget.to_dict() for widget in widgets]
        }
    
    async def execute_widget_query(self, widget_id: int) -> Optional[Dict[str, Any]]:
        """执行组件的查询并返回结果 - 真实实现"""
        widget = await self.get_widget_by_id(widget_id)
        if not widget:
            return None
        
        cache_key = f"widget:cache:{widget_id}"
        if self.redis:
            cached = await self.redis.get(cache_key)
            if cached:
                logger.debug(f"组件 {widget_id} 从缓存获取数据")
                return json.loads(cached)
        
        if not widget.query:
            logger.warning(f"组件 {widget_id} 没有配置查询")
            return {
                "widget_id": widget_id,
                "title": widget.title,
                "type": widget.type,
                "query": None,
                "config": widget.config,
                "data": self._generate_default_data(widget.type, widget.config)
            }
        
        try:
            logger.info(f"执行组件 {widget_id} 查询: {widget.query[:100]}...")
            
            sql_query = SQLQuery(
                query=widget.query,
                parameters={},
                limit=widget.config.get("limit", 1000),
                timeout=widget.config.get("timeout", 30)
            )
            
            query_result = await self.query_service.execute_query(sql_query)
            
            formatted_data = self._format_query_result(
                query_result, 
                widget.type, 
                widget.config
            )
            
            result = {
                "widget_id": widget_id,
                "title": widget.title,
                "type": widget.type,
                "query": widget.query,
                "config": widget.config,
                "data": formatted_data,
                "metadata": {
                    "execution_time": query_result.execution_time,
                    "row_count": query_result.row_count,
                    "columns": query_result.columns
                }
            }
            
            if self.redis:
                cache_ttl = widget.config.get("cache_ttl", 300)
                await self.redis.setex(cache_key, cache_ttl, json.dumps(result, default=str))
            
            logger.info(f"组件 {widget_id} 查询完成，返回 {query_result.row_count} 行数据")
            return result
            
        except Exception as e:
            logger.error(f"执行组件 {widget_id} 查询失败: {str(e)}", exc_info=True)
            return {
                "widget_id": widget_id,
                "title": widget.title,
                "type": widget.type,
                "query": widget.query,
                "config": widget.config,
                "data": self._generate_default_data(widget.type, widget.config),
                "error": str(e)
            }
    
    def _format_query_result(self, query_result, widget_type: str, config: Dict) -> Any:
        """根据组件类型格式化查询结果"""
        if not query_result.rows:
            return self._generate_default_data(widget_type, config)
        
        columns = query_result.columns
        rows = query_result.rows
        
        if widget_type == "line_chart":
            return self._format_line_chart(columns, rows, config)
        
        elif widget_type == "bar_chart":
            return self._format_bar_chart(columns, rows, config)
        
        elif widget_type == "pie_chart":
            return self._format_pie_chart(columns, rows, config)
        
        elif widget_type == "stat_card":
            return self._format_stat_card(columns, rows, config)
        
        elif widget_type == "table":
            return self._format_table(columns, rows, config)
        
        elif widget_type == "gauge":
            return self._format_gauge(columns, rows, config)
        
        else:
            return {
                "columns": columns,
                "rows": rows
            }
    
    def _format_line_chart(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为折线图数据"""
        if not rows or len(rows) == 0:
            return {"labels": [], "datasets": []}
        
        time_column = None
        value_columns = []
        
        for i, col in enumerate(columns):
            col_lower = col.lower()
            if 'time' in col_lower or 'date' in col_lower or 'timestamp' in col_lower:
                time_column = i
            elif col_lower != 'id':
                value_columns.append(i)
        
        if not value_columns:
            value_columns = [1] if len(columns) > 1 else [0]
        
        labels = []
        datasets = []
        
        for _ in value_columns:
            datasets.append({"label": "", "data": []})
        
        for row in rows:
            if time_column is not None and time_column < len(row):
                labels.append(str(row[time_column]))
            else:
                labels.append(f"#{len(labels) + 1}")
            
            for idx, col_idx in enumerate(value_columns):
                if col_idx < len(row):
                    value = row[col_idx]
                    try:
                        datasets[idx]["data"].append(float(value) if value is not None else 0)
                    except (ValueError, TypeError):
                        datasets[idx]["data"].append(0)
                    
                    if not datasets[idx]["label"]:
                        datasets[idx]["label"] = columns[col_idx]
        
        return {"labels": labels, "datasets": datasets}
    
    def _format_bar_chart(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为柱状图数据"""
        if not rows or len(rows) == 0:
            return {"labels": [], "data": []}
        
        label_column = 0
        value_column = 1 if len(columns) > 1 else 0
        
        labels = []
        data = []
        
        for row in rows:
            if label_column < len(row):
                labels.append(str(row[label_column]))
            if value_column < len(row):
                try:
                    data.append(float(row[value_column]) if row[value_column] is not None else 0)
                except (ValueError, TypeError):
                    data.append(0)
        
        return {"labels": labels, "data": data}
    
    def _format_pie_chart(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为饼图数据"""
        if not rows or len(rows) == 0:
            return {"labels": [], "data": []}
        
        label_column = 0
        value_column = 1 if len(columns) > 1 else 0
        
        labels = []
        data = []
        
        for row in rows:
            if label_column < len(row):
                labels.append(str(row[label_column]))
            if value_column < len(row):
                try:
                    data.append(float(row[value_column]) if row[value_column] is not None else 0)
                except (ValueError, TypeError):
                    data.append(0)
        
        return {"labels": labels, "data": data}
    
    def _format_stat_card(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为统计卡片数据"""
        if not rows or len(rows) == 0:
            return {
                "value": 0,
                "change": 0,
                "change_type": "increase"
            }
        
        first_row = rows[0]
        value = 0
        
        if len(first_row) > 0:
            try:
                value = float(first_row[0]) if first_row[0] is not None else 0
            except (ValueError, TypeError):
                value = 0
        
        change = 0
        change_type = "increase"
        
        if len(first_row) >= 2:
            try:
                change = float(first_row[1]) if first_row[1] is not None else 0
                change_type = "increase" if change >= 0 else "decrease"
            except (ValueError, TypeError):
                pass
        
        return {
            "value": int(value) if value == int(value) else value,
            "change": round(change, 2),
            "change_type": change_type
        }
    
    def _format_table(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为表格数据"""
        return {
            "columns": columns,
            "rows": rows
        }
    
    def _format_gauge(self, columns: List[str], rows: List[List], config: Dict) -> Dict:
        """格式化为仪表盘数据"""
        value = 0
        
        if rows and len(rows) > 0:
            first_row = rows[0]
            if len(first_row) > 0:
                try:
                    value = float(first_row[0]) if first_row[0] is not None else 0
                except (ValueError, TypeError):
                    value = 0
        
        thresholds = config.get("thresholds", {"warning": 60, "critical": 80})
        max_value = config.get("max", 100)
        
        status = "normal"
        if value >= thresholds.get("critical", 80):
            status = "critical"
        elif value >= thresholds.get("warning", 60):
            status = "warning"
        
        return {
            "value": value,
            "max": max_value,
            "status": status,
            "thresholds": thresholds
        }
    
    def _generate_default_data(self, widget_type: str, config: Dict) -> Any:
        """生成默认空数据"""
        if widget_type == "line_chart":
            return {"labels": [], "datasets": []}
        
        elif widget_type == "bar_chart":
            return {"labels": [], "data": []}
        
        elif widget_type == "pie_chart":
            return {"labels": [], "data": []}
        
        elif widget_type == "stat_card":
            return {
                "value": 0,
                "change": 0,
                "change_type": "increase"
            }
        
        elif widget_type == "table":
            return {"columns": [], "rows": []}
        
        elif widget_type == "gauge":
            return {
                "value": 0,
                "max": 100,
                "status": "normal",
                "thresholds": {"warning": 60, "critical": 80}
            }
        
        else:
            return {}
    
    async def get_dashboard_stats(self) -> Dict[str, Any]:
        """获取仪表盘统计信息"""
        dashboard_count = await self.db.execute(
            select(func.count(Dashboard.id))
        )
        total_dashboards = dashboard_count.scalar() or 0
        
        widget_count = await self.db.execute(
            select(func.count(Widget.id))
        )
        total_widgets = widget_count.scalar() or 0
        
        default_dashboard = await self.get_default_dashboard()
        
        return {
            "total_dashboards": total_dashboards,
            "total_widgets": total_widgets,
            "has_default_dashboard": default_dashboard is not None,
            "default_dashboard_id": default_dashboard.id if default_dashboard else None
        }
    
    async def create_default_dashboard(self) -> Dashboard:
        """创建默认仪表盘"""
        await self._clear_default_dashboards()
        
        dashboard = await self.create_dashboard(
            name="系统概览",
            description="系统默认仪表盘，展示关键监控指标",
            is_default=1,
            widgets=[],
            layout=[]
        )
        
        default_widgets = [
            {
                "type": "stat_card",
                "title": "活跃服务",
                "query": "SELECT COUNT(*) FROM metrics WHERE timestamp > NOW() - INTERVAL '5 minutes'",
                "config": {"icon": "server"},
                "position": {"x": 0, "y": 0, "w": 3, "h": 2}
            },
            {
                "type": "stat_card",
                "title": "错误日志",
                "query": "SELECT COUNT(*) FROM logs WHERE level = 'error' AND timestamp > NOW() - INTERVAL '1 hour'",
                "config": {"icon": "alert-circle"},
                "position": {"x": 3, "y": 0, "w": 3, "h": 2}
            },
            {
                "type": "stat_card",
                "title": "活跃警报",
                "query": "SELECT COUNT(*) FROM alert_history WHERE status = 'firing'",
                "config": {"icon": "bell"},
                "position": {"x": 6, "y": 0, "w": 3, "h": 2}
            },
            {
                "type": "stat_card",
                "title": "平均响应时间",
                "query": "SELECT AVG(duration) FROM spans WHERE start_time > NOW() - INTERVAL '5 minutes'",
                "config": {"icon": "clock"},
                "position": {"x": 9, "y": 0, "w": 3, "h": 2}
            },
            {
                "type": "line_chart",
                "title": "请求趋势",
                "query": "SELECT timestamp, value FROM metrics WHERE name = 'requests_total' ORDER BY timestamp DESC LIMIT 100",
                "config": {"series_count": 1},
                "position": {"x": 0, "y": 2, "w": 6, "h": 4}
            },
            {
                "type": "pie_chart",
                "title": "日志级别分布",
                "query": "SELECT level, COUNT(*) FROM logs GROUP BY level",
                "config": {},
                "position": {"x": 6, "y": 2, "w": 6, "h": 4}
            },
            {
                "type": "table",
                "title": "最近告警",
                "query": "SELECT title, severity, status, created_at FROM alert_history ORDER BY created_at DESC LIMIT 10",
                "config": {},
                "position": {"x": 0, "y": 6, "w": 12, "h": 4}
            }
        ]
        
        for widget_data in default_widgets:
            await self.create_widget(
                dashboard_id=dashboard.id,
                widget_type=widget_data["type"],
                title=widget_data["title"],
                query=widget_data["query"],
                config=widget_data["config"],
                position=widget_data["position"]
            )
        
        logger.info(f"创建默认仪表盘: 系统概览 (ID: {dashboard.id})")
        return dashboard
