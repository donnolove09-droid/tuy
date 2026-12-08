# ASN CHECKER · BOT LIÊN QUÂN (Telegram)

Bot check tài khoản Liên Quân Mobile (Garena) trả kết quả bằng **ảnh card** trong khung chat
+ bản text. Chạy 24/7 trên Render (miễn phí) hoặc VPS.

---

## 1. Nó làm được gì

| Việc | Cách dùng | Kết quả |
|---|---|---|
| Check 1 acc | gõ `email:password` hoặc `/check email password` | ảnh card + text |
| Check hàng loạt | gửi file `.txt` (mỗi dòng `user:pass`) | ảnh cho 8 HIT đầu + file `hits.txt` đầy đủ |
| Lấy lại info | `/txt` (text) · `/json` (dữ liệu thô) | file gửi về chat |
| Bật/tắt ảnh | `/img on` · `/img off` | chỉ gửi text cho nhanh |
| Thống kê | `/stats` | uptime, số lần check, HIT/DIE |
| Chat id | `/id` | id để điền vào `ADMIN_IDS` |

**Card hiển thị:** mail, uid, tên, level, rank + sao, server, số trận, tỉ lệ thắng, uy tín,
mail/number/FB đã liên kết, ngày tạo, và **lưới skin theo khung SS/SSS/S+/Anime** (ảnh tướng thật).

**Trạng thái trả về:** `HIT` · `DIE` (sai pass) · `BANNED` · `TIMEOUT` · `ERROR`.

---

## 2. Cài trên Render (5 phút, miễn phí)

1. Vào https://dashboard.render.com → **New +** → **Web Service**
2. Chọn **Upload** và thả file `asn-bot.zip` này lên (hoặc push lên GitHub rồi chọn repo)
3. Điền:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
   - **Region:** Singapore (gần VN, ít bị chặn)
   - **Plan:** Free
4. Tab **Environment** thêm:
   - `BOT_TOKEN` = token của bot bạn tạo với @BotFather
   - `ADMIN_IDS` = id telegram của bạn (dùng `/id` sau khi bot chạy để lấy — lần đầu có thể để trống)
   - `WORKERS` = 4 (số acc check song song)
   - `PYTHON_VERSION` = 3.11.9
5. Bấm **Create Web Service**, đợi build xong → log ra `[bot] polling started` là chạy.
6. Mở Telegram, nhắn cho bot `/start`.

### ⚠️ Render free sẽ ngủ

Gói free **tắt service sau ~15 phút không có request** → bot ngừng trả lời.
Cách chữa (chọn 1):

- **Ping giữ thức:** vào https://cron-job.org (hoặc UptimeRobot) tạo job gọi
  `https://tên-app.onrender.com/health` mỗi **5 phút**. Bot tỉnh lại và không ngủ nữa.
- **Trả $7/tháng** cho instance always-on.
- Hoặc chạy trên VPS (mục 3) — ổn định nhất, không cần ping.

---

## 3. Cài trên VPS (khuyến nghị nếu dùng nhiều)

```bash
# Ubuntu/Debian, cần Python 3.10+
unzip asn-bot.zip -d /opt/asn-bot && cd /opt/asn-bot
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export BOT_TOKEN="123:ABC..."      # hoặc tạo file .env
python bot.py
```

Chạy nền bằng systemd:

```ini
# /etc/systemd/system/asnbot.service
[Unit]
Description=ASN Checker Bot
After=network.target

[Service]
WorkingDirectory=/opt/asn-bot
Environment=BOT_TOKEN=123:ABC...
Environment=WORKERS=6
ExecStart=/opt/asn-bot/.venv/bin/python bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
systemctl enable --now asnbot && journalctl -u asnbot -f
```

Hoặc Docker:

```bash
docker build -t asnbot . && docker run -d --restart=always \
  -e BOT_TOKEN=123:ABC... -e WORKERS=6 -p 8080:8080 -v asn_data:/data asnbot
```

---

## 4. Biến môi trường

| Biến | Bắt buộc | Ý nghĩa |
|---|---|---|
| `BOT_TOKEN` | ✅ | token @BotFather |
| `ADMIN_IDS` | – | chỉ các id này dùng được bot (cách nhau dấu phẩy). Trống = ai cũng dùng |
| `WORKERS` | – | số acc check song song, mặc định 4 |
| `PROXIES` | – | pool proxy `ip:port:user:pass`, cách nhau dấu phẩy (dùng khi IP server bị Garena chặn) |
| `DATA_DIR` | – | nơi lưu card tạm, mặc định `./data` |
| `PORT` | – | cổng web health-check, mặc định 8080 |

---

## 5. Kiểm tra /health

```
GET https://tên-app.onrender.com/health
→ {"ok": true, "bot": true, "uptime": 123, "checks": 40, "hits": 5}
```

`bot:false` = chưa điền BOT_TOKEN.

---

## 6. Giới hạn thật (không giấu)

- Engine đăng nhập đi **TCP cổng 19000** tới server Garena. Render/VPS thường ra được,
  nhưng nếu nhà cung cấp chặn cổng lạ → mọi acc trả `ERROR`. Lúc đó điền `PROXIES`
  (proxy SOCKS5/HTTP) là qua.
- IP datacenter đôi khi bị Garena chặn/limit → `TIMEOUT` hàng loạt. Dùng proxy cho chắc.
- Đây là check thụ động (đăng nhập đọc profile), không có chức năng gì khác.
- Tôi **không** test được từ môi trường build (nó không có DNS ra ngoài + không tới được cổng 19000),
  nên phần đăng nhập bạn tự chạy thử 1 acc thật. Card/render/bot flow đã test đủ.

---

## 7. File bị ẩn trên iOS

iOS (Files/Finder) **không hiện file bắt đầu bằng dấu chấm**: `.env.example`, `.gitignore`.
Đây là bình thường, không phải mất file.

- Danh sách **đầy đủ** mọi file (kể cả file ẩn) nằm trong **`FILES.txt`**.
- Muốn thấy file ẩn: dùng app **iZip / Documents / Koder** trên iOS, hoặc giải nén trên máy tính.
- `.env.example` chỉ là mẫu — nội dung nằm trong `README_ASN.md` mục 4, cần thì tự tạo file `.env`.

---

## 8. Đổi tên / thương hiệu

- Tên bot: @BotFather → `/setname`, `/setdescription`
- Chữ trên card / tiêu đề: `render_card.py` → `render_card(hit, title="ASN CHECKER")` và dòng banner ở hàm `_banner`
- Màu chủ đạo: `render_card.py` → hằng số `BG`, `RED`, `GOLD`
- Caption trong chat: `bot.py` → hàm `_caption_for`

---

## 9. Cấu trúc

```
bot.py          bot Telegram (long polling) + web /health
lqcore.py       engine đăng nhập + lấy profile + skin + rank (không sửa gì)
render_card.py  vẽ ảnh card PNG bằng Pillow
assets/fonts/   DejaVuSans (tiếng Việt có dấu)
cache/          cache ảnh tướng/nhãn (đã tải sẵn 49 file)
requirements.txt
render.yaml     blueprint deploy Render
Dockerfile      deploy VPS
FILES.txt       danh sách file đầy đủ
```
