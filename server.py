"""Điểm khởi động cho Hugging Face Spaces (ZeroGPU): chạy FastAPI bằng uvicorn."""
import os

try:
    import spaces

    @spaces.GPU(duration=1)
    def _zerogpu_probe():
        return "ok"
except ImportError:  # local hoặc host khác, không có gói spaces
    spaces = None

from app.main import app  # import trước startup để model được load trước khi ZeroGPU đóng gói torch

if __name__ == "__main__":
    if spaces is not None:
        # Gradio thường tự gọi startup khi launch; ở đây chạy uvicorn trực tiếp nên phải gọi tay.
        from spaces.zero import startup
        from spaces.zero.lifecycle import zerogpu_mode_enabled

        if zerogpu_mode_enabled():
            startup()

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
