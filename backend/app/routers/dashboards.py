from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Depends, Body
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.dashboard_service import DashboardService
from app.core.database import get_postgres_session

router = APIRouter()

@router.post("/", response_model=dict, status_code=201)
async def create_dashboard(
    name: str = Body(..., embed=True),
    description: Optional[str] = Body(None, embed=True),
    layout: Optional[List[Dict]] = Body(None, embed=True),
    widgets: Optional[List[Dict]] = Body(None, embed=True),
    is_default: int = Body(0, embed=True),
    db: AsyncSession = Depends(get_postgres_session)
):
    """创建仪表盘"""
    try:
        service = DashboardService(db)
        dashboard = await service.create_dashboard(
            name=name,
            description=description,
            layout=layout,
            widgets=widgets,
            is_default=is_default
        )
        
        return {
            "success": True,
            "data": dashboard.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建仪表盘失败: {str(e)}")

@router.get("/", response_model=dict)
async def get_dashboards(
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取所有仪表盘"""
    try:
        service = DashboardService(db)
        dashboards = await service.get_all_dashboards()
        
        return {
            "success": True,
            "data": {
                "dashboards": [dashboard.to_dict() for dashboard in dashboards],
                "total": len(dashboards)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取仪表盘列表失败: {str(e)}")

@router.get("/default", response_model=dict)
async def get_default_dashboard(
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取默认仪表盘"""
    try:
        service = DashboardService(db)
        dashboard = await service.get_default_dashboard()
        
        if not dashboard:
            # 创建默认仪表盘
            dashboard = await service.create_default_dashboard()
        
        # 获取完整数据（包含组件）
        dashboard_data = await service.get_dashboard_data(dashboard.id)
        
        return {
            "success": True,
            "data": dashboard_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取默认仪表盘失败: {str(e)}")

@router.get("/{dashboard_id}", response_model=dict)
async def get_dashboard(
    dashboard_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """根据 ID 获取仪表盘"""
    try:
        service = DashboardService(db)
        dashboard_data = await service.get_dashboard_data(dashboard_id)
        
        if not dashboard_data:
            raise HTTPException(status_code=404, detail="仪表盘不存在")
        
        return {
            "success": True,
            "data": dashboard_data
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取仪表盘失败: {str(e)}")

@router.put("/{dashboard_id}", response_model=dict)
async def update_dashboard(
    dashboard_id: int,
    name: Optional[str] = Body(None, embed=True),
    description: Optional[str] = Body(None, embed=True),
    layout: Optional[List[Dict]] = Body(None, embed=True),
    widgets: Optional[List[Dict]] = Body(None, embed=True),
    is_default: Optional[int] = Body(None, embed=True),
    db: AsyncSession = Depends(get_postgres_session)
):
    """更新仪表盘"""
    try:
        service = DashboardService(db)
        dashboard = await service.update_dashboard(
            dashboard_id=dashboard_id,
            name=name,
            description=description,
            layout=layout,
            widgets=widgets,
            is_default=is_default
        )
        
        if not dashboard:
            raise HTTPException(status_code=404, detail="仪表盘不存在")
        
        return {
            "success": True,
            "data": dashboard.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新仪表盘失败: {str(e)}")

@router.delete("/{dashboard_id}", response_model=dict)
async def delete_dashboard(
    dashboard_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """删除仪表盘"""
    try:
        service = DashboardService(db)
        success = await service.delete_dashboard(dashboard_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="仪表盘不存在")
        
        return {
            "success": True,
            "message": "仪表盘已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除仪表盘失败: {str(e)}")

@router.post("/{dashboard_id}/widgets", response_model=dict, status_code=201)
async def create_widget(
    dashboard_id: int,
    widget_type: str = Body(..., embed=True),
    title: str = Body(..., embed=True),
    query: str = Body(..., embed=True),
    config: Optional[Dict] = Body(None, embed=True),
    position: Optional[Dict] = Body(None, embed=True),
    db: AsyncSession = Depends(get_postgres_session)
):
    """创建组件"""
    try:
        service = DashboardService(db)
        widget = await service.create_widget(
            dashboard_id=dashboard_id,
            widget_type=widget_type,
            title=title,
            query=query,
            config=config,
            position=position
        )
        
        if not widget:
            raise HTTPException(status_code=404, detail="仪表盘不存在")
        
        return {
            "success": True,
            "data": widget.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建组件失败: {str(e)}")

@router.get("/{dashboard_id}/widgets", response_model=dict)
async def get_dashboard_widgets(
    dashboard_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取仪表盘的所有组件"""
    try:
        service = DashboardService(db)
        widgets = await service.get_widgets_by_dashboard(dashboard_id)
        
        return {
            "success": True,
            "data": {
                "widgets": [widget.to_dict() for widget in widgets],
                "total": len(widgets)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取组件列表失败: {str(e)}")

@router.get("/widgets/{widget_id}", response_model=dict)
async def get_widget(
    widget_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """根据 ID 获取组件"""
    try:
        service = DashboardService(db)
        widget = await service.get_widget_by_id(widget_id)
        
        if not widget:
            raise HTTPException(status_code=404, detail="组件不存在")
        
        return {
            "success": True,
            "data": widget.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取组件失败: {str(e)}")

@router.put("/widgets/{widget_id}", response_model=dict)
async def update_widget(
    widget_id: int,
    widget_type: Optional[str] = Body(None, embed=True),
    title: Optional[str] = Body(None, embed=True),
    query: Optional[str] = Body(None, embed=True),
    config: Optional[Dict] = Body(None, embed=True),
    position: Optional[Dict] = Body(None, embed=True),
    db: AsyncSession = Depends(get_postgres_session)
):
    """更新组件"""
    try:
        service = DashboardService(db)
        widget = await service.update_widget(
            widget_id=widget_id,
            widget_type=widget_type,
            title=title,
            query=query,
            config=config,
            position=position
        )
        
        if not widget:
            raise HTTPException(status_code=404, detail="组件不存在")
        
        return {
            "success": True,
            "data": widget.to_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新组件失败: {str(e)}")

@router.delete("/widgets/{widget_id}", response_model=dict)
async def delete_widget(
    widget_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """删除组件"""
    try:
        service = DashboardService(db)
        success = await service.delete_widget(widget_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="组件不存在")
        
        return {
            "success": True,
            "message": "组件已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除组件失败: {str(e)}")

@router.post("/widgets/{widget_id}/execute", response_model=dict)
async def execute_widget_query(
    widget_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """执行组件的查询并返回结果"""
    try:
        service = DashboardService(db)
        result = await service.execute_widget_query(widget_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="组件不存在")
        
        return {
            "success": True,
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行组件查询失败: {str(e)}")

@router.get("/stats", response_model=dict)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取仪表盘统计信息"""
    try:
        service = DashboardService(db)
        stats = await service.get_dashboard_stats()
        
        return {
            "success": True,
            "data": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取仪表盘统计失败: {str(e)}")

@router.post("/default/create", response_model=dict, status_code=201)
async def create_default_dashboard(
    db: AsyncSession = Depends(get_postgres_session)
):
    """创建默认仪表盘"""
    try:
        service = DashboardService(db)
        dashboard = await service.create_default_dashboard()
        
        return {
            "success": True,
            "data": dashboard.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建默认仪表盘失败: {str(e)}")
