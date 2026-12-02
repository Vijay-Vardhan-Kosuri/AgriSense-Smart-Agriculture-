# Launch AgriSense Intelligence Backend & Frontend Servers
$root = Split-Path -Parent $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python manage.py runserver 127.0.0.1:8088"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm.cmd run dev -- --host 127.0.0.1 --port 5180"
Write-Host "Backend:  http://127.0.0.1:8088/api/docs/"
Write-Host "Frontend: http://127.0.0.1:5180/"
