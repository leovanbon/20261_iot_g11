# Nhóm 11 · Giám sát môi trường và thông gió phòng học

Bùi Tiến Dũng (202416167), Nguyễn Gia Khánh (202416803), Nguyễn Thị Hải Linh (202416263).

ESP32 đo nhiệt độ, độ ẩm, CO₂ và hiện diện trong phòng học. Firmware điều khiển quạt theo ngưỡng ngay trên thiết bị. Backend lập lịch thông gió trước giờ dự kiến có người và gửi lịch xuống ESP32.

| Lớp | Thành phần |
|---|---|
| Thiết bị | ESP32, DHT22, cảm biến CO₂ qua UART, radar LD2420, LED báo động và relay quạt |
| Mạng | Wi-Fi 2,4 GHz và MQTT QoS 1. Thiết bị kết nối VPS qua WSS |
| Máy chủ | Nginx, Mosquitto, backend Python lập lịch và SQLite theo phòng |
| Ứng dụng | Dashboard web qua HTTPS cho quản lý tòa nhà và giảng viên |

Lệnh đi từ dashboard qua REST API và MQTT tới ESP32. Thiết bị gửi ACK và báo lại trạng thái quạt trong bản tin số đo. [Mở dashboard trên VPS](https://iot.handsomeinformaticsclub.xyz/) · [Kiến trúc và thiết kế truyền thông](docs/architecture.md) · [Hợp đồng MQTT và API](docs/protocol.md)

## Chạy bản demo

Cần Python 3.10+ và `mosquitto`, `mosquitto_pub`, `mosquitto_sub` trong PATH.

```sh
python3 run.py
```

Mở **http://127.0.0.1:8080**. Bản demo dùng hai phòng giả lập, Phòng 101 và Phòng 102 thuộc Tòa A.

| Tài khoản demo | Mật khẩu | Quyền |
|---|---|---|
| `quanly` | `quanly-demo` | Xem tổng quan Tòa A, điều khiển từng phòng, đặt ngưỡng, sửa thời khóa biểu và lịch quạt |
| `giangvien` | `giangvien-demo` | Xem Phòng 101, chuyển chế độ và bật/tắt quạt tại phòng được giao |

Để điều khiển trực tiếp, chọn **Thủ công**, đợi thiết bị xác nhận rồi chọn **Bật quạt** hoặc **Tắt quạt**. Chọn **Tự động** để dùng ngưỡng và lịch. Quản lý xem người gửi và kết quả trong bảng lệnh gần đây. Quyền tòa nhà, phòng và loại thao tác được kiểm tra ở API.

- **Giám sát.** Thiết bị gửi số đo qua MQTT QoS 1 mỗi 5 giây. Dashboard hiển thị trạng thái kết nối, cảnh báo, trạng thái radar hiện tại ngay dưới ba ô số đo và lịch sử tới 7 ngày.
- **Dự đoán.** Backend dùng thời khóa biểu trong 24 giờ tới và lịch sử hiện diện theo khung 30 phút cùng thứ, cùng giờ trong 28 ngày qua. Một khung lịch sử cần ít nhất hai ngày đủ mẫu và tỷ lệ hiện diện trung bình từ 65%. Mục dự đoán trên dashboard cũng hiển thị trạng thái radar hiện tại.
- **Thông gió chủ động.** Lịch bật quạt trước 5, 10 hoặc 15 phút theo mức nhiệt độ và CO₂. Quản lý có thể đổi giờ hoặc hủy từng lần chạy. Thiết bị xác nhận lịch qua MQTT, lưu lịch và chạy theo đồng hồ đã đồng bộ trong lúc mất mạng. Điều khiển tự động theo ngưỡng vẫn chạy tại chỗ.
- **Kiểm thử.** Thử mất mạng, vượt ngưỡng, lỗi CO₂ và hiện diện bằng các nút kịch bản. [Phương pháp đo và sinh dữ liệu thí nghiệm](docs/experiments.md) mô tả cách đánh giá khi chỉ có bộ phần cứng mẫu.

Mặc định HTTP dùng cổng 8080 và MQTT dùng 18883. Dùng `--web-port` hoặc `--mqtt-port` nếu cần cổng khác. Ctrl-C dừng hệ thống.

## Xem lịch sử số đo và hiện diện

Trong chi tiết phòng, chọn khoảng **1 giờ**, **6 giờ**, **24 giờ** hoặc **7 ngày**. Nhiệt độ, độ ẩm, CO₂ và lịch sử hiện diện dùng chung khung thời gian.

- Rê chuột hoặc chạm vào biểu đồ để xem giá trị và thời điểm của mẫu. Khi biểu đồ có tiêu điểm, dùng phím **←** hoặc **→** để xem mẫu liền kề.
- Kéo ngang để chọn vùng phóng to, hoặc dùng **Phóng to** và **Thu nhỏ**. Dashboard truy vấn lại dữ liệu trong khung được chọn. Bấm **Về khung ban đầu** để xem toàn bộ khoảng thời gian đã chọn.
- Biểu đồ hiện diện ghi tín hiệu radar **Phát hiện có người** hoặc **Chưa phát hiện người**. Khoảng thiếu dữ liệu được để trống. [Cách kiểm tra báo nhầm khi quạt quay](docs/experiments.md#kiểm-tra-hiện-diện-khi-quạt-quay)

## Kết nối ESP32

1. Sao chép `firmware/sensor_console/wifi_config.example.h` thành `wifi_config.h`. Điền Wi-Fi 2,4 GHz và URI broker, ví dụ `mqtt://192.168.1.29:18883`. Mặc định dùng `room01` và `esp32-room01-01`.
2. Chạy `python3 run.py --esp32-lan 192.168.1.29`, thay bằng IPv4 LAN của máy chạy backend. Chế độ này dùng một ESP32 thật. Mở dashboard trên máy đó và đăng nhập tài khoản quản lý. Listener LAN demo cấp quyền đọc lệnh và ghi telemetry/ACK, phù hợp với mạng thử nghiệm riêng.
3. Biên dịch/nạp `firmware/sensor_console/sensor_console.ino` bằng Arduino ESP32 core 4.0.0, board **ESP32 Dev Module** và **DHT sensor library** của Adafruit. Serial Monitor dùng 115200 baud.
4. Nối DHT22 vào GPIO27, CO₂ vào UART RX16/TX17, relay vào GPIO26 và LED vào GPIO25. [Sơ đồ Wokwi](firmware/wokwi-sensors/diagram.json) dùng GPIO33 cho đầu ra LD2420. Bộ mẫu thật dùng OT2 vào GPIO32 với `G11_PRESENCE_PIN 32`. Relay của bộ mẫu đặt jumper H và đấu qua COM–NO, tương ứng `G11_RELAY_ACTIVE_HIGH 1`. Firmware mặc định dùng kích mức thấp. CO₂ trong thời gian làm nóng hoặc khi lỗi được gửi dưới dạng `null` kèm trạng thái.
5. ESP32 bắt đầu đồng bộ SNTP khi Wi-Fi cấp IP. Dùng `G11_NTP_SERVER` nếu mạng có máy chủ giờ nội bộ. Khi triển khai trên VPS, đặt `G11_CLOCK_HTTPS_URL` và `G11_MQTT_CA_CERT` để firmware có thể lấy giờ dự phòng qua HTTPS. Ngưỡng và lịch được lưu trong NVS. Sau khi mất nguồn, ESP32 cần giờ hợp lệ để thực thi lịch và kiểm tra hạn lệnh.

## Cấu hình nhiều tòa nhà và thiết bị

`--site-config` đọc tệp JSON riêng. Dùng `python3 backend/access.py` để tạo chuỗi `password_hash` cho mỗi người dùng và thay các giá trị minh họa dưới đây. Mỗi phòng có một `id` và một `device_id` duy nhất. Quản lý được gán bằng tên tòa nhà, giảng viên gán bằng mã phòng. Giảng viên có thể được gán nhiều phòng. Cập nhật tệp cấu hình rồi khởi động lại dịch vụ để áp dụng quyền mới.

```json
{
  "rooms": [
    {"id":"a101","label":"Phòng 101","building":"Tòa A","source":"hardware","device_id":"esp32-a101"},
    {"id":"a102","label":"Phòng 102","building":"Tòa A","source":"hardware","device_id":"esp32-a102"},
    {"id":"b201","label":"Phòng 201","building":"Tòa B","source":"simulator","device_id":"sim-b201"}
  ],
  "users": {
    "manager-a":{"role":"manager","buildings":["Tòa A"],"password_hash":"DÁN_HASH"},
    "lecturer-1":{"role":"lecturer","rooms":["a101"],"password_hash":"DÁN_HASH"}
  }
}
```

Đặt `G11_ROOM_ID` và `G11_DEVICE_ID` trùng với cấu hình của từng ESP32. Topic có dạng `g11/<room-id>/<loại-bản-tin>`. Các phòng thử có thể dùng `source: simulator`, các phòng lắp cảm biến dùng `source: hardware`.

Khi triển khai trên mạng dùng chung, sử dụng tài khoản riêng cho từng ESP32 và ACL theo [hợp đồng MQTT](docs/protocol.md). Có thể khởi chạy với `--broker-config` và `MQTT_OPTIONS_FILE` cho tùy chọn xác thực/TLS của client Mosquitto 2.1. Nếu broker đã chạy riêng, khởi động `backend/server.py` với `IOT_SITE_CONFIG`, `MQTT_HOST`, `MQTT_PORT` và `MQTT_OPTIONS_FILE`. ESP32 nhận `G11_MQTT_USERNAME`, `G11_MQTT_PASSWORD` và `G11_MQTT_CA_CERT` từ cấu hình riêng. Đặt dashboard sau proxy HTTPS và bật `IOT_SECURE_COOKIE=1`.

Bản hiện tại chạy một backend và một tệp SQLite cho mỗi phòng. Màn tổng quan dùng bộ nhớ đệm số đo mới nhất của từng phòng. Phiên đăng nhập được lưu trong SQLite. Kiểm thử phân quyền dùng nhiều phòng trên một máy. Tải nhiều tòa nhà và nhiều backend đồng thời cần phép đo riêng.

## Tài khoản giảng viên

Quản lý mở mục **Tài khoản giảng viên** để tạo tài khoản, gán phòng, đổi mật khẩu hoặc khóa đăng nhập. Mỗi tài khoản chỉ được quản lý bởi người có quyền với toàn bộ phòng đang được gán. Thay mật khẩu, thay phòng hoặc khóa tài khoản sẽ thu hồi các phiên đang mở của tài khoản đó.

`site.json` dùng để cấp tài khoản quản lý, cấu hình phòng và có thể cấp tài khoản giảng viên ban đầu. Tài khoản giảng viên được sửa qua web và các phiên đăng nhập dùng SQLite tại `DATA_DIR/accounts.sqlite`. Thay đổi qua web được ưu tiên với tài khoản giảng viên đã chỉnh. Phiên xác thực có thời hạn 8 giờ.

## Triển khai trên VPS Ubuntu

1. Chuyển mã lên VPS. Chạy `sudo bash deploy/ubuntu/install.sh stage` để cài backend, Nginx và Mosquitto, thiết lập các dịch vụ systemd và tạo cấu hình xác thực ban đầu. Tệp `/etc/iot-g11/bootstrap.json` chứa thông tin cấp phát ban đầu và chỉ root đọc được.
2. Trỏ bản ghi A của `iot.handsomeinformaticsclub.xyz` đến VPS. Chạy `sudo bash /opt/iot-g11/deploy/ubuntu/install.sh publish` để bật HTTPS cho dashboard và WSS cho thiết bị. Các mẫu cấu hình nằm trong [deploy/ubuntu](deploy/ubuntu/).
3. Trên ESP32, đặt URI `wss://iot.handsomeinformaticsclub.xyz/mqtt`, thông tin xác thực MQTT, chứng chỉ CA tin cậy và đúng cặp `G11_ROOM_ID`, `G11_DEVICE_ID`. Với cơ chế đồng bộ giờ dự phòng, đặt `G11_CLOCK_HTTPS_URL` thành `https://iot.handsomeinformaticsclub.xyz/`.

Nginx nhận kết nối HTTPS/WSS trên cổng 443 rồi chuyển tiếp tới backend và Mosquitto trên loopback. Mosquitto giới hạn topic theo ACL của từng thiết bị. Dashboard dùng cookie Secure. Kiểm tra dịch vụ bằng `systemctl status iot-g11 iot-g11-mqtt`. SQLite nằm trong `/var/lib/iot-g11/`.

## Chạy riêng receiver MQTT

Chạy từ thư mục dự án khi broker đã lắng nghe. Ví dụ với broker localhost của dự án và thiết bị khai báo là ESP32 thật:

```sh
IOT_SOURCE=hardware MQTT_HOST=127.0.0.1 MQTT_PORT=18883 python3 -m backend.receiver
```

Dùng `IOT_SITE_CONFIG` khi khai báo nhiều phòng và `DATA_DIR` nếu cần thư mục SQLite riêng. Receiver đăng ký `g11/+/telemetry` và `g11/+/ack` với QoS 1. Kho dữ liệu dùng `room.sqlite` cho `room01`, và `room-<id>.sqlite` cho các phòng khác. Backend web tự chạy cùng receiver khi khởi động bằng `run.py` hoặc `backend/server.py`. Dừng tiến trình receiver riêng trước khi chạy backend web.

## Kiểm thử

```sh
python3 -m unittest discover -s tests -v
```

Kết quả trên mạch mẫu, dữ liệu đo thật, kịch bản mô phỏng và cách chạy lại nằm trong [hồ sơ kiểm thử](evaluation/README.md). Xem [benchmark ESP32 và dashboard](evaluation/results/benchmark-cuoi-ky.md) để lấy số liệu NFR1–NFR5 và phạm vi của từng phép đo.

Tệp vận hành như `data/`, cấu hình Wi-Fi hoặc khóa chứng chỉ giữ riêng với kho mã.
