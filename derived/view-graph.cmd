@echo off
setlocal
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Missing Python environment. See derived\README.md for setup.
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0visualize_candidate_graph.py" --open
exit /b %errorlevel%
