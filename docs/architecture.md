# Kiến trúc hệ thống và thiết kế truyền thông

Hệ thống giám sát nhiệt độ, độ ẩm, CO₂ và hiện diện theo từng phòng học. ESP32 đọc cảm biến và quyết định trạng thái đầu ra tại chỗ. Máy chủ lưu dữ liệu, lập lịch thông gió và quản lý quyền điều khiển. Phạm vi triển khai là một VPS phục vụ nhiều phòng theo cấu hình, với bộ mẫu phần cứng ở Phòng 101.

## Kiến trúc bốn lớp

```mermaid
flowchart LR
    subgraph L1["1. Thiết bị"]
        S["DHT22 · Cảm biến CO₂ · LD2420"]
        E["ESP32 · Luật ngưỡng · NVS · Đệm RAM"]
        A["Relay quạt · LED cảnh báo"]
        S -->|"GPIO và UART"| E
        E -->|"GPIO"| A
    end
    subgraph L2["2. Mạng"]
        W["Wi-Fi 2,4 GHz · AP · Internet"]
    end
    subgraph L3["3. Máy chủ Ubuntu"]
        N["Nginx · TLS cổng 443"]
        M["Mosquitto · MQTT"]
        P["Backend Python · REST API · Receiver · Lập lịch"]
        D[("SQLite theo phòng · Phiên đăng nhập")]
        N <-->|"WebSocket trên loopback"| M
        N <-->|"HTTP trên loopback"| P
        M <-->|"MQTT trên loopback"| P
        P <-->|"SQL"| D
    end
    subgraph L4["4. Ứng dụng"]
        B["Dashboard · Quản lý tòa nhà · Giảng viên"]
    end
    E <-->|"Wi-Fi"| W
    W <-->|"MQTT qua WSS /mqtt"| N
    B <-->|"HTTPS · REST/JSON"| N
```

| Thành phần | Trách nhiệm |
|---|---|
| [Firmware ESP32](../firmware/sensor_console/) | Lấy mẫu mỗi 5 giây, xử lý CO₂ lỗi hoặc đang làm nóng, đọc cờ hiện diện từ LD2420, điều khiển relay và LED. Lưu ngưỡng và lịch trong NVS. |
| [Receiver MQTT](../backend/receiver.py) | Đăng ký telemetry và ACK của các phòng, xác thực nội dung theo cấu hình phòng và ghi vào SQLite. |
| [Backend và bộ lập lịch](../backend/server.py) | Xác thực phiên, kiểm quyền phòng, phục vụ API và điều phối lệnh. Dựa vào thời khóa biểu và lịch sử hiện diện để dự kiến lúc có người. Nhiệt độ và CO₂ quyết định thời gian chạy quạt trước 5, 10 hoặc 15 phút. |
| [Dashboard](../web/) | Xem thiết bị và số đo mới, lịch sử, hiện diện, dự đoán, lịch quạt và ACK. Người quản lý cấp quyền phòng cho giảng viên và có thể sửa hoặc hủy lịch của phòng phụ trách. |

Trong chế độ tự động, quạt chạy khi luật ngưỡng yêu cầu hoặc khi đang trong một khung thông gió đã lưu. Luật ngưỡng bật khi nhiệt độ hoặc CO₂ vượt ngưỡng bật, rồi giữ trạng thái cho đến khi cả hai số đo hợp lệ và cùng thấp hơn ngưỡng tắt. Trong chế độ thủ công, firmware dùng trạng thái do người vận hành đặt. Trường `fan` phản ánh đầu ra relay mà firmware đã áp dụng. [Luật điều khiển tại thiết bị](../firmware/sensor_console/control.h)

### Phân vùng dữ liệu

- Mỗi `room_id` ánh xạ tới một `device_id`, một nguồn `hardware` hoặc `simulator` và một tệp SQLite. `room01` dùng `room.sqlite`. Các phòng khác dùng `room-<id>.sqlite`.
- `readings` lưu số đo và dấu giờ. `presence` tổng hợp hiện diện theo các khung 30 phút. `commands` và `schedule_commands` lưu lệnh, ACK và phiên bản lịch. `timetable`, `plan_overrides` và `plan_leads` lưu dữ liệu lập lịch.
- `accounts.sqlite` lưu tài khoản giảng viên được quản lý qua web và các phiên đăng nhập. Tệp cấu hình site khai báo phòng, thiết bị và phạm vi ban đầu của tài khoản. [Lược đồ lưu trữ](../backend/storage.py), [lược đồ lập lịch](../backend/planning.py), [tài khoản và phiên](../backend/access.py).

## Thiết kế truyền thông

### Giao thức theo chặng

| Chặng | Thiết kế trên VPS | Lý do chọn |
|---|---|---|
| Cảm biến ↔ ESP32 | Tín hiệu số một dây cho DHT22, UART cho CO₂, GPIO OT2 từ LD2420 | Phù hợp giao tiếp của linh kiện. ESP32 có thể xử lý và điều khiển tại chỗ khi mạng gián đoạn. |
| ESP32 ↔ Mosquitto | Wi-Fi 2,4 GHz, MQTT QoS 1 qua WSS tại `wss://iot.handsomeinformaticsclub.xyz/mqtt` | Publish/subscribe tách bên gửi số đo khỏi bên xử lý và cho phép nhận lệnh theo topic. WSS đi qua điểm vào TLS cổng 443 dùng chung với web. |
| Nginx ↔ dịch vụ nội bộ | WebSocket tới `127.0.0.1:18885`, HTTP tới backend tại `127.0.0.1:18081` | Nginx kết thúc TLS và định tuyến theo đường dẫn. Dịch vụ nội bộ nghe trên loopback. |
| Backend ↔ Mosquitto | MQTT QoS 1 qua TCP tại `127.0.0.1:18884`, thông tin xác thực riêng cho backend | Backend có một luồng đăng ký nhận số đo/ACK của các phòng và phát lệnh theo phòng. Broker phân quyền bằng ACL. |
| Dashboard ↔ backend | HTTPS và REST/JSON, phiên đăng nhập qua cookie | GET phù hợp truy vấn trạng thái và lịch sử theo phòng. POST, PUT và DELETE dùng cho thao tác điều khiển, lịch và tài khoản theo quyền. |
| ESP32 ↔ nguồn giờ | SNTP sau khi Wi-Fi cấp IP, lấy header `Date` qua HTTPS từ VPS khi cần dự phòng | Giờ hợp lệ phục vụ xác minh hạn lệnh, thực thi lịch và gắn dấu giờ số đo. |

Bản demo cục bộ dùng HTTP cổng 8080 và MQTT TCP cổng 18883. Địa chỉ, cổng và luồng xác thực của VPS nằm trong cấu hình triển khai. [Hướng dẫn chạy demo và VPS](../README.md), [cấu hình Nginx và Mosquitto](../deploy/ubuntu/).

### Luồng số đo, điều khiển và xác nhận

```mermaid
sequenceDiagram
    participant W as Dashboard
    participant P as Backend và receiver
    participant D as SQLite
    participant M as Mosquitto
    participant E as ESP32

    E->>M: PUBLISH g11/room01/telemetry · QoS 1
    M-->>E: MQTT PUBACK
    M->>P: Chuyển bản tin cho receiver
    P->>D: Kiểm tra nguồn và ghi mẫu cùng tổng hợp hiện diện
    W->>P: GET /api/state hoặc /api/history
    P-->>W: Trạng thái phòng hoặc chuỗi lịch sử

    W->>P: POST /api/commands
    P->>P: Kiểm quyền và trạng thái thiết bị
    P->>D: Lưu lệnh pending cùng ID, đích và hạn
    P->>M: PUBLISH g11/room01/command · QoS 1
    par Xác nhận chặng phát lệnh
        M-->>P: MQTT PUBACK
        P-->>W: HTTP 202 và ID lệnh
    and Thực thi tại thiết bị
        M->>E: Chuyển lệnh cho phòng
        E->>E: Kiểm tra đích và hạn rồi áp dụng hoặc từ chối
        E->>M: PUBLISH g11/room01/ack · QoS 1
        M->>P: Chuyển ACK ứng dụng
        P->>D: Cập nhật kết quả theo ID lệnh và thiết bị
    end
    W->>P: GET /api/state
    P-->>W: Kết quả lệnh và trạng thái mới nhất
```

- **Giao số đo.** ESP32 tạo `sample_id` theo lần khởi động và số thứ tự mẫu. QoS 1 cho phép gửi lại khi chưa nhận PUBACK. SQLite dùng khóa duy nhất theo nguồn và `sample_id` trong tệp của phòng để bỏ mẫu trùng. Dashboard làm mới trạng thái chi tiết mỗi giây, lịch sử mỗi 5 giây và truy vấn lại theo `start`, `end` khi phóng to.
- **Xác nhận lệnh.** MQTT PUBACK xác nhận chặng gửi bản tin tới broker. HTTP 202 trả ID để dashboard theo dõi. ACK ứng dụng trên topic `ack` mang kết quả `applied` hoặc `rejected` từ ESP32. Backend đặt hạn **5 giây** cho lệnh. Giao diện báo hết thời gian chờ nếu quá hạn mà chưa thấy kết quả.
- **Đồng bộ lịch.** Bộ lập lịch dùng cùng topic lệnh và ACK. Mỗi lịch có `revision` tăng dần và tối đa 32 khung sau khi gộp. ESP32 lưu lịch trong NVS, trả ACK và báo `schedule_revision` trong bản tin mới. Backend dùng cả kết quả ACK và phiên bản thiết bị báo về để xác định khi cần đồng bộ lại. [Hợp đồng payload, topic và REST API](protocol.md).

### Xác thực và phân quyền

1. **Thiết bị.** Mỗi ESP32 dùng tài khoản MQTT riêng trên listener thiết bị. ACL cho phép đọc `command`, ghi `telemetry` và `ack` của phòng đã gán. Receiver tiếp tục đối chiếu topic phòng, `device_id` và `source` với cấu hình site. Firmware kiểm tra trường `target` và thời hạn trước khi thực thi lệnh.
2. **Người dùng.** Quản lý có quyền theo tòa nhà. Giảng viên có quyền xem dữ liệu, chuyển chế độ và bật/tắt quạt tại phòng được gán. API kiểm tra phạm vi phòng và loại thao tác. Dashboard dùng cookie phiên Secure trên VPS và Nginx giới hạn tần suất gọi endpoint đăng nhập.
3. **Triển khai.** TLS ở Nginx bảo vệ kết nối qua Internet. Listener nội bộ và listener thiết bị đều yêu cầu xác thực và có ACL riêng. Broker tắt retain. Thông tin xác thực được giữ trong cấu hình riêng trên VPS và trong `wifi_config.h` trên máy nạp firmware. [Cấu hình triển khai](../deploy/ubuntu/).

### Mất kết nối và tự phục hồi

| Tình huống | Hành vi đã thiết kế |
|---|---|
| ESP32 mất Wi-Fi hoặc MQTT | Vòng đọc cảm biến và điều khiển tiếp tục. Lịch đã lưu chạy khi đồng hồ còn hợp lệ. Firmware giữ tối đa 1.024 mẫu chờ trong RAM, khoảng 85 phút ở chu kỳ 5 giây. |
| Thiết bị kết nối lại | Firmware ưu tiên mẫu mới và gửi bù các mẫu cũ. Receiver dùng `measured_at` và `sample_age_ms` để đặt mẫu gửi bù vào lịch sử. Chỉ mẫu hiện tại mới làm mới trạng thái online và trạng thái quạt. |
| Quá 15 giây từ bản tin hiện tại gần nhất | Dashboard báo ngoại tuyến và để trống giá trị hiện tại. Lịch sử giữ các mẫu đã lưu và ngắt đoạn khi số đo bị khuyết. |
| Khởi động lại broker | Mosquitto chạy với `persistence false`. Bản tin đang chờ trong broker có thể mất khi khởi động lại. SQLite giữ các mẫu receiver đã ghi. |
| Mất nguồn hoặc đồng hồ chưa hợp lệ | Ngưỡng và lịch còn trong NVS. Đệm số đo trong RAM mất khi mất nguồn. Firmware vẫn có thể đọc số đo và điều khiển theo ngưỡng, rồi thực thi lịch và nhận lệnh sau khi có giờ hợp lệ. |
| Bản tin đến lặp hoặc đến muộn | Receiver bỏ mẫu đã có `sample_id`. Firmware kiểm tra `expires_at` và bỏ phiên bản lịch cũ để giảm rủi ro áp dụng dữ liệu điều khiển lỗi thời. |

### Phạm vi tải và bằng chứng

Ở chu kỳ 5 giây, tải danh định là **0,2 bản tin số đo/giây/phòng**, tương đương **17.280 mẫu/ngày/phòng**. Tải này tính riêng số đo định kỳ. Lệnh, ACK và gửi bù tạo thêm lưu lượng. SQLite giữ 7 ngày số đo và API trả tối đa 600 điểm cho mỗi truy vấn biểu đồ. Việc tách tệp theo phòng giúp tách dữ liệu trong mô hình một backend và một VPS. Công suất đồng thời của nhiều tòa nhà cần đo riêng.

Benchmark trên một ESP32 thật ghi nhận **20/20 bản tin** hiển thị trong ngưỡng 10 giây, cao nhất **2,262 giây**, và **10/10 lệnh quạt** có ACK trên web trong ngưỡng 5 giây, cao nhất **2,396 giây**. Phép thử SQLite dùng 120.960 bản ghi mô phỏng. Lần thử ngắt broker 27 giây đã xác nhận gửi bù trên mạch. Nghiệm thu ngắt mạng 10 phút và quan sát quạt thật là phép thử riêng. [Benchmark cuối kỳ và phạm vi phép đo](../evaluation/results/benchmark-cuoi-ky.md).
