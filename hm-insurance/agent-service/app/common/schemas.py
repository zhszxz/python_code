# 定义泛型
from typing import TypeVar, Generic

from pydantic import BaseModel, ConfigDict


class Baseschema(BaseModel):
    # 使 Pydantic 模型可以从从普通对象中获取属性
    model_config = ConfigDict(from_attributes=True)


T = TypeVar("T")


class PageResult(Baseschema, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int
