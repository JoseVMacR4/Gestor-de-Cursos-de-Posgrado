$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$frontend = Join-Path $root "frontend"
$uvicorn = Join-Path $root ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $python)) {
    throw "No existe .venv. Crea el entorno e instala las dependencias antes de iniciar."
}

if (-not (Test-Path $uvicorn)) {
    throw "No se encuentra Uvicorn en .venv. Instala las dependencias del backend."
}

if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    throw "No se encuentran las dependencias del frontend. Ejecuta npm install en frontend."
}

$backendProcess = $null
$frontendProcess = $null

try {
    $backendProcess = Start-Process `
        -FilePath $uvicorn `
        -ArgumentList "backend.src.api.app:app --host 127.0.0.1 --port 8000" `
        -WorkingDirectory $root `
        -PassThru `
        -NoNewWindow

    $frontendProcess = Start-Process `
        -FilePath "npm.cmd" `
        -ArgumentList "run dev -- --host 127.0.0.1" `
        -WorkingDirectory $frontend `
        -PassThru `
        -NoNewWindow

    Write-Host "Interfaz: http://127.0.0.1:5173"
    Write-Host "API:     http://127.0.0.1:8000/api/health"
    Write-Host "Pulsa Ctrl+C para detener ambos procesos."

    while (
        -not $backendProcess.HasExited -and
        -not $frontendProcess.HasExited
    ) {
        Start-Sleep -Seconds 1
    }

    if ($backendProcess.HasExited) {
        Write-Warning "El backend se ha detenido."
    }

    if ($frontendProcess.HasExited) {
        Write-Warning "El frontend se ha detenido."
    }
}
finally {
    foreach ($process in @($frontendProcess, $backendProcess)) {
        if ($null -ne $process -and -not $process.HasExited) {
            & taskkill.exe /PID $process.Id /T /F | Out-Null
        }
    }
}
