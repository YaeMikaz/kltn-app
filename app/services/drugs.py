"""
Thuốc bảo vệ thực vật được đăng ký cho từng bệnh.

Dữ liệu trích từ Danh mục chính thức bằng tools/extract_thuoc.py. Không thêm tên thuốc bằng tay.
"""

import json
import re
from pathlib import Path
from typing import List, Optional

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "thuoc_dang_ky.json"
SOURCE = "Thông tư 75/2025/TT-BNNMT và 28/2026/TT-BNNMT"
MAX_SUGGESTIONS = 4

with open(DATA_PATH, encoding="utf-8") as f:
    TABLE = json.load(f)["benh"]

# Một bệnh có thể có hơn 100 thuốc. Đây là các thuốc phổ biến được ưu tiên nêu ra;
# tên nào không còn trong bảng sẽ tự bị bỏ qua.
PREFERRED = {
    "Tomato___Late_blight": ["Infinito 687.5SC", "Revus Opti® 440SC", "Acrobat MZ 90/600 WP", "Daconil 75WP, 500SC"],
    "Potato___Late_blight": ["Revus Opti® 440SC", "Curzate®-M8 72WP", "Daconil 75WP, 500SC",
                             "Dithane® M-45 80WP, 600OS"],
    "Tomato___Early_blight": ["Antracol 70WP, 70WG", "Amistar® 250 SC", "Serenade SC"],
    "Potato___Early_blight": ["Antracol 70WP, 70WG", "Revus Opti® 440SC", "Luna Experience 400SC"],
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": ["Benevia® 100OD, 200SC", "Movento 150OD",
                                               "Oshin 1GR, 20WP, 20SG, 100SL"],
}


def has_entry(label: Optional[str]) -> bool:
    """Nhãn là một bệnh (không phải cây khỏe hay nhãn lạ)."""
    return label in TABLE


def is_vector_control(label: str) -> bool:
    """Bệnh virus: thuốc chỉ trừ côn trùng truyền bệnh, không chữa được cây."""
    return TABLE[label]["vai_tro"] == "tru_con_trung_truyen_benh"


def _plain(name: str) -> str:
    """Chữ thường, bỏ ®, gạch nối thành dấu cách."""
    return name.replace("®", "").replace("-", " ").lower()


def mentions_drug(text: str, label: Optional[str]) -> bool:
    """Câu trả lời có nêu tên thương phẩm nào đã đăng ký cho bệnh này không."""
    plain = _plain(text)
    for drug in TABLE.get(label, {}).get("thuoc", []):
        # Bỏ phần dạng thuốc: "Revus Opti 440SC" -> "revus opti"
        base = _plain(re.split(r"\s+(?=\d)|\s+(?:SC|WP|EC|WG|SL)\b", drug["ten_thuong_pham"])[0]).strip()
        if re.search(rf"(?<!\w){re.escape(base)}(?!\w)", plain):
            return True
    return False


def suggest(label: str) -> List[str]:
    """Tối đa 4 thuốc đăng ký cho bệnh này; danh sách rỗng nếu không có thuốc nào."""
    forms = {}
    for drug in TABLE.get(label, {}).get("thuoc", []):
        forms.setdefault(drug["ten_thuong_pham"], []).append(drug["dang_thuoc_ap_dung"])

    preferred = [name for name in PREFERRED.get(label, []) if name in forms]
    names = (preferred or list(forms))[:MAX_SUGGESTIONS]

    result = []
    for name in names:
        # Tên có nhiều dạng thuốc thì ghi rõ dạng nào được đăng ký
        registered = [f for f in forms[name] if f]
        # Dithane: 600OS không đăng ký cho các bệnh này, không hiển thị (khóa dữ liệu giữ nguyên)
        shown = name.replace(", 600OS", "")
        result.append(f"{shown} (chỉ dạng {', '.join(registered)})" if registered else shown)
    return result
