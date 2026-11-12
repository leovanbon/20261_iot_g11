# Hợp đồng dữ liệu MQTT

Broker demo: `127.0.0.1:18883`, QoS 1; không retain lệnh. Thiết bị: `esp32-sim-01`, phòng `room01`.

| Topic | Chiều | Nội dung |
|---|---|---|
| `g11/room01/telemetry` | Thiết bị → server | JSON số đo và trạng thái |
| `g11/room01/command` | Server → thiết bị | JSON lệnh, ID, thời hạn |
| `g11/room01/ack` | Thiết bị → server | ID lệnh, applied/rejected |

Telemetry chứa `device_id`, `source: simulator`, `measured_at` (Unix giây), `temperature`, `humidity`, `co2`, `mode`, `fan`, `alarm`, `sensor_error`, `config`, `scenario`. Mẫu CO₂ lỗi là `null`, không dùng số 0 để giả giá trị hợp lệ. Backend đóng dấu `received` để xác định offline và lịch sử.

Lệnh mẫu:

```json
{"id":"uuid","type":"mode","value":"manual","expires_at":1790000015}
```

Các loại: `mode` (auto/manual), `fan` (boolean), `config` (temp_on, temp_off, co2_on, co2_off), `scenario` (chỉ cho simulator). Thiết bị bỏ lệnh hết hạn, từ chối `fan` nếu chưa ở manual. Các lệnh đặt trạng thái tuyệt đối nên nhận lặp do QoS 1 không đảo ngược trạng thái.

```json
{"id":"uuid","status":"applied"}
```

Web chờ ACK; không coi HTTP 202 là đã thực thi. Không có ACK sau 15 giây là timeout. Giá trị ngưỡng tắt phải nhỏ hơn ngưỡng bật. Tự động bật khi nhiệt độ HOẶC CO₂ vượt ngưỡng bật, tắt khi CẢ HAI dưới ngưỡng tắt. Trong vùng trễ giữ trạng thái trước; khi thiếu mẫu giữ đầu ra trước và báo lỗi.

## Khi có ESP32

Viết firmware đọc DHT22/MH-Z19C, xuất GPIO relay và giao tiếp đúng hợp đồng này. Thay kiểm tra device_id/source trong backend để đăng ký thiết bị thật; không gắn nhãn simulator cho dữ liệu thật. `scenario` không triển khai trên phần cứng. Kiểm tra thời gian khởi động cảm biến, chuẩn UART, mức logic relay, TTL lệnh (đồng bộ đồng hồ), cấp nguồn, mất mạng và TLS. Chưa có firmware phần cứng trong repo này.
