# 审报通 MCP Server 状态检查脚本
# 用法：在 PowerShell 中执行 .\scripts\check-status.ps1

$ErrorActionPreference = "SilentlyContinue"
$scriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$mcpServerDir = Split-Path -Parent $scriptsDir
$projectRoot = Split-Path -Parent $mcpServerDir

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Shenbaotong MCP Server Status Check" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$allOk = $true

# ========== 1. 检查 MCP Server 进程 ==========
Write-Host "[1/6] Checking MCP Server process..." -ForegroundColor Yellow

$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue
$mcpRunning = $false
$mcpPid = $null
$mcpStartTime = $null

foreach ($proc in $pythonProcesses) {
    try {
        $wmiProc = Get-WmiObject Win32_Process -Filter "ProcessId=$($proc.Id)"
        if ($wmiProc -and $wmiProc.CommandLine -like "*server.py*") {
            $mcpRunning = $true
            $mcpPid = $proc.Id
            $mcpStartTime = $proc.StartTime
            break
        }
    } catch {
        # 忽略权限不足的进程
    }
}

if ($mcpRunning) {
    Write-Host "  [OK] MCP Server is running" -ForegroundColor Green
    Write-Host "       PID: $mcpPid"
    Write-Host "       Started at: $mcpStartTime"
} else {
    Write-Host "  [FAIL] MCP Server is NOT running" -ForegroundColor Red
    Write-Host "         Run: .\venv\Scripts\python.exe server.py --transport streamable-http"
    $allOk = $false
}
Write-Host ""

# ========== 2. 检查 8000 端口 ==========
Write-Host "[2/6] Checking port 8000..." -ForegroundColor Yellow

$port8000 = netstat -ano | findstr ":8000" | findstr "LISTENING"
if ($port8000) {
    Write-Host "  [OK] Port 8000 is listening" -ForegroundColor Green
    Write-Host "       $port8000"
} else {
    Write-Host "  [FAIL] Port 8000 is NOT listening" -ForegroundColor Red
    $allOk = $false
}
Write-Host ""

# ========== 3. 本地访问测试 ==========
Write-Host "[3/6] Local access test..." -ForegroundColor Yellow

try {
    $body = @{
        jsonrpc = "2.0"
        id = 1
        method = "tools/list"
    } | ConvertTo-Json
    $response = Invoke-WebRequest -Uri "http://localhost:8000/mcp" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "  [OK] Local MCP endpoint is accessible" -ForegroundColor Green
    Write-Host "       Status code: $($response.StatusCode)"
} catch {
    Write-Host "  [WARN] Local access test (note: HTTP GET returning 405/406 is normal)" -ForegroundColor Yellow
    Write-Host "         Error: $($_.Exception.Message)"
}
Write-Host ""

# ========== 4. 检查 cpolar 进程 ==========
Write-Host "[4/6] Checking cpolar process..." -ForegroundColor Yellow

$cpolarProcesses = Get-Process cpolar -ErrorAction SilentlyContinue
if ($cpolarProcesses) {
    Write-Host "  [OK] cpolar is running" -ForegroundColor Green
    Write-Host "       Process count: $($cpolarProcesses.Count)"
    foreach ($proc in $cpolarProcesses) {
        Write-Host "       PID: $($proc.Id), Started: $($proc.StartTime)"
    }
} else {
    Write-Host "  [FAIL] cpolar is NOT running" -ForegroundColor Red
    Write-Host "         Run: cpolar http 8000"
    $allOk = $false
}
Write-Host ""

# ========== 5. 检查虚拟环境和依赖 ==========
Write-Host "[5/6] Checking virtual env and dependencies..." -ForegroundColor Yellow

$venvPython = Join-Path $mcpServerDir "venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    Write-Host "  [OK] Virtual environment exists" -ForegroundColor Green
    Write-Host "       Path: $venvPython"

    # 检查关键模块
    try {
        $result = & $venvPython -c "import fastmcp; import dotenv; print('ok')" 2>&1
        if ($result -like "*ok*") {
            Write-Host "  [OK] Core dependencies installed (fastmcp, python-dotenv)" -ForegroundColor Green
        } else {
            Write-Host "  [FAIL] Core dependencies missing" -ForegroundColor Red
            $allOk = $false
        }
    } catch {
        Write-Host "  [FAIL] Dependency check failed" -ForegroundColor Red
        Write-Host "         Run: pip install -r requirements.txt"
        $allOk = $false
    }
} else {
    Write-Host "  [FAIL] Virtual environment does NOT exist" -ForegroundColor Red
    Write-Host "         Please create venv and install dependencies first"
    $allOk = $false
}
Write-Host ""

# ========== 6. 检查日志文件 ==========
Write-Host "[6/6] Checking log files..." -ForegroundColor Yellow

$logDir = Join-Path $mcpServerDir "logs"
$logFile = Join-Path $logDir "mcp_server.log"

if (Test-Path $logFile) {
    Write-Host "  [OK] Log file exists" -ForegroundColor Green
    Write-Host "       Path: $logFile"

    $fileInfo = Get-Item $logFile
    Write-Host "       File size: $([math]::Round($fileInfo.Length / 1KB, 2)) KB"
    Write-Host "       Last modified: $($fileInfo.LastWriteTime)"

    # 显示最后 10 行日志
    Write-Host ""
    Write-Host "  Last 10 log lines:" -ForegroundColor Gray
    $lines = Get-Content $logFile -Tail 10
    foreach ($line in $lines) {
        Write-Host "    $line" -ForegroundColor Gray
    }
} else {
    Write-Host "  [WARN] Log file does not exist (may be first run)" -ForegroundColor Yellow
    Write-Host "         Expected path: $logFile"
}
Write-Host ""

# ========== 总结 ==========
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Check Complete" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if ($allOk) {
    Write-Host ""
    Write-Host "  [OK] All basic checks passed" -ForegroundColor Green
    Write-Host ""
    Write-Host "  If still not working, please check:" -ForegroundColor Yellow
    Write-Host "  1. Has cpolar's public URL changed?"
    Write-Host "  2. Is the Coze plugin URL set to the latest cpolar address + /mcp?"
    Write-Host "  3. Check log file for detailed error info"
} else {
    Write-Host ""
    Write-Host "  [FAIL] Issues found, please fix according to the tips above" -ForegroundColor Red
}

Write-Host ""
Write-Host "  Quick fix commands (run in order):" -ForegroundColor Cyan
Write-Host "  1. Start MCP Server: cd $mcpServerDir; .\venv\Scripts\python.exe server.py --transport streamable-http"
Write-Host "  2. Start cpolar: cpolar http 8000"
Write-Host "  3. Update Coze plugin URL to new cpolar address + /mcp"
Write-Host ""
