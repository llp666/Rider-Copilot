from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    query: str = Field(..., min_length=1)


class RouteSummary(BaseModel):
    duration: int                    # total minutes
    budget: int                      # total cost estimate (元)
    total_distance_meters: int = 0   # cumulative walking distance


class RouteStep(BaseModel):
    type: Literal["dinner", "walk", "coffee"]
    name: str
    eta_minutes: int
    stay_minutes: int
    poi_id: str | None = None
    # § 11 data model additions
    cost_estimate: int = 0           # cost for this step in 元
    distance_meters: int = 0         # walking distance to reach this POI
    reason: str = ""                 # short LLM recommendation reason
    note: str = ""                   # runtime note (e.g., "雨天备选")
    # 高德 Web 检索坐标（可选，用于步行链优化 / 地图）
    longitude: float | None = None
    latitude: float | None = None


class RouteAlternative(BaseModel):
    route_id: str
    summary: str
    steps: list["RouteStep"] = []
    route_summary: "RouteSummary | None" = None


class PlanResponse(BaseModel):
    task_id: str
    plan_status: Literal["SUCCESS", "PARTIAL", "FAILED"] = "SUCCESS"
    status: Literal["success"] = "success"
    route_summary: RouteSummary
    steps: list[RouteStep]
    alternatives: list[RouteAlternative]
    explanation: str = ""
    failure_diagnostics: dict[str, int | str | bool] = {}


class ReplanEvent(BaseModel):
    type: str   # queue_too_long | replace | shorten_route | shrink | rain | prefer_indoor | budget_exceed | add_coffee | closed
    poi_id: str = ""


class ReplanRequest(BaseModel):
    task_id: str
    event: ReplanEvent


class ReplanResponse(BaseModel):
    task_id: str
    status: Literal["replanned"]
    updated_steps: list[RouteStep]


class FeedbackRequest(BaseModel):
    task_id: str
    poi_id: str
    action: Literal["like", "skip", "replace"]
    reason: str | None = None


class FeedbackResponse(BaseModel):
    status: Literal["accepted"]
    task_id: str
    action: Literal["like", "skip", "replace"]


class ClarifyRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    query: str = Field(..., min_length=1)


class ClarifyResponse(BaseModel):
    status: Literal["clarify"]
    question: str
    missing_slots: list[str]


class ContinuePlanRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    original_query: str = Field(..., min_length=1)
    clarification_answer: str = Field(..., min_length=1)


class TaskStatusResponse(BaseModel):
    task_id: str
    task_status: Literal["INIT", "PLANNING", "EXECUTING", "REPLANNING", "FINISHED"]
    user_id: str
    route_result: PlanResponse | None = None


class RouteTask(BaseModel):
    task_id: str
    user_id: str
    task_status: Literal["INIT", "PLANNING", "EXECUTING", "REPLANNING", "FINISHED"]
    request_json: dict
    route_result: PlanResponse


class RiderLocationRequest(BaseModel):
    rider_id: str
    lat: float
    lng: float


class RiderRoutePlanRequest(BaseModel):
    rider_id: str


class RiderEventReportRequest(BaseModel):
    rider_id: str
    order_id: str
    event_type: str
    message: str


class RiderRouteReplanRequest(BaseModel):
    rider_id: str
    event_id: str


class RiderOrderInsertRequest(BaseModel):
    rider_id: str
    order_id: str
    merchant_name: str
    pickup_location_name: str
    delivery_location_name: str
    estimated_ready_in_minutes: int = 8
    promise_delivery_in_minutes: int = 30


class RiderSuggestionFeedbackRequest(BaseModel):
    rider_id: str
    route_id: str
    action: Literal["ACKNOWLEDGE", "IGNORE", "REPORT_ISSUE"]
    reason: str | None = None


class RiderQuickReplanRequest(BaseModel):
    rider_id: str
    order_id: str
    reason: str = "根据建议反馈触发轻量重规划"
