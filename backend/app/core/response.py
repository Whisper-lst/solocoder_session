from typing import Generic, TypeVar, Optional, List, Any
from pydantic import BaseModel, Field

T = TypeVar('T')

class ApiResponse(BaseModel, Generic[T]):
    """统一的 API 响应模型"""
    success: bool = Field(default=True, description="是否成功")
    data: Optional[T] = Field(default=None, description="响应数据")
    message: Optional[str] = Field(default=None, description="消息")
    code: int = Field(default=200, description="状态码")
    
    class Config:
        from_attributes = True

class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    items: List[T] = Field(description="数据列表")
    total: int = Field(description="总数")
    page: int = Field(description="当前页")
    page_size: int = Field(description="每页数量")
    total_pages: int = Field(description="总页数")

class ErrorResponse(BaseModel):
    """错误响应模型"""
    success: bool = Field(default=False)
    error: str = Field(description="错误类型")
    message: str = Field(description="错误消息")
    detail: Optional[str] = Field(default=None, description="详细信息")
    code: int = Field(default=500)

def success_response(data: Any = None, message: str = None, code: int = 200) -> dict:
    """生成成功响应"""
    response = {"success": True, "code": code}
    if data is not None:
        response["data"] = data
    if message:
        response["message"] = message
    return response

def error_response(message: str, error: str = "InternalError", code: int = 500, detail: str = None) -> dict:
    """生成错误响应"""
    response = {
        "success": False,
        "error": error,
        "message": message,
        "code": code
    }
    if detail:
        response["detail"] = detail
    return response

def paginated_response(
    items: List[Any], 
    total: int, 
    page: int, 
    page_size: int
) -> dict:
    """生成分页响应"""
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    return success_response({
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    })
