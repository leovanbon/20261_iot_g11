# Hợp đồng MQTT và API

Sơ đồ triển khai, lựa chọn giao thức và luồng lệnh nằm trong [tài liệu kiến trúc và thiết kế truyền thông](architecture.md).

Các topic dùng QoS 1 và lệnh có thời hạn 5 giây. Thiết bị và máy chủ bỏ bản tin retain khi nhận lệnh. Tách topic theo phòng và kiểm tra `device_id` cùng nguồn thiết bị trước khi lưu số đo hoặc xác nhận lệnh.

| Topic | Chiều | Nội dung |
|---|---|---|
| `g11/<room-id>/telemetry` | Thiết bị → server | Số đo và trạng thái |
| `g11/<room-id>/command` | Server → thiết bị | Lệnh, đích, ID và thời hạn |
| `g11/<room-id>/ack` | Thiết bị → server | Kết quả theo ID lệnh và thiết bị |

Telemetry dùng `device_id`, `source`, `sample_id`, `measured_at` (Unix giây khi đồng hồ hợp lệ), `temperature`, `humidity`, `co2`, `occupied`, `fan`, `mode`, `alarm`, `sensor_error`, `config`, `schedule_revision`. Mẫu lỗi dùng `null`. ESP32 gửi `co2_status` là `ok`, `warmup`, `uart_error` hoặc `out_of_range`. Backend dùng thời điểm nhận để xác định trạng thái kết nối.

```json
{"id":"0123456789abcdef0123456789abcdef","target":"esp32-a101","type":"mode","value":"manual","expires_at":1799999999}
```

| Loại lệnh | Giá trị |
|---|---|
| `mode` | `auto` hoặc `manual` |
| `fan` | Boolean, chấp nhận khi thiết bị ở chế độ thủ công |
| `config` | `temp_on`, `temp_off`, `co2_on`, `co2_off`, có thể thêm `temp_alarm`, `co2_alarm`, `humidity_alarm` |
| `schedule` | `{"revision":1799999999000,"windows":[[1799999900,1800000200]]}`. Tối đa 32 khoảng hợp nhất, sắp thứ tự, tính theo Unix giây. Danh sách rỗng xóa lịch cũ. |
| `scenario` | `normal`, `high`, `sensor_error`, `offline`, `occupied`, `empty`. Chỉ dùng cho giả lập. |

```json
{"id":"0123456789abcdef0123456789abcdef","device_id":"esp32-a101","source":"hardware","status":"applied"}
```

Xác nhận có `status: applied` hoặc `rejected` kèm `error`. HTTP 202 xác nhận server đã gửi lệnh. ESP32 gửi ACK sau khi áp dụng đầu ra hoặc lưu cấu hình/lịch. Phiên bản lịch tăng dần để bản tin giao muộn không ghi đè lịch mới hơn.

ESP32 khởi động đồng bộ SNTP khi Wi-Fi cấp IP. Trên mạng giới hạn NTP, firmware có thể lấy giờ từ header `Date` của VPS qua HTTPS, với `G11_CLOCK_HTTPS_URL` và chứng chỉ tin cậy `G11_MQTT_CA_CERT` trong cấu hình thiết bị. Khi chưa đồng bộ được giờ, thiết bị vẫn gửi số đo nhưng từ chối lệnh cần kiểm tra thời hạn, gồm cả lưu ngưỡng.

Trong chế độ tự động, một số đo hợp lệ vượt ngưỡng bật đủ để kích hoạt quạt. Quạt chỉ nhả nhánh ngưỡng khi cả nhiệt độ và CO₂ hợp lệ và đều thấp hơn ngưỡng tắt. Quạt chạy nếu nhánh ngưỡng yêu cầu hoặc khung lịch đang có hiệu lực. Chế độ thủ công do người vận hành quyết định. LED sáng khi vượt ngưỡng cảnh báo hoặc lỗi đọc cảm biến.

## Nhận và lưu bản tin

Receiver nhận tối đa 4 KiB JSON mỗi bản tin, xác thực số đo và đối chiếu `device_id` cùng `source` với phòng trong cấu hình. SQLite dùng WAL và ghi mẫu mới cùng tổng hợp hiện diện trong một giao dịch. Bản tin lặp `sample_id` trong cùng phòng và nguồn được bỏ qua.

ESP32 gửi thêm `sample_age_ms` (thời gian từ lúc lấy mẫu đến lúc gửi) và `buffered` (boolean). Mạch giữ tối đa 1.024 mẫu chờ trong RAM, tương đương khoảng 85 phút ở chu kỳ 5 giây, rồi gửi lại khi kết nối được. Mỗi mẫu giữ nguyên `sample_id` qua các lần thử gửi. Receiver dùng `measured_at` hoặc ước lượng từ `sample_age_ms` khi chưa đồng bộ giờ để đặt mẫu gửi bù vào lịch sử. Mẫu gửi bù chỉ cập nhật lịch sử và tổng hợp hiện diện. Mỗi mẫu hiện tại cập nhật trạng thái kết nối và điều khiển. Với firmware cũ, receiver vẫn bỏ bản tin có `measured_at` cũ hơn 15 giây hoặc vượt trước máy chủ quá 10 giây.

Lưu lượng điều khiển dùng ACK ở cấp ứng dụng. QoS 1 xác nhận việc giao bản tin MQTT và receiver chỉ cập nhật kết quả lệnh sau khi kiểm tra phòng, thiết bị và ID lệnh.

## API web

Đăng nhập bằng `POST /api/login` với `username` và `password`. Máy chủ cấp cookie phiên cho các API bên dưới. `POST /api/logout` nhận một đối tượng JSON rỗng.

| API | Quyền |
|---|---|
| `GET /api/rooms` | Liệt kê phòng thuộc phạm vi tài khoản |
| `GET /api/accounts` | Quản lý xem giảng viên và phòng thuộc phạm vi phụ trách |
| `POST /api/accounts` | Quản lý tạo tài khoản giảng viên với `username`, `password`, `rooms` và `enabled` |
| `PUT /api/accounts/<username>` | Quản lý gán lại phòng, khóa/mở và đổi mật khẩu giảng viên |
| `GET /api/state?room=a101` | Số đo, kết nối, trạng thái quạt và kết quả lệnh |
| `GET /api/history?room=a101&hours=168` | Lịch sử số đo và hiện diện. Có thể dùng cặp `start` và `end` theo Unix giây để truy vấn khung đang phóng to. Tối đa 600 điểm trong mỗi phản hồi. `segments.occupied` thay đổi khi radar đổi trạng thái hoặc chuỗi có khoảng trống. |
| `GET /api/plan?room=a101` | Dự đoán, thời khóa biểu và lịch quạt |
| `POST /api/commands?room=a101` | Cả hai vai trò gửi `mode` và `fan`; quản lý đặt ngưỡng và dùng kịch bản giả lập |
| `POST /api/timetable?room=a101` | Quản lý tạo buổi học |
| `PUT` hoặc `DELETE /api/timetable/<id>?room=a101` | Quản lý sửa hoặc xóa buổi học |
| `PUT /api/plan/<key>?room=a101` | Quản lý gửi `action: cancel`, `restore` hoặc `custom` kèm `start`, `end` |

Khi bỏ `room`, máy chủ dùng phòng đầu tiên thuộc phạm vi tài khoản. Buổi học nhận `title`, `start` và `end`; giờ truyền ở dạng Unix giây, dashboard nhập giờ UTC+7.

Lịch sử dùng `hours` cho cửa sổ lùi từ hiện tại hoặc `start` và `end` cho cửa sổ cố định, trong phạm vi lưu 7 ngày. Mỗi phần tử giữ giá trị của mẫu đã lưu. Trường `received` là dấu giờ dùng trên trục biểu đồ. Với dữ liệu gửi bù, trường này phản ánh thời điểm quan sát do receiver xác định. Dashboard nối các mẫu trong cùng đoạn `segments` và truy vấn lại khi phóng to để hiện thêm mẫu trong khung hẹp hơn.

## Ví dụ quyền MQTT theo thiết bị

Tạo tài khoản broker khác với tài khoản web. Với phòng `a101` và `a102`, quyền của `esp32-a101` chỉ áp dụng cho `a101`. Cấp mẫu tương ứng cho từng phòng.

```text
user backend
topic read g11/+/telemetry
topic read g11/+/ack
topic write g11/+/command

user esp32-a101
topic read g11/a101/command
topic write g11/a101/telemetry
topic write g11/a101/ack
```

Dùng broker cấu hình xác thực thiết bị và TLS. Trên Mosquitto 2.1, dùng plugin mật khẩu/ACL và tệp tùy chọn riêng cho service backend truyền qua `MQTT_OPTIONS_FILE`. [Tài liệu plugin ACL Mosquitto](https://mosquitto.org/documentation/plugins/acl-file/), [tùy chọn dòng lệnh Mosquitto](https://mosquitto.org/man/mosquitto_pub-1.html).
