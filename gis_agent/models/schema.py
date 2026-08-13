"""数据模型定义"""

from typing import Optional, List
from pydantic import BaseModel, Field


# ========== 工具参数 Schema ==========

class SoilQuerySchema(BaseModel):
    """土壤属性查询工具参数"""
    plot_code: Optional[str] = Field(default=None, description="地块编号，支持模糊搜索")
    plot_name: Optional[str] = Field(default=None, description="地块名称，支持模糊搜索")
    soil_type: Optional[str] = Field(default=None, description="土壤类型：红壤/黄壤/黑钙土/褐土/潮土/棕壤")
    admin_code: Optional[str] = Field(default=None, description="行政区划代码")
    ph_min: Optional[float] = Field(default=None, description="pH最小值")
    ph_max: Optional[float] = Field(default=None, description="pH最大值")
    page: int = Field(default=1, description="页码")
    size: int = Field(default=10, description="每页条数")


class DashboardSchema(BaseModel):
    """仪表盘查询工具参数（无需参数，获取概览统计）"""
    pass


class StatSchema(BaseModel):
    """统计工具参数"""
    stat_type: str = Field(
        description="统计维度：soilType(按土壤类型) / admin(按行政区划) / ph(按pH等级) / organicMatter(按有机质含量)"
    )


class AcidStatSchema(BaseModel):
    """酸化分析工具参数"""
    ph_threshold: float = Field(default=5.5, description="pH阈值，低于此值为酸化")
    min_lng: Optional[float] = Field(default=None, description="拉框最小经度")
    max_lng: Optional[float] = Field(default=None, description="拉框最大经度")
    min_lat: Optional[float] = Field(default=None, description="拉框最小纬度")
    max_lat: Optional[float] = Field(default=None, description="拉框最大纬度")


class CompareSchema(BaseModel):
    """对比分析工具参数"""
    field: str = Field(description="对比字段：ph / organicMatter / area")
    regions: List[str] = Field(description="要对比的行政区划列表，如['朝阳区','海淀区']")


# ========== API 请求/响应模型 ==========

class ChatRequest(BaseModel):
    """对话请求"""
    query: str = Field(..., description="用户问题", min_length=1, max_length=2000)
    session_id: str = Field(default="default", description="会话ID")
    user_id: str = Field(default="default", description="用户ID")
    enable_stream: bool = Field(default=False, description="是否启用流式输出")


class MemoryCommitRequest(BaseModel):
    """提交会话记忆请求（对话结束时调用，把整段会话全量写入长期记忆）"""
    session_id: str = Field(default="default", description="会话ID")
    user_id: str = Field(default="default", description="用户ID")


class ChatResponse(BaseModel):
    """统一响应格式"""
    code: int = Field(description="状态码：200成功，500失败")
    message: str = Field(description="提示信息")
    data: dict = Field(description="响应数据")
