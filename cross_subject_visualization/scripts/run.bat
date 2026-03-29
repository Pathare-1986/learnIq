@echo off
cd /d "%~dp0.."
echo Starting local web server at http://localhost:8000/web/index.html
python -m http.server 8000
