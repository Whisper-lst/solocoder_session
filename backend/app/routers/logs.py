from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import (
    LogEntryCreate, LogEntry, LogQuery
)
from app.services.log_service import log_service
from app.core.response import success_response

router = APIRouter()

@router.post("/", response_model=dict, status_code=201)
async def create_log(log_data: LogEntryCreate):
    """创建单条日志记录
    
    接收日志数据并存储到数据库中。
    """
    try:
        log = await log_service.create_log(log_data)
        return success_response(
            data=log.model_dump(),
            message="日志创建成功",
            code=201
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建日志失败: {str(e)}")

@router.post("/batch", response_model=dict, status_code=201)
async def create_logs_batch(logs_data: List[LogEntryCreate]):
    """批量创建日志记录
    
    接收多条日志数据并批量存储到数据库中。
    """
    try:
        logs = await log_service.create_logs_batch(logs_data)
        return success_response(
            data={
                "logs": [log.model_dump() for log in logs],
                "count": len(logs)
            },
            message=f"批量创建 {len(logs)} 条日志成功",
            code=201
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量创建日志失败: {str(e)}")

@router.get("/", response_model=dict)
async def get_logs(
    level: Optional[str] = Query(None, description="日志级别过滤"),
    source: Optional[str] = Query(None, description="来源过滤"),
    tags: Optional[List[str]] = Query(None, description="标签过滤"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    search_text: Optional[str] = Query(None, description="搜索文本"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """查询日志记录
    
    支持多种过滤条件的日志查询接口。
    """
    try:
        query = LogQuery(
            level=level,
            source=source,
            tags=tags,
            start_time=start_time,
            end_time=end_time,
            search_text=search_text,
            limit=limit,
            offset=offset
        )
        
        result = await log_service.query_logs(query)
        return success_response(
            data={
                "logs": [log.model_dump() for log in result["logs"]],
                "total_count": result["total_count"],
                "offset": result["offset"],
                "limit": result["limit"],
                "total_pages": (result["total_count"] + result["limit"] - 1) // result["limit"] if result["limit"] > 0 else 0
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询日志失败: {str(e)}")

@router.get("/{log_id}", response_model=dict)
async def get_log_by_id(log_id: str):
    """根据 ID 获取日志记录"""
    try:
        log = await log_service.get_log_by_id(log_id)
        if not log:
            raise HTTPException(status_code=404, detail="日志不存在")
        return success_response(data=log.model_dump())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取日志失败: {str(e)}")

@router.delete("/{log_id}", response_model=dict)
async def delete_log(log_id: str):
    """删除指定的日志记录"""
    try:
        success = await log_service.delete_log(log_id)
        if not success:
            raise HTTPException(status_code=404, detail="日志不存在")
        return success_response(message="日志已删除")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除日志失败: {str(e)}")

@router.get("/stats/levels", response_model=dict)
async def get_log_levels_stats(
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间")
):
    """获取日志级别分布统计"""
    try:
        if not start_time:
            from datetime import timedelta
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
        
        distribution = await log_service.get_log_levels_distribution(start_time, end_time)
        return success_response(
            data={
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "distribution": distribution
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取日志统计失败: {str(e)}")

@router.get("/stats/sources", response_model=dict)
async def get_log_sources(
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制")
):
    """获取所有日志来源列表"""
    try:
        sources = await log_service.get_log_sources(limit)
        return success_response(
            data={
                "sources": sources,
                "total": len(sources)
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取日志来源失败: {str(e)}")
