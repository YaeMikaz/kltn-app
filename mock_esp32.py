# mock_esp32.py
"""Giả lập thiết bị ESP32 gửi số đo đất lên máy chủ.

Dùng khi chưa có mạch. Số đo biến thiên từ từ quanh giá trị trước đó
(giống đất thật) thay vì nhảy ngẫu nhiên, và nitơ ước tính tính từ EC.

Chạy:  python mock_esp32.py [URL] [giây giữa hai lần gửi]
Ví dụ: python mock_esp32.py http://localhost:8000 5
"""
import random
import sys
import time

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 5
URL = BASE.rstrip("/") + "/sensor-data"

# NO3-N (ppm) ~ 140 x EC (dS/m) = 0.14 x EC (uS/cm), Smith & Doran (1996); khớp firmware.
N_PER_EC = 140


def walk(value, step, low, high):
    """Đi ngẫu nhiên một bước nhỏ, giữ trong khoảng [low, high]."""
    return min(high, max(low, value + random.uniform(-step, step)))


ec, moisture, temperature = 1.0, 55.0, 27.0

print(f"Giả lập ESP32 gửi tới {URL} mỗi {INTERVAL:g} giây (Ctrl+C để dừng)")

while True:
    ec = walk(ec, 0.05, 0.3, 1.7)
    moisture = walk(moisture, 1.5, 30, 80)
    temperature = walk(temperature, 0.2, 22, 34)
    data = {
        "ec": round(ec, 2),
        "moisture": round(moisture, 1),
        "temperature": round(temperature, 1),
        "n_estimate": round(ec * N_PER_EC, 1),
    }
    try:
        response = requests.post(URL, json=data, timeout=10)
        print(f"{'Gửi thành công' if response.ok else 'Lỗi ' + str(response.status_code)}: {data}")
    except requests.RequestException as error:
        print(f"Không gửi được: {error}")
    time.sleep(INTERVAL)
