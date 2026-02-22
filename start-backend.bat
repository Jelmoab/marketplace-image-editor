@echo off
echo Starting Marketplace Image Editor Backend...
cd backend
call venv\Scripts\activate
echo.
echo Backend server starting at http://localhost:8000
echo API docs available at http://localhost:8000/docs
echo.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
