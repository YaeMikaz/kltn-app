# app/main.py
import os
from statistics import fmean
from typing import List, Optional

from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import get_db, engine
from app.models import SensorReading, Base
from app.schemas import (
    ClassifyResponse,
    ChatRequest,
    ChatResponse,
    SensorIn,
    SensorOut,
)
from app.services import answer as answers
from app.services import rag
from app.services.classifier import CROPS, predict_disease
from app.services.knowledge import find_label
from app.services.prompt import build_system_prompt

Base.metadata.create_all(bind=engine)

app = FastAPI(title="KLTN AI & IoT API")

# Cấu hình CORS để trình duyệt web và thiết bị di động có thể gọi API mà không bị chặn OPTIONS request
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/image/classify", response_model=ClassifyResponse)
async def classify_image(file: UploadFile = File(...), crop: str = "default"):
    """
    Nhận diện bệnh hại trên lá cây bằng mô hình EfficientNet-B0 CNN.
    """
    try:
        if file.content_type not in {"image/jpeg", "image/png", "image/jpg", "application/octet-stream"}:
            raise HTTPException(
                status_code=400,
                detail="Chỉ chấp nhận file ảnh định dạng JPEG hoặc PNG",
            )

        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="File ảnh rỗng")

        if crop not in CROPS:
            raise HTTPException(status_code=400, detail=f"Loại cây không hỗ trợ: {crop}. Hỗ trợ: {sorted(CROPS)}")
        result = predict_disease(image_bytes, crop=crop)
        return ClassifyResponse(**result)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi khi xử lý nhận diện ảnh: {error}",
        ) from error


@app.post("/sensor-data", response_model=SensorOut)
def create_reading(data: SensorIn, db: Session = Depends(get_db)):
    record = SensorReading(**data.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get("/sensor-data/latest", response_model=Optional[SensorOut])
def get_latest(db: Session = Depends(get_db)):
    return db.query(SensorReading).order_by(SensorReading.timestamp.desc()).first()


@app.get("/sensor-data/history", response_model=List[SensorOut])
def get_history(db: Session = Depends(get_db)):
    return db.query(SensorReading).order_by(SensorReading.timestamp.desc()).limit(50).all()


@app.post("/chat", response_model=ChatResponse)
def chat(data: ChatRequest, db: Session = Depends(get_db)):
    # Đánh giá chính xác include_sensors
    should_include = True
    if data.include_sensors is False or str(data.include_sensors).strip().lower() in ("false", "0", "no", "off"):
        should_include = False

    averages = None
    if should_include:
        readings = (
            db.query(SensorReading)
            # Bỏ mẫu độ ẩm 0 % (thiết bị tắt hoặc đầu dò để ngoài đất) để không kéo trung bình xuống
            .filter(SensorReading.moisture > 0)
            .order_by(SensorReading.timestamp.desc())
            .limit(10)
            .all()
        )
        if readings:
            averages = {
                "ec": fmean(reading.ec for reading in readings),
                "moisture": fmean(reading.moisture for reading in readings),
                "temperature": fmean(reading.temperature for reading in readings),
                "n_estimate": fmean(reading.n_estimate for reading in readings),
            }

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Chưa cấu hình biến môi trường GEMINI_API_KEY")

    label = find_label(data.plant, data.disease)
    passages = rag.retrieve(data.question, label)
    system_prompt = build_system_prompt(
        disease=data.disease, averages=averages, plant=data.plant, passages=passages
    )

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name="gemini-3.5-flash-lite",
            system_instruction=system_prompt,
        )
        response = model.generate_content(data.question)
        answer = response.text
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Gemini API lỗi: {error}") from error

    return ChatResponse(answer=answers.finalize(answer, passages, label))
