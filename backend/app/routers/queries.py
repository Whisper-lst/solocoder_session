from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.schemas import SQLQuery, QueryResult
from app.services.query_service import QueryService
from app.core.database import get_postgres_session

router = APIRouter()

@router.post("/execute", response_model=dict)
async def execute_sql_query(
    query: SQLQuery,
    db: AsyncSession = Depends(get_postgres_session)
):
    """执行 SQL 查询
    
    支持基于 SQL 的查询语言接口，可以查询日志、指标、追踪等数据。
    
    支持的表名：
    - logs: 日志数据（MongoDB）
    - metrics / metric_values: 指标值（PostgreSQL）
    - metric_definitions: 指标定义（PostgreSQL）
    - traces / spans: 追踪跨度（MongoDB）
    - alert_rules: 警报规则（PostgreSQL）
    - alert_history: 警报历史（PostgreSQL）
    - dashboards: 仪表盘（PostgreSQL）
    
    示例查询：
    - SELECT * FROM logs WHERE level = 'error' LIMIT 100
    - SELECT name, AVG(value) FROM metrics GROUP BY name
    - SELECT * FROM spans WHERE duration > 1000000
    """
    try:
        service = QueryService(db)
        result = await service.execute_query(query)
        
        # 保存查询历史
        await service.save_query_history(query.query, result)
        
        return {
            "success": True,
            "data": {
                "columns": result.columns,
                "rows": result.rows,
                "row_count": result.row_count,
                "execution_time_seconds": result.execution_time
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询执行失败: {str(e)}")

@router.get("/tables", response_model=dict)
async def get_available_tables():
    """获取所有可用的表名和对应的数据源"""
    tables = [
        {
            "name": "logs",
            "data_source": "MongoDB",
            "description": "日志数据",
            "fields": ["id", "level", "message", "source", "tags", "metadata", "timestamp"]
        },
        {
            "name": "metrics",
            "data_source": "PostgreSQL",
            "description": "指标值数据",
            "fields": ["id", "metric_id", "value", "labels", "timestamp"]
        },
        {
            "name": "metric_values",
            "data_source": "PostgreSQL",
            "description": "指标值数据（同 metrics）",
            "fields": ["id", "metric_id", "value", "labels", "timestamp"]
        },
        {
            "name": "metric_definitions",
            "data_source": "PostgreSQL",
            "description": "指标定义",
            "fields": ["id", "name", "description", "type", "unit", "labels", "created_at", "updated_at"]
        },
        {
            "name": "traces",
            "data_source": "MongoDB",
            "description": "追踪跨度数据",
            "fields": ["id", "trace_id", "span_id", "parent_span_id", "name", "kind", "start_time", "end_time", "duration", "attributes", "events", "status"]
        },
        {
            "name": "spans",
            "data_source": "MongoDB",
            "description": "追踪跨度数据（同 traces）",
            "fields": ["id", "trace_id", "span_id", "parent_span_id", "name", "kind", "start_time", "end_time", "duration", "attributes", "events", "status"]
        },
        {
            "name": "alert_rules",
            "data_source": "PostgreSQL",
            "description": "警报规则",
            "fields": ["id", "name", "description", "query", "condition", "severity", "enabled", "notification_channels", "check_interval", "last_check", "created_at", "updated_at"]
        },
        {
            "name": "alert_history",
            "data_source": "PostgreSQL",
            "description": "警报历史记录",
            "fields": ["id", "rule_id", "title", "message", "severity", "status", "labels", "annotations", "starts_at", "ends_at", "created_at"]
        },
        {
            "name": "dashboards",
            "data_source": "PostgreSQL",
            "description": "仪表盘配置",
            "fields": ["id", "name", "description", "layout", "widgets", "created_at", "updated_at", "is_default"]
        }
    ]
    
    return {
        "success": True,
        "data": {
            "tables": tables,
            "total": len(tables)
        }
    }

@router.get("/history", response_model=dict)
async def get_query_history(
    limit: int = 100,
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取查询历史记录"""
    try:
        service = QueryService(db)
        history = await service.get_query_history(limit)
        
        return {
            "success": True,
            "data": {
                "history": history,
                "count": len(history)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取查询历史失败: {str(e)}")

@router.post("/validate", response_model=dict)
async def validate_sql_query(query: SQLQuery):
    """验证 SQL 查询语法（不执行）"""
    try:
        service = QueryService()
        
        # 解析和验证查询
        parsed = service._parse_sql(query.query)
        service._validate_query(parsed)
        
        return {
            "success": True,
            "data": {
                "valid": True,
                "parsed": {
                    "select": parsed["select"],
                    "table": parsed["table"],
                    "where": parsed["where"],
                    "group_by": parsed["group_by"],
                    "order_by": parsed["order_by"],
                    "limit": parsed["limit"],
                    "is_aggregation": parsed["is_aggregation"]
                },
                "message": "查询语法有效"
            }
        }
    except ValueError as e:
        return {
            "success": True,
            "data": {
                "valid": False,
                "error": str(e),
                "message": "查询语法无效"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"验证查询失败: {str(e)}")
