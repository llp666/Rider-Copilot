# 赛题05：AI 本地路线智能规划系统设计文档

## 项目名称

**Rider Copilot：外卖骑手配送执行 Agent**

---

## 1. 项目定位

### 1.1 赛题理解

美团赛题「AI 本地路线智能规划」不应简单理解为用户旅游路线、Citywalk 路线或普通地图导航。  
结合美团核心业务，本项目聚焦 **外卖即时配送场景**，面向骑手提供一个可执行、可解释、可动态重规划的配送执行 Agent。

本项目不试图替代美团已有的成熟路径规划、ETA、派单和调度算法，而是在已有路线规划能力之上，构建一个面向骑手执行过程的智能决策层。

### 1.2 项目核心定义

> Rider Copilot 是一个面向外卖骑手的配送执行 Agent。  
> 它通过感知订单状态、骑手位置、商家出餐、用户地址、天气路况和平台规则，帮助骑手在配送过程中判断下一步该怎么做，并在异常发生时进行动态重规划和可解释决策。

### 1.3 核心价值

传统路线系统更偏向回答：

```text
这条路怎么走最快？
```

本系统重点回答：

```text
现在这个配送状态下，骑手下一步应该先取哪单、先送哪单、是否继续等餐、是否需要重规划、异常应该如何处理？
```

### 1.4 典型场景

```text
骑手同时接到 3 个订单
    ↓
系统生成初始取送顺序
    ↓
骑手开始执行
    ↓
商家 A 出餐延迟 12 分钟
    ↓
Agent 判断继续等待会导致订单 B 超时
    ↓
系统建议先配送已取订单 B，再回来取 A
    ↓
前端自动刷新路线和时间轴
    ↓
骑手继续执行
```

---

## 2. 系统目标

### 2.1 业务目标

1. 降低骑手在复杂多单场景下的决策成本。
2. 提前识别超时风险，减少配送异常。
3. 在商家延迟、用户改地址、骑手偏航等事件下，快速给出可执行建议。
4. 将底层路线规划结果转化为骑手能理解的执行指令。
5. 通过日志和反馈沉淀配送过程数据，优化后续策略。

### 2.2 技术目标

1. 使用 LangGraph 构建可控的 Agent 状态流。
2. 使用 ReAct 让 Agent 在决策前主动调用工具获取事实。
3. 使用 RePlan 支持异常事件后的局部重规划。
4. 使用 MCP + Skills 封装地图、订单、商家、天气、SOP 等外部能力。
5. 使用 RAG 检索配送规则和异常处理 SOP。
6. 使用 WebSocket 将路线变化实时推送到骑手端。
7. 使用 Langfuse 记录 Agent 决策过程，便于复盘和调试。

---

## 3. 系统技术栈

### 3.1 前端技术栈

```text
React
TypeScript
Vite
Zustand
Ant Design Mobile
高德地图 JS SDK
WebSocket
```

### 3.2 后端技术栈

```text
Python
FastAPI
Pydantic
PostgreSQL/PostGIS
Redis
Kafka 或 Redis Stream
SQLAlchemy
```

### 3.3 Agent 技术栈

```text
LangGraph
LangChain
ReAct
RePlan
Plan-and-Execute
MCP
Skills
Function Calling
RAG
Langfuse
```

### 3.4 算法与模型技术栈

```text
OR-Tools
启发式搜索
局部路线修复
规则风险模型
LightGBM 可选
Embedding Model
Chroma
```

### 3.5 部署与观测

```text
Docker
Docker Compose
Nginx
OpenTelemetry
Grafana
```

---

## 4. 系统总体架构

```text
骑手端 Web/App
    │
    │ HTTP / WebSocket
    ▼
API 网关层 FastAPI
    │
    ▼
配送执行 Agent 编排层 LangGraph
    │
    ├── 配送状态感知节点
    ├── ReAct 工具调用节点
    ├── 异常事件理解节点
    ├── 超时风险判断节点
    ├── RePlan 动态重规划节点
    ├── SOP RAG 检索节点
    └── 骑手建议生成节点
    │
    ▼
工具调用层 MCP + Skills
    │
    ├── 地图 Skill
    ├── 订单 Skill
    ├── 商家 Skill
    ├── 天气 Skill
    ├── 路线规划 Skill
    └── 配送规则 Skill
    │
    ▼
业务与算法服务层
    │
    ├── 骑手状态服务
    ├── 订单状态服务
    ├── 异常事件服务
    ├── 路线规划适配服务
    ├── 风险评估服务
    └── 日志观测服务
    │
    ▼
数据层
    │
    ├── PostgreSQL/PostGIS
    ├── Redis
    ├── Kafka/Redis Stream
    ├── Chroma 向量库
    └── Mock 数据文件
```

---

## 5. 系统核心闭环

```text
订单进入骑手任务池
    ↓
系统读取骑手当前位置和订单状态
    ↓
Agent 调用工具获取商家出餐、地图耗时、天气、规则等信息
    ↓
风险模块判断订单超时风险
    ↓
路线规划工具生成当前最优取送顺序
    ↓
Agent 生成骑手可理解的下一步执行建议
    ↓
骑手执行路线
    ↓
系统持续监听位置、订单状态和异常事件
    ↓
异常触发 RePlan
    ↓
更新后续路线并推送前端
    ↓
订单完成后记录日志和反馈
    ↓
优化后续规划策略
```

---

## 6. 项目目录结构

```text
rider-copilot/
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── pages/
│       │   ├── DispatchPage.tsx          # 骑手配送主页面
│       │   ├── RouteMapPage.tsx          # 地图路线页面
│       │   └── EventReportPage.tsx       # 异常上报页面
│       ├── components/
│       │   ├── OrderCard.tsx             # 订单卡片
│       │   ├── RouteTimeline.tsx         # 配送时间轴
│       │   ├── MapView.tsx               # 地图组件
│       │   ├── AgentSuggestion.tsx       # Agent 建议卡片
│       │   ├── RiskAlert.tsx             # 风险提示
│       │   └── EventButtonGroup.tsx      # 异常按钮组
│       ├── services/
│       │   ├── routeApi.ts
│       │   ├── riderApi.ts
│       │   ├── eventApi.ts
│       │   └── websocket.ts
│       └── store/
│           └── routeStore.ts
│
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── api/
│       │   ├── route_api.py              # 路线规划接口
│       │   ├── rider_api.py              # 骑手状态接口
│       │   ├── order_api.py              # 订单接口
│       │   ├── event_api.py              # 异常事件接口
│       │   └── websocket_api.py          # 实时推送接口
│       ├── agent/
│       │   ├── graph.py                  # LangGraph 主图
│       │   ├── state.py                  # Agent 状态定义
│       │   ├── nodes/
│       │   │   ├── load_context_node.py
│       │   │   ├── react_tool_node.py
│       │   │   ├── exception_node.py
│       │   │   ├── risk_node.py
│       │   │   ├── replan_node.py
│       │   │   ├── rag_node.py
│       │   │   └── suggestion_node.py
│       │   └── prompts/
│       │       ├── exception_prompt.py
│       │       ├── replan_prompt.py
│       │       └── suggestion_prompt.py
│       ├── tools/
│       │   ├── mcp_client.py
│       │   ├── skill_registry.py
│       │   ├── map_skill.py
│       │   ├── order_skill.py
│       │   ├── merchant_skill.py
│       │   ├── weather_skill.py
│       │   ├── route_skill.py
│       │   └── sop_skill.py
│       ├── services/
│       │   ├── rider_state_service.py
│       │   ├── order_state_service.py
│       │   ├── route_plan_service.py
│       │   ├── risk_service.py
│       │   ├── exception_service.py
│       │   ├── sop_rag_service.py
│       │   └── log_service.py
│       ├── algorithms/
│       │   ├── route_adapter.py          # 路线规划引擎适配层
│       │   ├── local_repair.py           # 局部路线修复
│       │   ├── insertion_strategy.py     # 新订单插入策略
│       │   └── risk_rule.py              # 规则风险模型
│       ├── models/
│       │   ├── rider.py
│       │   ├── order.py
│       │   ├── route.py
│       │   ├── event.py
│       │   └── agent_state.py
│       ├── db/
│       │   ├── postgres.py
│       │   ├── redis.py
│       │   └── stream.py
│       └── schemas/
│           ├── route_schema.py
│           ├── rider_schema.py
│           ├── order_schema.py
│           └── event_schema.py
│
├── mcp_servers/
│   ├── map_server/
│   ├── order_server/
│   ├── merchant_server/
│   ├── weather_server/
│   ├── route_server/
│   └── sop_server/
│
├── data/
│   ├── mock_riders.json
│   ├── mock_orders.json
│   ├── mock_merchants.json
│   ├── mock_map_matrix.json
│   └── sop_docs/
│       ├── merchant_delay.md
│       ├── user_unreachable.md
│       ├── address_changed.md
│       └── community_blocked.md
│
├── deploy/
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── init.sql
│
└── README.md
```

---

# 7. 前端模块设计

## 7.1 配送任务看板模块

### 实现功能

- 展示骑手当前订单池。
- 区分待取餐、已取餐、配送中、已完成订单。
- 展示每单剩余送达时间、预计送达时间、风险等级。
- 展示当前推荐下一步动作。
- 支持骑手点击订单查看详情。

### 技术栈

```text
React
TypeScript
Zustand
Ant Design Mobile
```

### 页面信息

```text
订单编号
商家名称
用户地址
订单状态
预计出餐时间
承诺送达时间
当前风险等级
```

### 交互流程

```text
进入配送页面
    ↓
调用 GET /api/rider/{rider_id}/tasks
    ↓
展示当前订单池
    ↓
调用 POST /api/route/plan 获取初始路线
    ↓
展示 Agent 建议和时间轴
```

---

## 7.2 地图路线模块

### 实现功能

- 展示骑手当前位置。
- 展示商家取餐点和用户配送点。
- 展示当前推荐路径。
- 高亮下一站。
- 在重规划后自动刷新地图路线。

### 技术栈

```text
高德地图 JS SDK
React
TypeScript
WebSocket
```

### 交互流程

```text
接收 route_steps
    ↓
解析每个节点经纬度
    ↓
地图绘制 Marker
    ↓
地图绘制路线折线
    ↓
WebSocket 接收 ROUTE_UPDATED 事件
    ↓
刷新路线
```

---

## 7.3 配送时间轴模块

### 实现功能

- 按顺序展示后续执行步骤。
- 每一步包含动作、地点、预计到达时间、原因。
- 当前步骤高亮。
- 已完成步骤置灰。
- 重规划后更新时间轴。

### 技术栈

```text
React
TypeScript
Ant Design Mobile Timeline
```

### 时间轴示例

```text
1. 去喜茶国贸店取订单 A
   预计 6 分钟到达
   原因：该订单已出餐且剩余时间较短

2. 送订单 A 到金地中心
   预计 12 分钟到达
   原因：订单 A 超时风险最高，优先送达

3. 去麦当劳取订单 B
   预计 8 分钟到达
   原因：商家 B 预计此时已出餐
```

---

## 7.4 Agent 建议模块

### 实现功能

- 展示 Agent 生成的简洁执行建议。
- 展示为什么这样规划。
- 展示风险订单。
- 展示是否发生重规划。
- 支持骑手确认、忽略或上报异常。

### 技术栈

```text
React
TypeScript
WebSocket
```

### 展示示例

```text
建议先送订单 A，再返回取订单 B。

原因：
订单 A 已取餐且剩余送达时间只有 13 分钟；
订单 B 商家预计还需 12 分钟出餐，继续等待会增加订单 A 超时风险。
```

---

## 7.5 异常上报模块

### 实现功能

骑手可以快速上报以下异常：

```text
商家未出餐
商家出餐延迟
用户改地址
用户联系不上
小区无法进入
道路拥堵
天气异常
车辆故障
```

### 技术栈

```text
React
TypeScript
Ant Design Mobile
```

### 交互流程

```text
骑手点击异常按钮
    ↓
选择异常类型
    ↓
填写补充信息
    ↓
调用 POST /api/event/report
    ↓
后端触发 Agent RePlan
    ↓
前端接收新路线
```

---

# 8. 后端模块设计

## 8.1 API 网关模块

### 实现功能

- 接收前端 HTTP 请求。
- 提供路线规划、重规划、订单查询、异常上报接口。
- 建立 WebSocket 通道推送路线变化。
- 统一做参数校验和错误处理。

### 技术栈

```text
FastAPI
Pydantic
Uvicorn
WebSocket
```

### 核心接口

```text
GET  /api/rider/{rider_id}/tasks
POST /api/rider/location
POST /api/route/plan
POST /api/route/replan
POST /api/event/report
GET  /api/route/{route_id}
WS   /ws/rider/{rider_id}
```

---

## 8.2 骑手状态感知模块

### 实现功能

- 存储骑手实时位置。
- 存储骑手当前状态。
- 维护骑手当前执行步骤。
- 为 Agent 提供实时上下文。

### 技术栈

```text
FastAPI
Redis
PostgreSQL/PostGIS
```

### 状态结构

```json
{
  "rider_id": "rider_001",
  "current_location": {
    "lat": 39.908,
    "lng": 116.397
  },
  "status": "delivering",
  "current_route_id": "route_001",
  "current_step_index": 2,
  "updated_at": "2026-04-27 18:30:00"
}
```

### 交互流程

```text
骑手端每 3-5 秒上报位置
    ↓
写入 Redis
    ↓
更新当前 ETA
    ↓
判断是否偏航
    ↓
必要时触发 ROUTE_DEVIATED 事件
```

---

## 8.3 订单状态管理模块

### 实现功能

- 查询骑手当前任务池。
- 维护订单状态。
- 维护商家取餐点和用户配送点。
- 维护预计出餐时间和承诺送达时间。
- 将订单状态变化转换为事件。

### 技术栈

```text
FastAPI
PostgreSQL
Redis
```

### 订单状态

```text
ASSIGNED
WAITING_PICKUP
PICKED_UP
DELIVERING
COMPLETED
CANCELLED
```

### 订单结构

```json
{
  "order_id": "order_101",
  "rider_id": "rider_001",
  "merchant_id": "merchant_001",
  "merchant_name": "喜茶国贸店",
  "pickup_location": {
    "lat": 39.909,
    "lng": 116.398
  },
  "delivery_location": {
    "lat": 39.915,
    "lng": 116.402
  },
  "estimated_ready_time": "2026-04-27 18:35:00",
  "promise_delivery_time": "2026-04-27 18:58:00",
  "status": "WAITING_PICKUP"
}
```

---

## 8.4 Agent 编排模块

### 实现功能

Agent 编排模块是系统核心，负责将骑手状态、订单状态、异常事件、工具调用和路线规划串成一个完整决策流。

### 技术栈

```text
LangGraph
LangChain
ReAct
RePlan
Plan-and-Execute
Function Calling
Redis Checkpoint
Pydantic
```

### Agent 状态定义

```json
{
  "rider_state": {},
  "active_orders": [],
  "current_route": {},
  "event": {},
  "tool_observations": {},
  "risk_result": {},
  "sop_context": "",
  "replan_result": {},
  "decision": {},
  "messages": []
}
```

### LangGraph 状态流

```text
START
  ↓
LoadContextNode
  ↓
ReactToolNode
  ↓
ExceptionUnderstandingNode
  ↓
RiskCheckNode
  ↓
NeedReplan?
  ├── Yes → RePlanNode → RouteValidateNode
  └── No  → KeepCurrentRouteNode
  ↓
NeedSOP?
  ├── Yes → SOPRAGNode
  └── No
  ↓
GenerateSuggestionNode
  ↓
PushResultNode
  ↓
END
```

### 节点职责

#### LoadContextNode

读取骑手状态、订单池、当前路线、最近事件。

#### ReactToolNode

使用 ReAct 调用工具获取事实信息：

```text
订单剩余时间
商家出餐状态
当前位置到各点耗时
天气风险
当前路线是否偏航
```

#### ExceptionUnderstandingNode

将骑手上报或系统监听到的异常转换为结构化事件。

#### RiskCheckNode

计算每个订单的超时风险。

#### RePlanNode

根据异常类型选择局部修复、订单插入或全量重规划。

#### SOPRAGNode

异常涉及平台规则时，检索配送 SOP。

#### GenerateSuggestionNode

生成骑手能直接执行的简洁建议。

#### PushResultNode

将路线、风险和建议推送到前端。

---

## 8.5 ReAct 工具调用模块

### 实现功能

让 Agent 在决策前主动调用工具，而不是凭空生成建议。

### 技术栈

```text
LangChain Tools
MCP
Skills
Function Calling
JSON Schema
```

### ReAct 示例

```text
Thought:
骑手反馈商家 B 还要等 12 分钟，需要判断是否继续等待。

Action:
调用 order_skill.get_active_orders(rider_id)

Observation:
订单 A 已取餐，剩余送达时间 13 分钟。
订单 B 未取餐，商家预计 12 分钟后出餐。

Action:
调用 map_skill.get_travel_time(current_location, order_A_delivery_location)

Observation:
当前位置到订单 A 用户地址预计 8 分钟。

Decision:
不建议继续等待商家 B，先配送订单 A。
```

---

## 8.6 MCP + Skills 工具层

### 实现功能

将外部业务能力封装为标准工具，供 Agent 统一调用。

### 技术栈

```text
MCP
FastAPI
LangChain Tool
Pydantic Schema
```

### 地图 Skill

#### 功能

```text
查询点到点距离
查询点到点预计耗时
查询多点路线轨迹
判断是否偏航
```

#### 方法

```text
get_travel_time(origin, destination)
get_distance(origin, destination)
get_route_polyline(points)
check_route_deviation(current_location, route_polyline)
```

---

### 订单 Skill

#### 功能

```text
查询骑手当前订单池
查询订单状态
查询订单剩余送达时间
更新订单状态
```

#### 方法

```text
get_active_orders(rider_id)
get_order_status(order_id)
get_order_deadline(order_id)
update_order_status(order_id, status)
```

---

### 商家 Skill

#### 功能

```text
查询商家预计出餐时间
查询商家是否延迟
查询商家位置
```

#### 方法

```text
get_prepare_status(order_id)
get_estimated_ready_time(order_id)
get_merchant_location(merchant_id)
```

---

### 路线规划 Skill

#### 功能

对接底层路线规划引擎。  
比赛阶段可以用 OR-Tools 或启发式搜索模拟，美团真实场景中可以替换为平台已有路线规划服务。

#### 方法

```text
plan_route(rider_state, active_orders)
replan_route(rider_state, active_orders, locked_steps, event)
validate_route(route_plan)
```

---

### 天气 Skill

#### 功能

```text
查询当前位置天气
判断是否影响配送耗时
生成天气风险系数
```

#### 方法

```text
get_current_weather(location)
get_weather_risk(location)
```

---

### SOP Skill

#### 功能

```text
检索配送异常处理规则
检索骑手 SOP
检索平台合规要求
```

#### 方法

```text
search_sop(event_type, query)
```

---

## 8.7 异常事件理解模块

### 实现功能

将非结构化异常描述转为结构化事件，供后续重规划使用。

### 技术栈

```text
LLM
Prompt Engineering
Pydantic
LangGraph Node
```

### 输入示例

```text
这家店说还要等十几分钟，我要不要先走？
```

### 输出示例

```json
{
  "event_type": "MERCHANT_DELAYED",
  "order_id": "order_102",
  "delay_minutes": 12,
  "severity": "medium",
  "need_replan": true
}
```

### 异常类型

```text
MERCHANT_DELAYED
USER_ADDRESS_CHANGED
USER_UNREACHABLE
COMMUNITY_BLOCKED
ROUTE_DEVIATED
WEATHER_RISK
NEW_ORDER_INSERTED
RIDER_MANUAL_REQUEST
```

---

## 8.8 超时风险判断模块

### 实现功能

对每个订单计算超时风险，并作为 Agent 决策依据。

### 技术栈

```text
Python
规则模型
LightGBM 可选
Redis
```

### 规则模型

```text
risk_score = estimated_arrival_minutes / remaining_delivery_minutes
```

### 风险等级

```text
risk_score < 0.7        低风险
0.7 <= risk_score < 1.0 中风险
risk_score >= 1.0       高风险
```

### 输入

```json
{
  "order_id": "order_101",
  "estimated_arrival_minutes": 12,
  "remaining_delivery_minutes": 15
}
```

### 输出

```json
{
  "order_id": "order_101",
  "risk_score": 0.8,
  "risk_level": "medium"
}
```

---

## 8.9 RePlan 动态重规划模块

### 实现功能

在异常发生后，对未完成路线进行局部修复或重新规划。

### 技术栈

```text
LangGraph RePlan Node
OR-Tools
局部路线修复
启发式搜索
Redis
```

### 重规划策略

#### 策略一：局部修复

适用于商家短暂延迟、单点异常。

```text
保留已完成节点
    ↓
锁定当前正在执行节点
    ↓
仅调整未完成节点顺序
    ↓
返回新路线
```

#### 策略二：先送后取

适用于商家延迟且骑手手中已有餐品。

```text
判断已取订单是否有超时风险
    ↓
若继续等待会导致超时
    ↓
先送已取订单
    ↓
再返回取延迟订单
```

#### 策略三：新订单插入

适用于平台新增顺路订单。

```text
计算新订单取送点
    ↓
尝试插入现有路线不同位置
    ↓
检查是否影响已有订单准时率
    ↓
选择风险最小的位置
```

#### 策略四：全量重算

适用于用户改地址、道路封闭、严重偏航。

```text
以骑手当前位置为新起点
    ↓
保留已完成订单
    ↓
重算所有未完成节点
    ↓
生成新路线
```

---

## 8.10 配送 SOP RAG 模块

### 实现功能

针对异常场景，检索平台配送规则和骑手处理流程，让 Agent 给出合规建议。

### 技术栈

```text
LangChain
RAG
Chroma
Embedding Model
Markdown 文档
```

### 知识库内容

```text
商家出餐延迟处理规则
用户联系不上处理规则
用户改地址处理规则
小区无法进入处理规则
恶劣天气配送规则
订单异常上报规则
```

### 流程

```text
异常事件进入 Agent
    ↓
判断是否需要规则支持
    ↓
调用 SOP Skill
    ↓
RAG 检索相关规则
    ↓
生成合规处理建议
```

### 输出示例

```text
根据配送异常处理规则，商家延迟超过 10 分钟时，建议先在系统内上报延迟。
如果当前已有高风险订单，优先配送已取餐订单，再返回取延迟订单。
```

---

## 8.11 路线规划适配模块

### 实现功能

该模块不作为项目创新重点，只作为 Agent 的底层工具能力。

在比赛 Demo 中，可用 OR-Tools 或启发式算法模拟路线规划。  
在真实业务中，可以替换为美团已有路线规划引擎。

### 技术栈

```text
OR-Tools
Python
启发式搜索
Pydantic
```

### 输入

```json
{
  "rider_state": {},
  "active_orders": [],
  "locked_steps": [],
  "event": {}
}
```

### 输出

```json
{
  "route_id": "route_002",
  "steps": [],
  "total_duration": 35,
  "total_distance": 5200
}
```

### 适配原则

```text
Agent 负责判断是否需要规划、为什么规划、如何解释规划。
路线规划引擎负责计算具体路径和顺序。
```

---

## 8.12 可观测与日志模块

### 实现功能

记录 Agent 的完整决策链路，便于复盘、调试和答辩展示。

### 技术栈

```text
Langfuse
OpenTelemetry
PostgreSQL
Grafana
```

### 记录内容

```text
Agent 输入状态
每次工具调用
工具返回结果
风险判断结果
是否触发 RePlan
重规划前后路线对比
最终建议文本
骑手是否接受建议
订单是否准时完成
```

### 价值

```text
证明 Agent 不是黑盒
支持定位错误决策原因
支持后续优化 Prompt、工具和规则
增强比赛展示效果
```

---

# 9. 数据库设计

## 9.1 rider_state 表

```sql
CREATE TABLE rider_state (
    rider_id VARCHAR PRIMARY KEY,
    current_lat DOUBLE PRECISION,
    current_lng DOUBLE PRECISION,
    status VARCHAR,
    current_route_id VARCHAR,
    current_step_index INT,
    updated_at TIMESTAMP
);
```

---

## 9.2 order_info 表

```sql
CREATE TABLE order_info (
    order_id VARCHAR PRIMARY KEY,
    rider_id VARCHAR,
    merchant_id VARCHAR,
    merchant_name VARCHAR,
    pickup_lat DOUBLE PRECISION,
    pickup_lng DOUBLE PRECISION,
    delivery_lat DOUBLE PRECISION,
    delivery_lng DOUBLE PRECISION,
    estimated_ready_time TIMESTAMP,
    promise_delivery_time TIMESTAMP,
    order_status VARCHAR,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

---

## 9.3 route_plan 表

```sql
CREATE TABLE route_plan (
    route_id VARCHAR PRIMARY KEY,
    rider_id VARCHAR,
    route_steps JSONB,
    total_distance INT,
    total_duration INT,
    risk_result JSONB,
    decision_reason TEXT,
    created_at TIMESTAMP
);
```

---

## 9.4 delivery_event 表

```sql
CREATE TABLE delivery_event (
    event_id VARCHAR PRIMARY KEY,
    rider_id VARCHAR,
    order_id VARCHAR,
    event_type VARCHAR,
    event_detail JSONB,
    handled BOOLEAN,
    created_at TIMESTAMP
);
```

---

## 9.5 agent_trace 表

```sql
CREATE TABLE agent_trace (
    trace_id VARCHAR PRIMARY KEY,
    rider_id VARCHAR,
    route_id VARCHAR,
    input_state JSONB,
    tool_calls JSONB,
    output_decision JSONB,
    created_at TIMESTAMP
);
```

---

## 9.6 Redis Key 设计

```text
rider:state:{rider_id}
rider:orders:{rider_id}
rider:route:{rider_id}
agent:checkpoint:{rider_id}
travel:matrix:{hash}
event:pending:{rider_id}
```

---

# 10. 核心接口设计

## 10.1 查询骑手任务池

```http
GET /api/rider/{rider_id}/tasks
```

### Response

```json
{
  "rider_id": "rider_001",
  "orders": [
    {
      "order_id": "order_101",
      "merchant_name": "喜茶国贸店",
      "status": "WAITING_PICKUP",
      "promise_delivery_time": "2026-04-27 18:58:00"
    }
  ]
}
```

---

## 10.2 创建初始路线规划

```http
POST /api/route/plan
```

### Request

```json
{
  "rider_id": "rider_001"
}
```

### Response

```json
{
  "route_id": "route_001",
  "next_action": "PICKUP",
  "next_location": "喜茶国贸店",
  "steps": [
    {
      "step_order": 1,
      "action": "PICKUP",
      "order_id": "order_101",
      "location_name": "喜茶国贸店",
      "eta_minutes": 6,
      "reason": "该订单已出餐且剩余配送时间较短"
    }
  ],
  "risk_orders": [],
  "decision_reason": "建议先去喜茶取订单 101。"
}
```

---

## 10.3 上报骑手位置

```http
POST /api/rider/location
```

### Request

```json
{
  "rider_id": "rider_001",
  "lat": 39.908,
  "lng": 116.397
}
```

### Response

```json
{
  "success": true,
  "need_replan": false
}
```

---

## 10.4 上报异常事件

```http
POST /api/event/report
```

### Request

```json
{
  "rider_id": "rider_001",
  "order_id": "order_102",
  "event_type": "MERCHANT_DELAYED",
  "message": "商家说还要等 12 分钟"
}
```

### Response

```json
{
  "event_id": "event_001",
  "need_replan": true,
  "message": "已触发路线重规划"
}
```

---

## 10.5 动态重规划

```http
POST /api/route/replan
```

### Request

```json
{
  "rider_id": "rider_001",
  "event_id": "event_001"
}
```

### Response

```json
{
  "route_id": "route_002",
  "replan_reason": "商家出餐延迟，继续等待会导致订单 101 超时风险升高。",
  "next_action": "DELIVER",
  "next_location": "金地中心 A 座",
  "steps": [],
  "decision_reason": "建议先配送已取订单 101，再返回取订单 102。"
}
```

---

## 10.6 WebSocket 推送消息

```json
{
  "type": "ROUTE_UPDATED",
  "payload": {
    "route_id": "route_002",
    "steps": [],
    "decision_reason": "已重新规划路线，建议先送订单 101。"
  }
}
```

---

# 11. Agent Prompt 设计

## 11.1 异常理解 Prompt

```text
你是外卖配送异常理解助手。
请将骑手输入的自然语言异常描述转换为结构化事件。

你需要输出 JSON：
{
  "event_type": "...",
  "delay_minutes": null,
  "need_replan": true/false,
  "severity": "low|medium|high",
  "reason": "..."
}

可选 event_type：
MERCHANT_DELAYED
USER_ADDRESS_CHANGED
USER_UNREACHABLE
COMMUNITY_BLOCKED
ROUTE_DEVIATED
WEATHER_RISK
RIDER_MANUAL_REQUEST
```

---

## 11.2 重规划决策 Prompt

```text
你是外卖骑手配送执行 Agent。
你不能直接编造路线，必须基于工具返回的订单、地图、商家、风险结果进行判断。

请根据当前状态判断：
1. 是否需要重规划
2. 应采用局部修复、先送后取、新订单插入还是全量重算
3. 哪些订单存在超时风险
4. 给骑手的下一步建议是什么

输出 JSON：
{
  "need_replan": true/false,
  "replan_strategy": "...",
  "risk_orders": [],
  "next_action": "...",
  "decision_reason": "..."
}
```

---

## 11.3 骑手建议生成 Prompt

```text
你是骑手配送助手。
请将系统决策转换为简洁、明确、可执行的骑手提示。

要求：
1. 不超过 80 字
2. 先说下一步动作
3. 再说明关键原因
4. 不使用复杂术语
5. 如果有风险，明确指出风险订单
```

---

# 12. 核心业务流程

## 12.1 初始路线规划流程

```text
骑手进入配送页面
    ↓
前端请求骑手任务池
    ↓
后端读取骑手当前位置和当前订单
    ↓
Agent 调用订单、商家、地图工具
    ↓
风险模块计算每单风险
    ↓
路线规划 Skill 生成初始路线
    ↓
Agent 生成决策解释
    ↓
前端展示地图、时间轴和建议
```

---

## 12.2 商家延迟处理流程

```text
骑手上报商家延迟
    ↓
异常理解节点解析延迟分钟数
    ↓
Agent 调用订单工具查看其他订单状态
    ↓
Agent 调用地图工具计算先送已取订单耗时
    ↓
风险模块判断继续等待是否导致超时
    ↓
如果风险升高，触发 RePlan
    ↓
路线改为先送后取
    ↓
前端更新路线
```

---

## 12.3 用户改地址处理流程

```text
用户修改收货地址
    ↓
订单状态服务生成 USER_ADDRESS_CHANGED 事件
    ↓
Agent 读取新地址
    ↓
地图 Skill 重新计算耗时
    ↓
判断当前路线是否仍可行
    ↓
如果不可行，触发全量重算
    ↓
推送新路线和风险提示
```

---

## 12.4 骑手偏航处理流程

```text
骑手持续上报位置
    ↓
地图 Skill 判断偏离原路线
    ↓
若偏航距离超过阈值
    ↓
生成 ROUTE_DEVIATED 事件
    ↓
Agent 以当前位置为新起点
    ↓
对剩余订单重新规划
    ↓
前端刷新路线
```

---

## 12.5 新订单插入流程

```text
骑手接到新订单
    ↓
订单服务生成 NEW_ORDER_INSERTED 事件
    ↓
Agent 调用路线规划 Skill 尝试插入
    ↓
判断是否影响已有订单准时率
    ↓
若风险可控，则插入路线
    ↓
若风险过高，则给出不建议插入的解释
```

---

## 12.6 用户联系不上处理流程

```text
骑手上报用户联系不上
    ↓
异常理解节点识别 USER_UNREACHABLE
    ↓
SOP RAG 检索异常处理规则
    ↓
Agent 给出合规处理建议
    ↓
若需要等待，更新预计延迟
    ↓
风险模块重新计算其他订单风险
    ↓
必要时触发 RePlan
```

---

# 13. 路线输出数据结构

```json
{
  "route_id": "route_002",
  "rider_id": "rider_001",
  "status": "ACTIVE",
  "next_action": "DELIVER",
  "next_location": {
    "name": "金地中心 A 座",
    "lat": 39.915,
    "lng": 116.402
  },
  "steps": [
    {
      "step_order": 1,
      "action": "DELIVER",
      "order_id": "order_101",
      "location_name": "金地中心 A 座",
      "eta_minutes": 8,
      "risk_level": "medium",
      "reason": "该订单已取餐且剩余送达时间最短"
    },
    {
      "step_order": 2,
      "action": "PICKUP",
      "order_id": "order_102",
      "location_name": "麦当劳建国门店",
      "eta_minutes": 10,
      "risk_level": "low",
      "reason": "商家预计此时已出餐"
    }
  ],
  "risk_orders": [
    {
      "order_id": "order_101",
      "risk_level": "medium",
      "reason": "剩余时间较短"
    }
  ],
  "decision_reason": "建议先配送订单 101，再返回取订单 102。因为订单 102 商家仍需等待，而订单 101 已取餐且剩余时间较短。"
}
```

---

# 14. MVP 实现步骤

## 第一步：搭建 Mock 数据

### 需要准备

```text
1 个骑手
3 个订单
3 个商家
3 个用户地址
点到点耗时矩阵
3 类异常事件
```

### Mock 场景

```text
骑手当前位置：国贸地铁站

订单 A：
商家：喜茶国贸店
用户：金地中心 A 座
状态：已出餐
剩余送达时间：18 分钟

订单 B：
商家：麦当劳建国门店
用户：SOHO B 座
状态：未出餐
预计 12 分钟后出餐
剩余送达时间：35 分钟

订单 C：
商家：咖啡店
用户：华贸公寓
状态：已出餐
剩余送达时间：42 分钟
```

---

## 第二步：实现后端基础接口

### 必须实现

```text
GET  /api/rider/{rider_id}/tasks
POST /api/route/plan
POST /api/event/report
POST /api/route/replan
WS   /ws/rider/{rider_id}
```

### 目标

前端能获取订单、生成路线、上报异常、接收重规划结果。

---

## 第三步：实现路线规划 Skill

### MVP 策略

不追求复杂全局最优，先实现可解释的启发式路线：

```text
1. 已取餐订单优先考虑送达
2. 高风险订单优先处理
3. 未出餐订单如果等待时间过长，则暂不前往
4. 顺路订单可以插入
5. 每次异常只重排未完成节点
```

### 输出

```text
route_steps
risk_orders
decision_reason
```

---

## 第四步：实现 Agent LangGraph

### 节点顺序

```text
LoadContextNode
ReactToolNode
ExceptionUnderstandingNode
RiskCheckNode
RePlanNode
SOPRAGNode
GenerateSuggestionNode
PushResultNode
```

### 目标

系统能根据不同异常自动走不同决策路径。

---

## 第五步：实现前端页面

### 页面组成

```text
配送任务看板
地图路线展示
配送时间轴
Agent 建议卡片
异常上报按钮
```

### 目标

可以完整演示：

```text
初始规划 → 异常上报 → Agent 重规划 → 前端路线更新
```

---

## 第六步：接入 Langfuse

### 记录内容

```text
用户/骑手输入
Agent 状态
工具调用
重规划判断
最终建议
```

### 目标

答辩时可展示 Agent 决策链路。

---

# 15. Demo 演示脚本

## 15.1 初始规划

```text
骑手当前有 3 个订单。
系统读取订单和骑手位置后，生成初始路线：

1. 取订单 A
2. 送订单 A
3. 取订单 C
4. 送订单 C
5. 取订单 B
6. 送订单 B

Agent 解释：
订单 A 已出餐且剩余时间最短，优先处理；
订单 B 商家还需等待，因此暂不优先前往。
```

---

## 15.2 商家延迟异常

```text
骑手点击：商家 B 出餐延迟 12 分钟

Agent 判断：
继续等待 B 会导致已取订单 A 超时风险升高。

系统重规划：
先送 A，再取 C，最后返回取 B。

前端变化：
地图路线刷新，时间轴更新，Agent 建议卡片展示原因。
```

---

## 15.3 用户联系不上异常

```text
骑手点击：用户联系不上

Agent 调用 SOP RAG：
检索用户无法联系处理流程。

系统建议：
先通过 App 内消息联系用户，等待 3 分钟；
若仍无响应，发起异常上报；
同时系统评估其他订单风险，必要时调整后续路线。
```

---

## 15.4 新订单插入

```text
系统模拟新订单 D 分配给骑手。

Agent 判断：
D 的商家和当前路线顺路，但送达点绕行较远。

系统输出：
不建议插入当前路线，因为会使订单 A 超时风险升高。
```

---

# 16. 评估指标

## 16.1 业务指标

```text
订单准时率
平均配送时长
平均等餐时间
平均绕行距离
异常处理成功率
骑手路线接受率
```

## 16.2 Agent 指标

```text
工具调用成功率
异常识别准确率
重规划触发准确率
高风险订单识别准确率
决策解释可读性
SOP 检索命中率
```

## 16.3 系统指标

```text
路线规划接口响应时间
重规划响应时间
WebSocket 推送延迟
Redis 缓存命中率
Agent 平均执行耗时
```

---

# 17. 项目亮点

## 17.1 不是替代路线算法，而是增强配送执行

本项目不与美团已有路线规划能力竞争，而是将其作为底层工具。  
Agent 的重点是处理配送执行过程中的动态异常、风险判断和人机协同决策。

## 17.2 Agent 控制规划流程

系统通过 LangGraph 将状态感知、工具调用、风险判断、重规划、SOP 检索和建议生成串成可控流程，避免 LLM 黑盒输出。

## 17.3 ReAct 获取事实，RePlan 处理变化

Agent 决策前通过 ReAct 调用工具获取事实；异常发生后通过 RePlan 对剩余路线进行局部修复或全量重算。

## 17.4 MCP + Skills 工具化扩展

地图、订单、商家、天气、路线规划、SOP 均封装成 Skill，并通过 MCP 统一接入，方便后续扩展真实业务服务。

## 17.5 SOP RAG 提升异常处理能力

面对用户联系不上、小区无法进入、商家长时间未出餐等非路径问题，Agent 可以检索规则知识库，给出合规处理建议。

## 17.6 可观测决策链路

通过 Langfuse 记录 Agent 每一步工具调用和决策原因，让系统具备可解释性和可复盘能力。

---

# 18. 最终系统形态

```text
骑手不是只看到一条导航路线，
而是获得一个配送执行助手：

它知道当前有哪些订单；
知道哪个商家还没出餐；
知道哪个订单快超时；
知道什么情况下该先送后取；
知道异常时该查什么规则；
知道什么时候该重新规划；
还能把原因用简单的话告诉骑手。
```

本系统最终形成一个完整闭环：

```text
感知配送状态
    ↓
调用工具获取事实
    ↓
判断风险和异常
    ↓
调用路线规划能力
    ↓
生成可解释执行建议
    ↓
实时推送给骑手
    ↓
执行中持续监听变化
    ↓
异常触发动态重规划
    ↓
沉淀日志用于优化
```
