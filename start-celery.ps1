# AIWrite Web Celery Worker 启动脚本
# 确保在 web/backend 目录下运行

Write-Host "🚀 启动 AIWrite Celery Worker..." -ForegroundColor Green

# 切换到后端目录
Set-Location $PSScriptRoot\backend

# 激活虚拟环境
Write-Host "📦 激活虚拟环境..." -ForegroundColor Cyan
.\venv\Scripts\Activate.ps1

# 检查 Redis 连接
Write-Host "🔍 检查 Redis 连接..." -ForegroundColor Cyan
$redisService = Get-Service -Name "Redis" -ErrorAction SilentlyContinue
if (-not $redisService -or $redisService.Status -ne "Running") {
    Write-Host "❌ Redis 未运行，请启动 Redis 服务" -ForegroundColor Red
    Write-Host "   可以运行: net start Redis" -ForegroundColor Yellow
    exit 1
}
Write-Host "✅ Redis 连接正常" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "🎉 正在启动 Celery Worker..." -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Gray
Write-Host ""

# 启动 Celery Worker
celery -A app.core.celery_app worker --loglevel=info --pool=solo
