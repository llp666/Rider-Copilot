$services = @(
  @{ Name = "intent";          AppDir = "apps/backend/services/intent-service";                Port = 8101 },
  @{ Name = "recall";          AppDir = "apps/backend/services/recall-service";                Port = 8102 },
  @{ Name = "ranking";         AppDir = "apps/backend/services/ranking-service";               Port = 8103 },
  @{ Name = "constraint";      AppDir = "apps/backend/services/constraint-service";            Port = 8104 },
  @{ Name = "replan";          AppDir = "apps/backend/services/replan-service";                Port = 8105 },
  @{ Name = "conversation";    AppDir = "apps/backend/services/conversation-service";          Port = 8200 },
  @{ Name = "observability";   AppDir = "apps/backend/services/observability-service";         Port = 8201 },
  @{ Name = "tool";            AppDir = "apps/backend/services/tool-service";                  Port = 8300 },
  @{ Name = "memory";          AppDir = "apps/backend/services/memory-service";               Port = 8400 },
  @{ Name = "profile";         AppDir = "apps/backend/services/profile-service";               Port = 8401 },
  @{ Name = "orchestrator";    AppDir = "apps/backend/services/agent-orchestrator-service";    Port = 8000 },
  @{ Name = "gateway";         AppDir = "apps/backend/services/gateway-service";               Port = 8080 }
)

foreach ($svc in $services) {
  $title = "nowgo-$($svc.Name)"
  Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "`$host.UI.RawUI.WindowTitle='$title'; uv run uvicorn app.main:app --app-dir `"$($svc.AppDir)`" --reload --port $($svc.Port)"
  )
  Write-Host "Started $title on :$($svc.Port)"
}

Write-Host ""
Write-Host "== NowGo MVP Services =="
Write-Host "  Gateway (unified entry):     http://localhost:8080"
Write-Host "  Orchestrator:                http://localhost:8000"
Write-Host "  Intent / Recall / Ranking:   :8101 / :8102 / :8103"
Write-Host "  Constraint / Replan:         :8104 / :8105"
Write-Host "  Conversation / Observability: :8200 / :8201"
Write-Host "  Tool / Memory / Profile:     :8300 / :8400 / :8401"
