# Create MySQL database/user for ECD Waste Management Database (Windows)
# Usage:
#   .\scripts\setup_mysql.ps1 -RootPassword "your-mysql-root-password"
# Optional:
#   .\scripts\setup_mysql.ps1 -RootPassword "..." -DbPassword "custom-app-password"

param(
    [Parameter(Mandatory = $true)]
    [string]$RootPassword,

    [string]$DbName = 'waste_management_db',
    [string]$DbUser = 'wmdb_user',
    [string]$DbPassword = 'EcdWmdb2026!',
    [string]$DbHost = '127.0.0.1',
    [string]$DbPort = '3306'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot 'backend'
$EnvFile = Join-Path $ProjectRoot '.env'

$MysqlCandidates = @(
    'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe',
    'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe',
    'C:\xampp\mysql\bin\mysql.exe',
    'mysql.exe'
)

$MysqlExe = $null
foreach ($candidate in $MysqlCandidates) {
    if ($candidate -eq 'mysql.exe') {
        $cmd = Get-Command mysql.exe -ErrorAction SilentlyContinue
        if ($cmd) {
            $MysqlExe = $cmd.Source
            break
        }
    } elseif (Test-Path $candidate) {
        $MysqlExe = $candidate
        break
    }
}
if (-not $MysqlExe) {
    throw 'MySQL client not found. Install MySQL Server 8+ or add mysql.exe to PATH.'
}

Write-Host "Using MySQL client: $MysqlExe"

$Sql = @"
CREATE DATABASE IF NOT EXISTS ``$DbName``
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS '$DbUser'@'localhost' IDENTIFIED BY '$DbPassword';
ALTER USER '$DbUser'@'localhost' IDENTIFIED BY '$DbPassword';
GRANT ALL PRIVILEGES ON ``$DbName``.* TO '$DbUser'@'localhost';
FLUSH PRIVILEGES;
"@

try {
    $Sql | & $MysqlExe -u root -p"$RootPassword" --host=127.0.0.1 --port=3306
    if ($LASTEXITCODE -ne 0) {
        throw "MySQL setup failed (exit code $LASTEXITCODE). Check the root password and that MySQL80 service is running."
    }
}
catch {
    throw
}

Write-Host "Database '$DbName' and user '$DbUser' are ready."

if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $ProjectRoot '.env.example') $EnvFile
}

(Get-Content $EnvFile) |
    ForEach-Object {
        if ($_ -match '^DB_ENGINE=') { "DB_ENGINE=mysql" }
        elseif ($_ -match '^DB_NAME=') { "DB_NAME=$DbName" }
        elseif ($_ -match '^DB_USER=') { "DB_USER=$DbUser" }
        elseif ($_ -match '^DB_PASSWORD=') { "DB_PASSWORD=$DbPassword" }
        elseif ($_ -match '^DB_HOST=') { "DB_HOST=$DbHost" }
        elseif ($_ -match '^DB_PORT=') { "DB_PORT=$DbPort" }
        else { $_ }
    } |
    Set-Content -Path $EnvFile -Encoding UTF8

Write-Host ".env updated for MySQL."

Push-Location $BackendDir
try {
    Write-Host "Running migrations..."
    python manage.py migrate

    Write-Host "Seeding development data..."
    python manage.py setup_dev

    Write-Host ""
    Write-Host "MySQL setup complete."
    Write-Host "Restart the Django server, then open http://127.0.0.1:5173"
    Write-Host "Create a superuser if needed: python manage.py createsuperuser"
}
finally {
    Pop-Location
}
