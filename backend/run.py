"""
run.py - Entry point for the Banking AI Agent application.
Starts the FastAPI server using uvicorn.
"""
import uvicorn

if __name__ == "__main__":
    # Launch the FastAPI app defined in app/main.py
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,   # Enable auto-reload during development
    )
