# AIWrite Web 前端启动脚本
# 确保在 web/frontend 目录下运行

Write-Host "🚀 启动 AIWrite Web 前端..." -ForegroundColor Green

# 切换到前端目录
Set-Location $PSScriptRoot\frontend

# 检查 node_modules
if (-not (Test-Path "node_modules")) {
    Write-Host "⚠️  依赖未安装，正在安装..." -ForegroundColor Yellow
    npm install
    Write-Host "✅ 依赖安装完成" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "🎉 正在启动前端开发服务器..." -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Gray
Write-Host ""

# 启动服务
npm run dev
