# Ejecuta el publicador en la copia dedicada del portatil (C:\publicador): lo usan la tarea programada
# (modo automatico) y el workflow "Publicar jornada" (lanzamiento desde el movil).
#
#   Tarea programada:  powershell -ExecutionPolicy Bypass -NoProfile -File C:\publicador\scripts\publicador.ps1 -Programado
#   Workflow:          ... publicador.ps1 -Id 14041 [-SimularAvisos | -SinAvisos]
#
# Bajo el mutex con nombre Global\fam-publicador (Windows lo libera si el proceso muere):
#   1. actualiza el clon a origin/main (fetch, checkout --force, reset --hard, clean -fd sin -x: conserva
#      correo.json, .avisos/ y .automatico/);
#   2. instala las dependencias solo si requirements.txt ha cambiado;
#   3. ejecuta python -m fam.
# La programada no espera: si hay otra publicacion en curso, se omite y sale bien. La manual espera hasta
# 10 minutos. En modo programado la salida va a .automatico\registro-AAAA-MM-DD.log (se conservan 14 dias).
# Si falla la actualizacion se avisa al servicio tecnico con python -m fam --informar-fallo.
#
# PowerShell lee el script entero antes de ejecutarlo: si la actualizacion lo cambia, el cambio se aplica
# en la ejecucion siguiente. Solo caracteres ASCII: Windows PowerShell 5.1 lee los .ps1 sin BOM como ANSI.

[CmdletBinding()]
param(
    [switch]$Programado,
    [string]$Id = "",
    [switch]$SimularAvisos,
    [switch]$SinAvisos,
    [string]$Raiz = "",
    [string]$Python = "",
    [string]$Mutex = "Global\fam-publicador",
    [int]$EsperaSegundos = 600,
    [int]$DiasRegistro = 14
)

$ErrorActionPreference = 'Continue'   # git y python escriben en stderr sin que sea un error
$env:PYTHONUTF8 = "1"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

# En 5.1, $PSScriptRoot aun no tiene valor al evaluar los valores por defecto de param().
if (-not $Raiz) { $Raiz = Split-Path -Parent $PSScriptRoot }
if (-not $Python) { $Python = Join-Path $Raiz ".venv\Scripts\python.exe" }
$dirEstado = Join-Path $Raiz ".automatico"
$registro = $null
if ($Programado) {
    New-Item -ItemType Directory -Force $dirEstado | Out-Null
    $registro = Join-Path $dirEstado ("registro-{0:yyyy-MM-dd}.log" -f (Get-Date))
}

function Escribir([string]$texto) {
    # Write-Host y no Write-Output: lo escrito no debe mezclarse con el valor que devuelve Ejecutar.
    if ($registro) { Add-Content -Path $registro -Value $texto -Encoding UTF8 } else { Write-Host $texto }
}

function Ejecutar {
    # Ejecuta un programa y lleva su salida (stdout y stderr) a la salida o al registro. Devuelve el codigo.
    param([string]$programa, [string[]]$argumentos)
    & $programa @argumentos 2>&1 | ForEach-Object { Escribir ("$_") }
    return $LASTEXITCODE
}

if (-not $Programado) {
    if ($Id -notmatch '\A[0-9]+\z') { Write-Error 'El id debe contener solo digitos.'; exit 1 }
    if ($SimularAvisos -and $SinAvisos) { Write-Error 'Opciones de avisos excluyentes.'; exit 1 }
}

Escribir ("==== {0:yyyy-MM-dd HH:mm:ss} {1} (PID {2})" -f (Get-Date), $(if ($Programado) { 'pasada programada' } else { "lanzamiento manual de $Id" }), $PID)

# --- una sola publicacion a la vez ----------------------------------------------------------------------
$cerrojo = New-Object System.Threading.Mutex($false, $Mutex)
$tengo = $false
try {
    try {
        $tengo = $cerrojo.WaitOne($(if ($Programado) { 0 } else { $EsperaSegundos * 1000 }))
    } catch [System.Threading.AbandonedMutexException] {
        $tengo = $true   # la ejecucion anterior termino de forma abrupta: el mutex pasa a esta
        Escribir "La ejecucion anterior termino de forma abrupta; se continua."
    }
    if (-not $tengo) {
        if ($Programado) {
            Escribir "Hay otra publicacion en curso: se omite esta pasada."
            exit 0
        }
        Escribir "ERROR: sigue habiendo otra publicacion en curso tras $EsperaSegundos s; no se publica."
        exit 1
    }

    Set-Location $Raiz

    # --- 1. actualizar el clon ------------------------------------------------------------------------
    $pasos = @(
        @('fetch', 'origin', 'main'),
        @('checkout', '--force', 'main'),
        @('reset', '--hard', 'origin/main'),
        @('clean', '-fd')                     # sin -x: no toca correo.json, .avisos/ ni .automatico/
    )
    foreach ($paso in $pasos) {
        $codigo = Ejecutar 'git' $paso
        if ($codigo -ne 0) {
            $detalle = "git $($paso -join ' ') ha terminado con el codigo $codigo"
            Escribir "ERROR: no se ha podido actualizar el clon: $detalle"
            $avisar = @('-m', 'fam', '--informar-fallo', 'actualizacion', '--detalle', $detalle)
            $codigoAviso = Ejecutar $Python $avisar
            if ($codigoAviso -ne 0) { Escribir "ERROR: no se ha podido avisar al servicio tecnico (codigo $codigoAviso)." }
            exit 1
        }
    }
    $env:PATH = (Join-Path $Raiz '.venv\Scripts') + ';' + $env:PATH   # git filter-repo del entorno virtual

    # --- 2. dependencias, solo si requirements.txt ha cambiado ------------------------------------------
    $huella = (Get-FileHash -Algorithm SHA256 (Join-Path $Raiz 'requirements.txt')).Hash
    $rutaHuella = Join-Path $dirEstado 'requirements.sha256'
    $anterior = if (Test-Path $rutaHuella) { (Get-Content $rutaHuella -Raw).Trim() } else { '' }
    if ($huella -ne $anterior) {
        Escribir "requirements.txt ha cambiado: se instalan las dependencias."
        $codigo = Ejecutar $Python @('-m', 'pip', 'install', '--quiet', '-r', 'requirements.txt', 'git-filter-repo')
        if ($codigo -ne 0) {
            Escribir "ERROR: no se han podido instalar las dependencias (codigo $codigo)."
            Ejecutar $Python @('-m', 'fam', '--informar-fallo', 'actualizacion', '--detalle',
                               "pip install ha terminado con el codigo $codigo") | Out-Null
            exit 1
        }
        New-Item -ItemType Directory -Force $dirEstado | Out-Null
        Set-Content -Path $rutaHuella -Value $huella -Encoding ASCII
    }

    # --- 3. publicar ------------------------------------------------------------------------------------
    if ($Programado) {
        $argumentos = @('-m', 'fam', '--descubrir', '--programado', '--publicar')
    } else {
        $url = "https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/$Id/index.html"
        $argumentos = @('-m', 'fam', $url, '--publicar')
        if ($SimularAvisos) { $argumentos += '--simular-avisos' }
        if ($SinAvisos) { $argumentos += '--sin-avisos' }
    }
    $codigo = Ejecutar $Python $argumentos
    Escribir ("==== fin {0:HH:mm:ss}, codigo {1}" -f (Get-Date), $codigo)
    exit $codigo
}
finally {
    if ($tengo) { $cerrojo.ReleaseMutex() }
    $cerrojo.Dispose()
    if ($registro) {
        # Registros de mas de $DiasRegistro dias.
        $limite = (Get-Date).Date.AddDays(-$DiasRegistro)
        Get-ChildItem -Path $dirEstado -Filter 'registro-*.log' -ErrorAction SilentlyContinue |
            Where-Object { $_.LastWriteTime -lt $limite } | Remove-Item -Force -ErrorAction SilentlyContinue
    }
}
