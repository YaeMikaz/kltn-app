---
title: KLTN Backend
emoji: 🌿
sdk: gradio
app_file: server.py
python_version: "3.12"
---

# KLTN AI & IoT

Backend FastAPI (`app/`) và app điện thoại Expo (`mobile-app/`).

## Cấu hình

File `.env` ở thư mục gốc:

```
GEMINI_API_KEY=...
DATABASE_URL=...        # bỏ trống dòng này (xoá hẳn) thì dùng SQLite kltn.db
```

## Chạy dự án

### 1. Backend (terminal 1)

```bash
cd ~/Projects/kltn-app
./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Kiểm tra: mở http://localhost:8000/docs

### 2. Kết nối điện thoại với backend

Chọn **một** trong hai cách.

#### Cách A: LAN (điện thoại và máy tính chung mạng, kể cả khi điện thoại phát 5G)

Xem IP của máy tính:

```bash
ip -4 -br addr show wlan0
```

Ghi vào `mobile-app/.env` (thay bằng IP vừa xem, IP đổi khi đổi mạng):

```
EXPO_PUBLIC_API_URL=http://<IP-máy-tính>:8000
```

Nếu điện thoại không vào được `http://<IP-máy-tính>:8000/docs`, mở cổng tường lửa:

```bash
sudo ufw allow 8000/tcp
```

#### Cách B: Tunnel (khác mạng) (terminal 2)

```bash
cd ~/Projects/kltn-app
node start-tunnel.js cloudflare
```

Script tự ghi URL vào `mobile-app/.env`. URL đổi mỗi lần chạy lại.

Có thể dùng `node start-tunnel.js localtunnel`, nhưng localtunnel hay bị đứt (`503 Tunnel Unavailable`).

### 3. App (terminal 3)

Chạy sau khi `mobile-app/.env` đã có đúng URL:

```bash
cd ~/Projects/kltn-app/mobile-app
npx expo start -c
```

`-c` xoá cache, cần thiết mỗi khi đổi `.env`.

## App báo "Không thể kết nối đến Trợ lý AI"

1. Mở `<URL trong mobile-app/.env>/docs` trên trình duyệt điện thoại.
2. Không mở được: kiểm tra backend còn chạy không, IP có đổi không, hoặc tunnel đã đứt.
3. Mở được: khởi động lại Expo bằng `npx expo start -c`, rồi xem log của uvicorn khi gửi câu hỏi.

Cảnh báo `FutureWarning: google.generativeai` và `GET /health 404` trong log không gây lỗi này.
