param(
  [string]$Host = "127.0.0.1",
  [int]$Port = 8000
)

$env:STORAGE_AUDIT_HOST = $Host
$env:STORAGE_AUDIT_PORT = "$Port"
python -m app.main
