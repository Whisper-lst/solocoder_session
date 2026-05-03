from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.schemas import AlertRuleCreate, AlertRuleUpdate, AlertHistoryCreate
from app.services.alert_service import AlertService
from app.core.database import get_postgres_session

router = APIRouter()

@router.post("/rules", response_model=dict, status_code=201)
async def create_alert_rule(
    rule_data: AlertRuleCreate,
    db: AsyncSession = Depends(get_postgres_session)
):
    """创建警报规则"""
    try:
        service = AlertService(db)
        rule = await service.create_alert_rule(rule_data)
        
        return {
            "success": True,
            "data": rule.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建警报规则失败: {str(e)}")

@router.get("/rules", response_model=dict)
async def get_alert_rules(
    enabled_only: bool = Query(False, description="仅返回启用的规则"),
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取所有警报规则"""
    try:
        service = AlertService(db)
        rules = await service.get_all_alert_rules(enabled_only)
        
        return {
            "success": True,
            "data": {
                "rules": [rule.to_dict() for rule in rules],
                "total": len(rules)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取警报规则失败: {str(e)}")

@router.get("/rules/{rule_id}", response_model=dict)
async def get_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """根据 ID 获取警报规则"""
    try:
        service = AlertService(db)
        rule = await service.get_alert_rule_by_id(rule_id)
        
        if not rule:
            raise HTTPException(status_code=404, detail="警报规则不存在")
        
        return {
            "success": True,
            "data": rule.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取警报规则失败: {str(e)}")

@router.put("/rules/{rule_id}", response_model=dict)
async def update_alert_rule(
    rule_id: int,
    rule_data: AlertRuleUpdate,
    db: AsyncSession = Depends(get_postgres_session)
):
    """更新警报规则"""
    try:
        service = AlertService(db)
        rule = await service.update_alert_rule(rule_id, rule_data)
        
        if not rule:
            raise HTTPException(status_code=404, detail="警报规则不存在")
        
        return {
            "success": True,
            "data": rule.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新警报规则失败: {str(e)}")

@router.delete("/rules/{rule_id}", response_model=dict)
async def delete_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """删除警报规则"""
    try:
        service = AlertService(db)
        success = await service.delete_alert_rule(rule_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="警报规则不存在")
        
        return {
            "success": True,
            "message": "警报规则已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除警报规则失败: {str(e)}")

@router.get("/history", response_model=dict)
async def get_alert_history(
    rule_id: Optional[int] = Query(None, description="规则 ID 过滤"),
    status: Optional[str] = Query(None, description="状态过滤: firing, resolved"),
    severity: Optional[str] = Query(None, description="严重程度过滤"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取警报历史记录"""
    try:
        # 默认查询最近 24 小时
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
        
        service = AlertService(db)
        result = await service.get_alert_history(
            rule_id=rule_id,
            status=status,
            severity=severity,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "data": {
                "histories": [history.to_dict() for history in result["histories"]],
                "total_count": result["total_count"],
                "offset": result["offset"],
                "limit": result["limit"]
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取警报历史失败: {str(e)}")

@router.post("/history/{history_id}/resolve", response_model=dict)
async def resolve_alert(
    history_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """标记警报为已解决"""
    try:
        service = AlertService(db)
        history = await service.resolve_alert(history_id)
        
        if not history:
            raise HTTPException(status_code=404, detail="警报历史不存在")
        
        return {
            "success": True,
            "data": history.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"解决警报失败: {str(e)}")

@router.get("/active", response_model=dict)
async def get_active_alerts(
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取当前活跃的警报"""
    try:
        service = AlertService(db)
        alerts = await service.get_active_alerts()
        
        return {
            "success": True,
            "data": {
                "alerts": [alert.to_dict() for alert in alerts],
                "count": len(alerts)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取活跃警报失败: {str(e)}")

@router.get("/stats", response_model=dict)
async def get_alert_stats(
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取警报统计信息"""
    try:
        # 默认查询最近 24 小时
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
        
        service = AlertService(db)
        stats = await service.get_alert_stats(start_time, end_time)
        
        return {
            "success": True,
            "data": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取警报统计失败: {str(e)}")

@router.post("/check", response_model=dict)
async def run_alert_check(
    db: AsyncSession = Depends(get_postgres_session)
):
    """手动运行警报检查"""
    try:
        service = AlertService(db)
        await service.run_alert_checker()
        
        return {
            "success": True,
            "message": "警报检查已执行"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"运行警报检查失败: {str(e)}")
