"""Điểm khởi động cho Hugging Face Spaces (SDK Gradio): chạy FastAPI trên cổng 7860."""
import os
import uvicorn
from app.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
