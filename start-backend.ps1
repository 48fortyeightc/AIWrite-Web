# AIWrite Web 后端启动脚本
# 确保在 web/backend 目录下运行

Write-Host "🚀 启动 AIWrite Web 后端..." -ForegroundColor Green

# 切换到后端目录
Set-Location $PSScriptRoot\backend

# 检查虚拟环境
if (-not (Test-Path "venv")) {
    Write-Host "⚠️  未找到虚拟环境，正在创建..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✅ 虚拟环境创建完成" -ForegroundColor Green
}

# 激活虚拟环境
Write-Host "📦 激活虚拟环境..." -ForegroundColor Cyan
.\venv\Scripts\Activate.ps1

# 检查依赖
Write-Host "📚 检查依赖..." -ForegroundColor Cyan
pip list | Select-String "fastapi" | Out-Null
if (-not $?) {
    Write-Host "⚠️  依赖未安装，正在安装..." -ForegroundColor Yellow
    pip install -r requirements.txt
    Write-Host "✅ 依赖安装完成" -ForegroundColor Green
}

# 检查数据库连接
Write-Host "🔍 检查数据库连接..." -ForegroundColor Cyan
$env:PGPASSWORD = "123123"
$dbCheck = & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -d aiwrite -c "SELECT 1;" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 数据库连接失败，请确保 PostgreSQL 正在运行且数据库 'aiwrite' 已创建" -ForegroundColor Red
    Write-Host "   可以运行: psql -U postgres -c 'CREATE DATABASE aiwrite;'" -ForegroundColor Yellow
    exit 1
}
Write-Host "✅ 数据库连接正常" -ForegroundColor Green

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
Write-Host "🎉 环境检查完成，正在启动后端..." -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📡 API 地址: http://127.0.0.1:8000" -ForegroundColor Yellow
Write-Host "📖 API 文档: http://127.0.0.1:8000/docs" -ForegroundColor Yellow
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Gray
Write-Host ""

# 启动服务
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
