# RHDS PostgreSQL Backup & Restore Helper (Windows PowerShell)
param(
    [Parameter(Mandatory=$true)][ValidateSet("backup", "restore")]$Action,
    [string]$DbName = "rhds_central",
    [string]$User = "postgres",
    [string]$HostName = "localhost",
    [int]$Port = 5432,
    [string]$FilePath = ".\backups\rhds_backup.sql"
)

$PgBin = "C:\Program Files\PostgreSQL\18\bin"

if ($Action -eq "backup") {
    New-Item -ItemType Directory -Force -Path (Split-Path $FilePath) | Out-Null
    & "$PgBin\pg_dump.exe" -h $HostName -p $Port -U $User -F p -f $FilePath $DbName
    Write-Host "Backup completed: $FilePath"
} elseif ($Action -eq "restore") {
    & "$PgBin\psql.exe" -h $HostName -p $Port -U $User -d $DbName -f $FilePath
    Write-Host "Restore completed from: $FilePath"
}
