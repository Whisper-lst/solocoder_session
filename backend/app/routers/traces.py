from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import SpanCreate, Span, TraceQuery
from app.services.trace_service import TraceService
from app.core.response import success_response

router = APIRouter()
trace_service = TraceService()

@router.post("/", response_model=dict, status_code=201)
async def create_span(span_data: SpanCreate):
    """创建单个追踪跨度
    
    接收跨度数据并存储到数据库中。
    """
    try:
        span = await trace_service.create_span(span_data)
        return success_response(
            data=span.model_dump(),
            message="跨度创建成功",
            code=201
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建跨度失败: {str(e)}")

@router.post("/batch", response_model=dict, status_code=201)
async def create_spans_batch(spans_data: List[SpanCreate]):
    """批量创建追踪跨度
    
    接收多条跨度数据并批量存储到数据库中。
    """
    try:
        spans = await trace_service.create_spans_batch(spans_data)
        return success_response(
            data={
                "spans": [span.model_dump() for span in spans],
                "count": len(spans)
            },
            message=f"批量创建 {len(spans)} 条跨度成功",
            code=201
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量创建跨度失败: {str(e)}")

@router.get("/", response_model=dict)
async def get_traces(
    trace_id: Optional[str] = Query(None, description="追踪ID"),
    service: Optional[str] = Query(None, description="服务名称"),
    operation: Optional[str] = Query(None, description="操作名称"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    min_duration: Optional[float] = Query(None, description="最小持续时间（微秒）"),
    max_duration: Optional[float] = Query(None, description="最大持续时间（微秒）"),
    status: Optional[str] = Query(None, description="状态过滤: ok, error"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制")
):
    """查询追踪信息
    
    支持多种过滤条件的追踪查询接口。
    """
    try:
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.utcnow()
        
        query = TraceQuery(
            trace_id=trace_id,
            service=service,
            operation=operation,
            start_time=start_time,
            end_time=end_time,
            min_duration=min_duration,
            max_duration=max_duration,
            status=status,
            limit=limit
        )
        
        result = await trace_service.query_traces(query)
        
        traces_serializable = []
        for trace in result["traces"]:
            trace_serializable = {
                "trace_id": trace["trace_id"],
                "start_time": trace["start_time"].isoformat() if trace["start_time"] else None,
                "end_time": trace["end_time"].isoformat() if trace["end_time"] else None,
                "total_duration_μs": trace["total_duration"],
                "span_count": trace["span_count"],
                "spans": [span.model_dump() for span in trace["spans"]],
                "span_tree": trace["span_tree"]
            }
            traces_serializable.append(trace_serializable)
        
        return success_response(
            data={
                "traces": traces_serializable,
                "total_count": result["total_count"],
                "limit": result["limit"]
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询追踪失败: {str(e)}")

@router.get("/span/{span_id}", response_model=dict)
async def get_span_by_id(span_id: str):
    """根据 ID 获取跨度详情"""
    try:
        span = await trace_service.get_span_by_id(span_id)
        if not span:
            raise HTTPException(status_code=404, detail="跨度不存在")
        return success_response(data=span.model_dump())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取跨度失败: {str(e)}")

@router.get("/{trace_id}", response_model=dict)
async def get_trace_by_id(trace_id: str):
    """根据追踪 ID 获取完整的追踪信息"""
    try:
        trace = await trace_service.get_trace_by_id(trace_id)
        if not trace or len(trace["spans"]) == 0:
            raise HTTPException(status_code=404, detail="追踪不存在")
        
        trace_serializable = {
            "trace_id": trace["trace_id"],
            "start_time": trace["start_time"].isoformat() if trace["start_time"] else None,
            "end_time": trace["end_time"].isoformat() if trace["end_time"] else None,
            "total_duration_μs": trace["total_duration"],
            "span_count": trace["span_count"],
            "spans": [span.model_dump() for span in trace["spans"]],
            "span_tree": trace["span_tree"]
        }
        
        return success_response(data=trace_serializable)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取追踪失败: {str(e)}")

@router.get("/stats/services", response_model=dict)
async def get_trace_services():
    """获取所有服务名称列表"""
    try:
        services = await trace_service.get_trace_services()
        return success_response(
            data={
                "services": services,
                "total": len(services)
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取服务列表失败: {str(e)}")

@router.get("/stats/operations", response_model=dict)
async def get_trace_operations(
    service: Optional[str] = Query(None, description="服务名称过滤")
):
    """获取所有操作名称列表"""
    try:
        operations = await trace_service.get_trace_operations(service)
        return success_response(
            data={
                "operations": operations,
                "total": len(operations),
                "service_filter": service
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取操作列表失败: {str(e)}")

@router.get("/stats/summary", response_model=dict)
async def get_trace_stats(
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间")
):
    """获取追踪统计信息"""
    try:
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
        
        stats = await trace_service.get_trace_stats(start_time, end_time)
        return success_response(data=stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取追踪统计失败: {str(e)}")

@router.delete("/{trace_id}", response_model=dict)
async def delete_trace(trace_id: str):
    """删除指定追踪的所有跨度"""
    try:
        deleted_count = await trace_service.delete_trace(trace_id)
        if deleted_count == 0:
            raise HTTPException(status_code=404, detail="追踪不存在")
        return success_response(
            data={
                "trace_id": trace_id,
                "deleted_spans": deleted_count
            },
            message=f"已删除 {deleted_count} 个跨度"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除追踪失败: {str(e)}")

@router.delete("/cleanup", response_model=dict)
async def cleanup_old_traces(
    retention_days: int = Query(30, ge=1, description="数据保留天数")
):
    """清理超过保留期的旧追踪数据"""
    try:
        deleted_count = await trace_service.delete_old_traces(retention_days)
        return success_response(
            data={
                "deleted_count": deleted_count,
                "retention_days": retention_days
            },
            message=f"已清理 {deleted_count} 条旧追踪数据"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理旧追踪数据失败: {str(e)}")
