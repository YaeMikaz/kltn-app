# app/services/knowledge.py
"""
Bảng tra cứu tri thức bệnh cây trồng cho 15 nhãn của mô hình CNN.
Cung cấp thông tin tên tiếng Việt, độ nghiêm trọng và biện pháp canh tác.
Tên thuốc không ghi ở đây mà lấy từ bảng thuốc đăng ký (app/services/drugs.py).
"""

from typing import Optional

from app.services import drugs

DISEASE_KNOWLEDGE = {
    # --- Ớt chuông (Pepper Bell) ---
    "Pepper,_bell___Bacterial_spot": {
        "plant": "Ớt chuông",
        "disease": "Đốm lá vi khuẩn",
        "severity": "Trung bình",
        "recommendation": "Cắt bỏ lá bị bệnh, tránh tưới phun mưa lên tán lá. Không chăm sóc, thu hái khi lá còn ướt.",
    },
    "Pepper,_bell___healthy": {
        "plant": "Ớt chuông",
        "disease": "Cây khỏe mạnh",
        "severity": "Bình thường",
        "recommendation": "Cây phát triển tốt, không có dấu hiệu bệnh. Duy trì độ ẩm đất và bón phân định kỳ theo quy trình.",
    },

    # --- Khoai tây (Potato) ---
    "Potato___Early_blight": {
        "plant": "Khoai tây",
        "disease": "Cháy lá sớm (Early Blight)",
        "severity": "Trung bình",
        "recommendation": "Tỉa bỏ lá già sát gốc, tránh để đất quá ẩm. Bón đủ đạm và kali để cây không suy yếu.",
    },
    "Potato___Late_blight": {
        "plant": "Khoai tây",
        "disease": "Mốc sương / Bệnh sương mai (Late Blight)",
        "severity": "Nghiêm trọng",
        "recommendation": "Cần can thiệp ngay: tiêu hủy triệt để cây bệnh nặng để tránh lây lan nhanh trong vườn, giữ rãnh thoát nước tốt.",
    },
    "Potato___healthy": {
        "plant": "Khoai tây",
        "disease": "Cây khỏe mạnh",
        "severity": "Bình thường",
        "recommendation": "Lá khoai tây xanh tốt, không phát hiện sâu bệnh. Tiếp tục theo dõi độ ẩm đất và phòng ngừa định kỳ.",
    },

    # --- Cà chua (Tomato) ---
    "Tomato___Bacterial_spot": {
        "plant": "Cà chua",
        "disease": "Đốm lá vi khuẩn (Bacterial Spot)",
        "severity": "Trung bình",
        "recommendation": "Không tỉa cành khi lá còn ướt sương, cải thiện thông thoáng luống trồng, tưới nhỏ giọt thay vì phun mưa.",
    },
    "Tomato___Early_blight": {
        "plant": "Cà chua",
        "disease": "Đốm vòng / Cháy lá sớm (Early Blight)",
        "severity": "Trung bình",
        "recommendation": "Làm sạch tàn dư lá bệnh dưới gốc, tỉa lá già sát đất, giảm độ ẩm mặt đất.",
    },
    "Tomato___Late_blight": {
        "plant": "Cà chua",
        "disease": "Sương mai / Mốc sương (Late Blight)",
        "severity": "Nghiêm trọng",
        "recommendation": "Bệnh lây lan rất nhanh: cách ly và tiêu hủy cây bệnh, giảm tưới nước và giữ vườn khô ráo.",
    },
    "Tomato___Leaf_Mold": {
        "plant": "Cà chua",
        "disease": "Mốc lá cà chua (Leaf Mold)",
        "severity": "Nhẹ",
        "recommendation": "Tăng cường thông gió nhà màng/vườn trồng để giữ ẩm không khí dưới 85%. Tỉa lá gốc cho thoáng, tưới vào buổi sáng.",
    },
    "Tomato___Septoria_leaf_spot": {
        "plant": "Cà chua",
        "disease": "Đốm lá Septoria",
        "severity": "Trung bình",
        "recommendation": "Cắt tỉa lá sát gốc có đốm xám viền nâu, phủ gốc để đất không bắn lên lá, dọn sạch tàn dư cuối vụ.",
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "plant": "Cà chua",
        "disease": "Nhện đỏ hại lá (Two-spotted Spider Mite)",
        "severity": "Trung bình",
        "recommendation": "Tưới đủ ẩm, tránh để cây khô hạn. Phun nước vào mặt dưới lá để rửa trôi nhện, ngắt bỏ lá bị hại nặng.",
    },
    "Tomato___Target_Spot": {
        "plant": "Cà chua",
        "disease": "Đốm mục tiêu / Đốm mắt cua (Target Spot)",
        "severity": "Trung bình",
        "recommendation": "Tỉa tán cho thông thoáng, tưới nhỏ giọt, vệ sinh tàn dư cây bệnh và duy trì luống trồng khô ráo.",
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "plant": "Cà chua",
        "disease": "Virus xoăn vàng lá (TYLCV)",
        "severity": "Nghiêm trọng",
        "recommendation": "Bệnh do bọ phấn trắng truyền. Nhổ bỏ tiêu hủy ngay cây nhiễm virus, treo bẫy dính vàng, dùng lưới chắn côn trùng cho cây con.",
    },
    "Tomato___Tomato_mosaic_virus": {
        "plant": "Cà chua",
        "disease": "Virus khảm lá cà chua (ToMV)",
        "severity": "Nghiêm trọng",
        "recommendation": "Nhổ bỏ và tiêu hủy cây bệnh. Rửa tay bằng xà phòng, khử trùng dụng cụ làm vườn bằng nước Javel pha loãng 1:9 để tránh lây qua tiếp xúc.",
    },
    "Tomato___healthy": {
        "plant": "Cà chua",
        "disease": "Cây khỏe mạnh",
        "severity": "Bình thường",
        "recommendation": "Cây cà chua phát triển xanh tốt, lá không có mầm bệnh. Duy trì tưới nhỏ giọt và cung cấp dinh dưỡng NPK cân đối.",
    },
    # --- Cải bẹ xanh (mô hình riêng, nhãn có tiền tố CaiBeXanh___) ---
    # Chưa có tài liệu RAG đã kiểm chứng và chưa có thuốc trong danh mục cho cải: không ghi tên thuốc.
    "CaiBeXanh___healthy": {
        "plant": "Cải bẹ xanh",
        "disease": "Cây khỏe mạnh",
        "severity": "Bình thường",
        "recommendation": "Lá không thấy dấu hiệu bệnh. Giữ ẩm đất vừa phải, bón phân cân đối và kiểm tra mặt dưới lá định kỳ để phát hiện sâu sớm.",
    },
    "CaiBeXanh___alternaria": {
        "plant": "Cải bẹ xanh",
        "disease": "Đốm vòng (Alternaria)",
        "severity": "Trung bình",
        "recommendation": "Ngắt bỏ và tiêu hủy lá có đốm vòng, tránh tưới lên lá, trồng thưa cho thoáng và không để lá ướt qua đêm. Nếu lan nhanh, hỏi cán bộ khuyến nông địa phương.",
    },
    "CaiBeXanh___downy_mildew": {
        "plant": "Cải bẹ xanh",
        "disease": "Sương mai (Downy Mildew)",
        "severity": "Nghiêm trọng",
        "recommendation": "Bệnh phát triển mạnh khi ẩm và mát: ngắt bỏ lá bệnh, giảm tưới, trồng thưa và tăng thông thoáng. Nếu lan nhanh, hỏi cán bộ khuyến nông địa phương.",
    },
    "CaiBeXanh___pest_damage": {
        "plant": "Cải bẹ xanh",
        "disease": "Lá bị côn trùng ăn (lỗ, khuyết lá)",
        "severity": "Trung bình",
        "recommendation": "Kiểm tra cả hai mặt lá để tìm sâu, bọ nhảy; bắt tay khi còn ít, che lưới chắn côn trùng cho luống, nhổ bỏ cỏ quanh gốc. Ứng dụng chưa phân biệt được loại sâu hại.",
    },
    "CaiBeXanh___n_deficiency": {
        "plant": "Cải bẹ xanh",
        "disease": "Vàng lá nghi thiếu đạm",
        "severity": "Nhẹ",
        "recommendation": "Lá già vàng đều có thể do thiếu đạm: bón bổ sung phân đạm theo liều khuyến cáo trên bao bì, rồi theo dõi. Vàng lá cũng có thể do úng, thiếu nước hoặc virus nên cần xem thêm triệu chứng khác.",
    },
    "CaiBeXanh___k_deficiency": {
        "plant": "Cải bẹ xanh",
        "disease": "Cháy mép lá nghi thiếu kali",
        "severity": "Nhẹ",
        "recommendation": "Mép lá nâu khô có thể do thiếu kali hoặc đất quá mặn: bón bổ sung kali theo liều khuyến cáo, tưới đủ nước và rửa bớt muối đất nếu bón nhiều phân.",
    },
}

def find_label(plant: Optional[str], disease: Optional[str]) -> Optional[str]:
    """Tìm nhãn mô hình từ tên tiếng Việt mà app gửi lên."""
    for label, info in DISEASE_KNOWLEDGE.items():
        if info["plant"] == plant and info["disease"] == disease:
            return label
    return None


def drug_note(label: str) -> str:
    """Câu về thuốc để nối vào khuyến nghị; rỗng nếu cây khỏe hoặc nhãn lạ."""
    if not drugs.has_entry(label):
        return ""
    names = drugs.suggest(label)
    if not names:
        return "Chưa có thuốc nào được đăng ký cho bệnh này, hãy hỏi cán bộ khuyến nông."
    intro = ("Không có thuốc chữa virus. Thuốc đăng ký trừ bọ phấn truyền bệnh"
             if drugs.is_vector_control(label) else "Thuốc được đăng ký")
    return f"{intro}: {'; '.join(names)}. Dùng đúng liều và thời gian cách ly ghi trên nhãn."


def get_disease_info(raw_label: str) -> dict:
    """Tra cứu thông tin tiếng Việt từ nhãn gốc mô hình."""
    if raw_label in DISEASE_KNOWLEDGE:
        info = DISEASE_KNOWLEDGE[raw_label]
        note = drug_note(raw_label)
        if note:
            return {**info, "recommendation": f"{info['recommendation']} {note}"}
        return info
    
    # Fallback nếu gặp nhãn lạ
    parts = raw_label.split("___")
    plant = parts[0].replace("_", " ").title() if len(parts) > 0 else "Chưa xác định"
    disease = parts[1].replace("_", " ").title() if len(parts) > 1 else raw_label
    return {
        "plant": plant,
        "disease": disease,
        "severity": "Chưa xác định",
        "recommendation": "Cần theo dõi thêm hoặc liên hệ chuyên gia nông nghiệp để được tư vấn chính xác.",
    }
