# app/services/classifier.py
"""
Service suy luận nhận diện bệnh cây trồng sử dụng mô hình EfficientNet-B0 (PyTorch).
"""

import json
import os
from io import BytesIO
from typing import List, Dict, Any

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

from app.services.knowledge import get_disease_info

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(os.path.dirname(CURRENT_DIR), "ml")
# Mỗi loại cây có một mô hình riêng. "default" = mô hình 15 lớp cũ (cà chua, khoai tây, ớt chuông).
# prefix được ghép vào nhãn thô để tra cứu bảng tri thức (knowledge.py) không bị trùng tên lớp.
CROPS = {
    "default": {"model": "plant_disease_model.pth", "classes": "class_names.json", "prefix": ""},
    "cai_be_xanh": {"model": "cai_be_xanh_model.pth", "classes": "cai_be_xanh_class_names.json",
                    "prefix": "CaiBeXanh___"},
}
_LOADED: Dict[str, Dict[str, Any]] = {}


def _load(crop: str) -> Dict[str, Any]:
    """Nạp mô hình của một loại cây (một lần, rồi giữ trong bộ nhớ)."""
    if crop not in CROPS:
        raise ValueError(f"Loại cây không hỗ trợ: {crop!r}. Hỗ trợ: {sorted(CROPS)}")
    if crop not in _LOADED:
        cfg = CROPS[crop]
        with open(os.path.join(MODEL_DIR, cfg["classes"]), "r", encoding="utf-8") as f:
            names: List[str] = json.load(f)
        checkpoint = torch.load(os.path.join(MODEL_DIR, cfg["model"]), map_location=DEVICE, weights_only=False)
        net = models.efficientnet_b0(weights=None)
        net.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(net.classifier[1].in_features, len(names)))
        net.load_state_dict(checkpoint["model_state"])
        net.to(DEVICE)
        net.eval()
        _LOADED[crop] = {"model": net, "names": names, "prefix": cfg["prefix"]}
    return _LOADED[crop]


# Mô hình mặc định nạp ngay khi import (lỗi file thiếu báo sớm); mô hình khác nạp khi dùng lần đầu
model = _load("default")["model"]
CLASS_NAMES: List[str] = _LOADED["default"]["names"]
NUM_CLASSES = len(CLASS_NAMES)

# 3. Pipeline tiền xử lý ảnh
TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    ),
])


def predict_disease(image_bytes: bytes, crop: str = "default") -> Dict[str, Any]:
    """
    Nhận dữ liệu byte ảnh, tiền xử lý, suy luận qua mô hình CNN của loại cây `crop` và trả về kết quả tiếng Việt.
    """
    bundle = _load(crop)
    net, names, prefix = bundle["model"], bundle["names"], bundle["prefix"]
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    tensor = TRANSFORM(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        outputs = net(tensor)
        probs = torch.softmax(outputs, dim=1)[0]
        topk = torch.topk(probs, k=min(3, len(names)))

    # Xây dựng danh sách top 3
    top3_list = []
    for i in range(len(topk.indices)):
        idx = topk.indices[i].item()
        score = topk.values[i].item()
        raw_label = prefix + names[idx]
        info = get_disease_info(raw_label)
        top3_list.append({
            "name": f"{info['plant']} - {info['disease']}",
            "raw_name": raw_label,
            "confidence": round(score, 4),
        })

    # Kết quả dự đoán cao nhất (Top 1)
    best_raw = prefix + names[topk.indices[0].item()]
    best_info = get_disease_info(best_raw)
    best_conf = round(topk.values[0].item(), 4)

    return {
        "plant": best_info["plant"],
        "disease": best_info["disease"],
        "confidence": best_conf,
        "severity": best_info["severity"],
        "recommendation": best_info["recommendation"],
        "top3": top3_list,
    }
