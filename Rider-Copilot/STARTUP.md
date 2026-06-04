# 本地启动顺序（PowerShell）— Rider Copilot

```powershell
# 0) 仓库根目录
Set-Location d:\Agent\NowGo_AI
```

```powershell
# 1) 清理占用端口（3000/8100/8601/8602/8603/8604/8605/8606）
$ports = 3000,8100,8601,8602,8603,8604,8605,8606
foreach($p in $ports){
  Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique |
    ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
}
```

```powershell
# 2) 终端A：agent-orchestrator-service（8100）
cd apps\backend\services\agent-orchestrator-service
uv run uvicorn app.main:app --host 127.0.0.1 --port 8100
```

```powershell
# 3) 终端B：MCP map_server（8601）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.map_server.main:app --host 127.0.0.1 --port 8601
```

```powershell
# 4) 终端C：MCP order_server（8602）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.order_server.main:app --host 127.0.0.1 --port 8602
```

```powershell
# 5) 终端D：MCP merchant_server（8603）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.merchant_server.main:app --host 127.0.0.1 --port 8603
```

```powershell
# 6) 终端E：MCP weather_server（8604）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.weather_server.main:app --host 127.0.0.1 --port 8604
```

```powershell
# 7) 终端F：MCP route_server（8605）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.route_server.main:app --host 127.0.0.1 --port 8605
```

```powershell
# 8) 终端G：MCP sop_server（8606）
Set-Location d:\Agent\NowGo_AI
uv run uvicorn mcp_servers.sop_server.main:app --host 127.0.0.1 --port 8606
```

```powershell
# 9) 终端H：frontend（3000）
cd apps\frontend
npm install
npm run dev
```

在 `apps/frontend/.env`（或仓库根 `.env` 中若你通过工具注入到 Vite）可配置 `VITE_AMAP_KEY`：填写后在「路线地图」页使用高德 JS SDK 绘制折线与站点；留空则仍为本地 SVG 示意，不依赖外网脚本。

在仓库根 `.env` 可配置 `NOWGO_LANGFUSE_PUBLIC_KEY` / `NOWGO_LANGFUSE_SECRET_KEY`（及可选 `NOWGO_LANGFUSE_HOST`）：编排器在 `POST /api/route/plan` 与 `POST /api/route/replan` 成功后会向 Langfuse 上报一条精简 trace；未配置则跳过。

在仓库根 `.env` 配置 `NOWGO_AMAP_KEY`（可复用前端同一 Key）：`map_server` 与 `weather_server` 会优先调用高德 Web API 获取真实路程耗时、地理编码和天气；网络或限流失败时自动回退到本地兜底值。

在仓库根 `.env` 可配置异常知识库向量检索：
- `NOWGO_EXCEPTION_KB_BACKEND=pgvector`：启用 PostgreSQL + pgvector 作为异常事件沉淀存储（推荐）。
- `NOWGO_EXCEPTION_KB_MIN_SIMILARITY=0.4`：低于阈值的历史召回不参与决策。
- `NOWGO_OPENAI_API_KEY`（可选）+ `NOWGO_EMBEDDING_MODEL`：使用远程 embedding；未配置时自动回退到本地 hash embedding。

若使用 `pgvector`，先在 Postgres 执行一次：
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

```powershell
# 10) 接口检查（新终端）
Invoke-WebRequest -Uri "http://127.0.0.1:8100/healthz" -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest -Uri "http://127.0.0.1:8100/api/rider/rider_001/tasks" -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest -Uri "http://127.0.0.1:8601/healthz" -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest -Uri "http://127.0.0.1:8606/healthz" -UseBasicParsing | Select-Object -ExpandProperty Content
```

```powershell
# 11) 第一阶段闭环（新终端）
Invoke-WebRequest -Uri "http://127.0.0.1:8100/api/route/plan" -Method POST -ContentType "application/json" -Body '{"rider_id":"rider_001"}' -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest -Uri "http://127.0.0.1:8100/api/event/report" -Method POST -ContentType "application/json" -Body '{"rider_id":"rider_001","order_id":"order_102","event_type":"MERCHANT_DELAYED","message":"商家还要等12分钟"}' -UseBasicParsing | Select-Object -ExpandProperty Content
```

```powershell
# 12) 轻量重规划接口（建议反馈触发）
Invoke-WebRequest -Uri "http://127.0.0.1:8100/api/route/quick-replan" -Method POST -ContentType "application/json" -Body '{"rider_id":"rider_001","order_id":"order_101","reason":"根据建议反馈触发轻量重规划"}' -UseBasicParsing | Select-Object -ExpandProperty Content
```

## 第一阶段验收清单

- 能看到任务池、地图路线、时间轴、Agent 建议、异常上报页面闭环。
- `EVENT_REPORTED -> REPLAN_TRIGGERED -> ROUTE_UPDATED` WebSocket 事件顺序正确。
- 建议反馈（确认/忽略/反馈问题）可写入并在任务池展示最近反馈。
- 连续 `IGNORE` 会返回策略提示，并可触发“轻量重规划”。
- `POST /api/route/quick-replan` 返回 `status=replanned` 且推送 `QUICK_REPLAN_REQUESTED`、`REPLAN_TRIGGERED`、`ROUTE_UPDATED`。

## 第二阶段（实时动态推理）验证

- 在调度台触发“生成初始规划”或“异常重规划”后，页面会出现“实时动态推理流”卡片。
- WebSocket 除业务事件外，还会推送：
  - `REASONING_STARTED`
  - 多条 `REASONING_STEP`
  - `REASONING_COMPLETED`
- 推理流内容应包含：上下文摘要、风险评估、策略判断、决策理由。
