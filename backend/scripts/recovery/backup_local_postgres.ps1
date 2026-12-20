# Read-only backup of the local PostgreSQL 18 database. pg_dump asks for the password itself;
# nothing is stored and no database content is changed.
param(
    [string]$User = "postgres",
    [string]$Database = "citybuddy",
    [int]$Port = 5432,
    [string]$Destination = (Join-Path $PSScriptRoot "..\..\..\..\citybuddy-db-backups")
)
$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\PostgreSQL\18\bin"
$folder = New-Item -ItemType Directory -Path (Join-Path $Destination ("local-pg18-" + (Get-Date -Format "yyyyMMdd-HHmmss")))
$file = Join-Path $folder.FullName "local-pg18-$Database.dump"
& "$bin\pg_dump.exe" -h localhost -p $Port -U $User -d $Database -Fc --no-owner --no-privileges -f $file
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed. No backup was made." }
& "$bin\pg_restore.exe" --list $file | Out-Null
if ($LASTEXITCODE -ne 0) { throw "The backup file cannot be read." }
Get-FileHash $file -Algorithm SHA256 | Select-Object Path, Hash | Format-List
