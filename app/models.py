from typing import List, Optional
from pydantic import BaseModel, Field

class RoomSpec(BaseModel):
    type: str = Field(description="Room type (e.g., bedroom, living_room, kitchen, dining, bathroom, study, balcony, utility, storage, corridor)")
    min_area_sqft: float
    max_area_sqft: float
    count: int
    adjacency_preferences: List[str]

class FloorPlanRequest(BaseModel):
    raw_brief: str
    total_area_sqft: float
    plot_width_ft: Optional[float] = None
    plot_depth_ft: Optional[float] = None

class Door(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float

class Window(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float

class LayoutRoom(BaseModel):
    id: str
    type: str
    x: float
    y: float
    width: float
    height: float
    zone: str
    doors: List[Door] = []
    windows: List[Window] = []

class FloorPlan(BaseModel):
    rooms: List[LayoutRoom]
    total_area: float
    warnings: List[str]
