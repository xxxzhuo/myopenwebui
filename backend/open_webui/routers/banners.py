from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

class Banner(BaseModel):
    id: Optional[str] = None
    message: Optional[str] = None
    type: Optional[str] = "info"
    active: Optional[bool] = False

@router.get("/banners", response_model=List[Banner])
async def get_banners():
    # 🦞 先搜 AI - 返回空列表，允许匿名访问
    return []

@router.get("/configs/banners", response_model=List[Banner])
async def get_configs_banners():
    # 🦞 先搜 AI - 返回空列表，允许匿名访问
    return []
