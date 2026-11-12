# Nhóm 11 — IoT giám sát môi trường phòng học

Thành viên: Bùi Tiến Dũng (202416167), Nguyễn Gia Khánh (202416803), Nguyễn Thị Hải Linh (202416263).

## Chạy trên laptop

Cần Python 3.10+, Mosquitto, `mosquitto_pub`, `mosquitto_sub` trong PATH. Không cần thư viện Python bên ngoài.

```sh
python3 run.py
```

Mở **http://127.0.0.1:8080**. Ctrl-C dừng toàn bộ. Broker dùng cổng **18883**; dashboard dùng **8080**. Dùng `python3 run.py --no-simulator` để chạy server và broker riêng.

## Đã làm được

- Giả lập ESP32 gửi nhiệt độ, độ ẩm, CO₂ mỗi 5 giây qua MQTT thật.
- Backend nhận MQTT, lưu SQLite, API số đo hiện tại và lịch sử 7 ngày.
- Dashboard responsive, ba đồ thị, cảnh báo và nhận biết mất kết nối sau 15 giây.
- Gửi lệnh auto/manual, bật/tắt quạt, cấu hình bốn ngưỡng; xem xác nhận, từ chối hoặc timeout.
- Mô phỏng vượt ngưỡng, cảm biến lỗi, gián đoạn truyền thông 25 giây.
- Điều khiển có vùng trễ; bỏ mẫu lỗi và giữ đầu ra trước đó; ngưỡng giả lập lưu qua lần khởi động.

Dữ liệu **hoàn toàn giả lập**; chưa kiểm chứng cảm biến, relay hoặc quạt thật. Kịch bản mất mạng ngừng gửi số đo/nhận lệnh trong simulator, không ngắt mạng vật lý. Dashboard chỉ hiển thị trạng thái đầu ra được báo, chưa đo vòng quay quạt.

## Kịch bản demo

1. Chạy hệ thống và chờ tối đa 5 giây để có mẫu đầu.
2. Chọn **Vượt ngưỡng**: số đo CO₂ cao, đầu ra quạt bật ở auto.
3. Chọn **Bình thường**: cả nhiệt độ và CO₂ dưới ngưỡng tắt, quạt tắt.
4. Chuyển **Thủ công**, bật/tắt quạt; kiểm tra lệnh đã áp dụng.
5. Chọn **Lỗi CO₂**: hiển thị lỗi, không quyết định auto bằng mẫu thiếu.
6. Chọn **Mất mạng 25 giây**: sau 15 giây web đánh dấu offline; tự nối lại.
7. Thay ngưỡng và khởi động lại: cấu hình simulator được giữ.

## Cấu trúc

- `backend/server.py`: HTTP API, MQTT subscriber, SQLite.
- `simulator/device.py`: mô phỏng cảm biến, đầu ra, nhận và xác nhận lệnh.
- `common.py`: MQTT CLI và luật điều khiển dùng chung.
- `web/`: dashboard HTML/CSS/JavaScript.
- `docs/protocol.md`: giao thức để nối ESP32 sau này.
- `tests/`: kiểm tra luật và kiểm thử đầu cuối.
- `data/`: database và cấu hình sinh lúc chạy, bỏ qua Git.

Backend phiên bản laptop dùng **Python stdlib**, thay cho Node.js từng được đề xuất trong slide. Web dùng REST polling. Broker chỉ lắng nghe localhost và dùng MQTT không TLS để demo nội bộ. Chưa có đăng nhập, phân quyền, TLS hay dịch vụ cloud; không mở cổng này ra Internet. Cần bổ sung MQTT/TLS và xác thực trước khi triển khai ngoài laptop.

API: `GET /api/state`, `GET /api/history?hours=1` (tối đa 168 giờ), `POST /api/commands`.

Kiểm tra:

```sh
python3 -m unittest discover -s tests -v
```

Repository có thể đưa lên Git gồm mã, tài liệu và tests. Không commit thư mục `data/`, `.env`, mật khẩu Wi-Fi hoặc khóa riêng.
