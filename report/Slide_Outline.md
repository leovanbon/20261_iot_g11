# Giám sát môi trường và thông gió chủ động cho phòng học

**IT4735E · Nhóm 11 · 28 slide · 15 phút, gồm 2 phút demo**

Dùng bảng dưới làm mục lục. [Bảng đối chiếu](Slide_Review.md) dẫn đến các mục báo cáo và bằng chứng. Thời lượng đã tính cả trang bìa, chưa tính hỏi đáp.

| Phần | Trang | Thời lượng |
|---|---|---|
| [01. Giới thiệu đề tài và phân tích yêu cầu](#part1) | 01–04 | 1 phút 30 giây |
| [02. Kiến trúc và thiết kế hệ thống](#part2) | 05–10 | 3 phút |
| [03. Triển khai hệ thống](#part3) | 11–19 | 5 phút |
| [04. Trình diễn sản phẩm](#part4) | 20–21 | 2 phút |
| [05. Kiểm thử và đánh giá](#part5) | 22–26 | 2 phút 30 giây |
| [06. Kết luận và hướng phát triển](#part6) | 27–28 | 1 phút |

[Đoạn mã cho slide 05–19](Slide_Code.md) · [Bản rút gọn 12 phút](Slide_Outline_12min.md) · [Báo cáo và phụ lục](IoT_Group11_Report.md)

**Câu chuyện xuyên suốt.** Một lớp học bắt đầu lúc 09:00. ESP32 đã nhận lịch bật quạt lúc 08:50. Wi-Fi mất lúc 08:48. Đặt câu hỏi ở slide 01, giải thích cơ chế ở slide 09, trả lời ở slide 14 và đối chiếu với bằng chứng ở slide 24. Đây là tình huống minh họa. Các phép đo thực tế có nguồn riêng.

<a id="part1"></a>
## 01. Giới thiệu đề tài và phân tích yêu cầu

### 01 · Giám sát môi trường và thông gió chủ động cho phòng học · 15 giây

> Mất Wi-Fi lúc 08:48. Quạt có bật lúc 08:50 để chuẩn bị cho tiết học lúc 09:00 không?

Chiếu tên môn, nhóm và ba thành viên đã xác nhận: Bùi Tiến Dũng 202416167, Nguyễn Thị Hải Linh 202416263, Nguyễn Gia Khánh 202416803. Dùng ảnh mạch thật nếu có hoặc [ảnh dashboard](screens/live.png) ghi rõ “Mô phỏng cục bộ”. Phòng đông người có thể tích tụ CO₂. Nếu đợi đến khi giảng viên vào phòng mới bật quạt, ta bỏ lỡ thời gian chuẩn bị trước tiết học.

### 02 · Đặt vấn đề và mục tiêu · 25 giây

- Theo dõi nhiệt độ, độ ẩm, CO₂ và sự hiện diện trong phòng.
- Bật quạt trước giờ học 5, 10 hoặc 15 phút.
- Duy trì điều khiển tại phòng khi mất kết nối mạng.

Vẽ chu trình Cảm biến → MQTT → Xử lý dữ liệu và lịch học → Rơ-le quạt. Liên hệ bốn bước thu thập, truyền, phân tích và hành động với mục tiêu quản lý nhiều phòng.

Phạm vi thử nghiệm gồm một phòng có ESP32 thật và các phòng mô phỏng. Mục tiêu là chủ động chạy quạt. Hiệu quả giảm CO₂ còn phụ thuộc vào trao đổi khí với bên ngoài.

### 03 · Đối tượng sử dụng và yêu cầu chức năng · 25 giây

```mermaid
flowchart LR
    M[Building manager] --> V([View readings, alerts and history])
    L[Lecturer] --> V
    M --> F([Select mode and control fan])
    L --> F
    M --> T([Set thresholds and timetable])
    M --> A([Manage lecturer accounts])
```

Đặt nhãn “Theo tòa nhà” bên quản lý, “Theo phòng được giao” bên giảng viên. Quản lý tạo lịch học, giảng viên có thể chuyển sang thủ công ở phòng được giao. Xem [quyền từng vai trò](../backend/access.py#L40).

### 04 · Yêu cầu phi chức năng và tiêu chí nghiệm thu · 25 giây

| Mã    | Phép đo                                  | Mục tiêu                             |
| ----- | ---------------------------------------- | ------------------------------------ |
| NFR1  | Từ lúc đo đến khi hiển thị               | ≤ 10 giây                            |
| NFR2a | Từ lúc nhấn đến khi thấy ACK ứng dụng    | ≤ 5 giây                             |
| NFR2b | Mẫu mới sau lệnh                         | 10/10 mẫu khớp trong 12 giây sau ACK |
| NFR3  | Từ mẫu cuối đến khi báo mất kết nối      | ≤ 15 giây                            |
| NFR4  | Lưu trữ và truy vấn lịch sử              | 7 ngày, ≤ 600 điểm                   |
| NFR5  | Giảng viên truy cập phòng chưa được giao | Từ chối cả đọc và ghi                |

Dùng lại các mã này ở slide 23. Phân biệt chu kỳ lấy mẫu 5 giây với độ trễ hiển thị. NFR2a dừng đồng hồ khi người dùng thấy ACK. Xem báo cáo A.

<a id="part2"></a>
## 02. Kiến trúc và thiết kế hệ thống

### 05 · Kiến trúc IoT bốn lớp · 30 giây

```mermaid
flowchart BT
    subgraph Room[1. Device]
        S[Sensors] -->|GPIO and UART| E[ESP32]
        E -->|GPIO| R[Relay and LEDs]
    end
    subgraph Network[2. Connectivity]
        N[Nginx] <-->|WebSocket on loopback| M[Mosquitto]
    end
    subgraph Services[3. Processing and storage]
        P[Python API and scheduler] <-->|SQL| D[(SQLite per room)]
        Q[Receiver] -->|SQL| D
    end
    subgraph App[4. Application]
        W[Web dashboard]
    end
    E <-->|Wi-Fi and MQTT over WSS| N
    M -->|MQTT over TCP| Q
    P -->|MQTT over TCP| M
    W <-->|HTTPS REST and JSON| N
    N <-->|HTTP on loopback| P
```

Tô hai màu cho đường số đo đi lên và lệnh đi xuống. Nhóm viết firmware, receiver, scheduler, API và dashboard. Nginx, Mosquitto và SQLite là các thành phần có sẵn. Ghi tên mô-đun theo [bản đồ mã nguồn](Slide_Code.md#s05).

### 06 · Lựa chọn phần cứng và cảm biến · 25 giây

| Thành phần | Vì sao chọn | Giới hạn cần kiểm tra |
|---|---|---|
| ESP32 | Có Wi-Fi và đủ giao tiếp cho cảm biến, rơ-le | Cần cấp nguồn liên tục |
| DHT22 | Đo nhiệt độ và độ ẩm trên cùng cảm biến | Phải xử lý số đo thiếu |
| MH-Z19/C8 | Đo CO₂ qua UART | Cần thời gian làm nóng, chưa có chứng nhận hiệu chuẩn |
| LD2420 | Phát hiện chuyển động nhỏ qua radar | Cần thử với người ngồi yên ở nhiều vị trí |

Dùng ảnh linh kiện có sẵn của nhóm khi dựng slide. Giải thích [cách firmware nhận biết số đo CO₂ hợp lệ](Slide_Code.md#s06).

### 07 · Sơ đồ đấu nối và thiết bị thực tế · 25 giây

| Linh kiện | Kết nối | Vai trò |
|---|---|---|
| DHT22 | GPIO27 | Đo nhiệt độ và độ ẩm |
| MH-Z19/C8 | UART RX16 / TX17 | CO₂ |
| LD2420 OT2 | GPIO32 | Phát hiện hiện diện |
| Rơ-le | GPIO26, kích mức cao | Điều khiển quạt |
| LED | GPIO23 / GPIO25 | Hiện diện / cảnh báo |

Đặt [sơ đồ đấu nối draw.io](ESP32_Wiring.drawio.xml) bên cạnh bảng. Đối chiếu [chân GPIO](Slide_Code.md#s07) với ảnh mạch thật khi có. Chú thích rõ GPIO32 và mức kích cao trên mạch đã lắp. Cấu hình mặc định là GPIO33 và kích mức thấp.

### 08 · Thiết kế truyền thông · 25 giây

```mermaid
flowchart LR
    E[ESP32] -->|Telemetry and ACK| B[Mosquitto]
    B -->|Telemetry and ACK| R[Receiver]
    A[API and scheduler] -->|Command| B
    B -->|Command| E
    W[Browser] <-->|HTTPS REST| A
```

Sơ đồ logic đã lược Nginx. Chiếu [ba topic](Slide_Code.md#s08) cạnh hình. Mỗi phòng dùng tiền tố riêng, QoS 1, không retain trên VPS. So với truy vấn HTTP định kỳ, MQTT cho phép đẩy lệnh bất đồng bộ, REST phục vụ truy vấn có phiên đăng nhập. ESP32 đồng bộ giờ qua SNTP và có thể lấy Date qua HTTPS khi cần.

### 09 · Thiết kế phần mềm và phân chia xử lý giữa ESP32 và máy chủ · 40 giây

```mermaid
flowchart TB
    UI[Web dashboard] <-->|REST| API
    subgraph Backend[Python backend]
        API[REST API] --> Auth[Access control]
        API --> Cmd[Command manager]
        API --> Plan[Planning engine]
        Sync[Scheduler] --> Plan
        Sync --> Cmd
        API --> Store[Room storage]
        RX[MQTT receiver] --> Store
    end
    Store --> DB[(Room SQLite)]
    Cmd -->|Commands| Broker[Mosquitto]
    Broker -->|Telemetry and ACKs| RX
    subgraph Device[ESP32 firmware]
        Sensors[Sensor loop] --> Control[Fan controller]
        Sensors --> Client[MQTT client]
        Client -->|Commands| Control
        Control -->|Fan state| Client
    end
    Client <--> Broker
```

Theo dấu một lần sửa lịch. API kiểm tra quyền và ghi thời khóa biểu. Bộ lập lịch gọi mô-đun tính khung giờ rồi chuyển kết quả cho mô-đun gửi lệnh. ESP32 nhận lệnh, còn bộ điều khiển quyết định trạng thái rơ-le. Chỉ vào [tệp tương ứng với từng khối](Slide_Code.md#s09) khi giải thích vì sao có thể thay đổi cách tính lịch mà vẫn giữ nguyên giao thức MQTT.

Nhóm chọn Python và SQLite trên VPS để tự điều chỉnh cách lập lịch và gửi bù. Đổi lại, nhóm quản lý chứng chỉ, sao lưu và dịch vụ. Xem [so sánh với ThingsBoard](Assignments_and_IoT_Backend.md). ESP32 giữ lịch để có thể ra quyết định khi mất mạng.

### 10 · Lưu trữ và quản lý dữ liệu IoT · 35 giây

```mermaid
flowchart LR
    R[MQTT receiver] --> S[Room storage]
    W[Dashboard] <-->|HTTPS| A[REST API]
    A <--> S
    S <--> D1[(room.sqlite)]
    S <--> D2[(room-room02.sqlite)]
    A <--> U[(accounts.sqlite)]
```

**Một phòng, chu kỳ 5 giây** · 720 mẫu/giờ → 17.280 mẫu/ngày → 120.960 mẫu/7 ngày nếu gửi đủ.

| Vấn đề | Quyết định thiết kế |
|---|---|
| MQTT QoS 1 có thể giao lặp | Chống trùng theo nguồn và mã mẫu |
| Mẫu gửi bù tới muộn | Tách thời điểm đo và thời điểm nhận |
| Lịch sử tăng liên tục | Giữ 7 ngày, tối đa 600 điểm mỗi truy vấn |

Mỗi phòng có tệp SQLite riêng. Tài khoản và phiên dùng chung một tệp. Quy mô một máy chủ cho phép dùng SQLite mà không cần vận hành thêm dịch vụ cơ sở dữ liệu. Giải thích [chỉ mục thời gian](Slide_Code.md#s10) khi có câu hỏi. [ERD tám bảng](Database_Schema.mmd) nằm ở phần dự phòng C.

<a id="part3"></a>
## 03. Triển khai hệ thống

### 11 · Lập trình ESP32 và thu thập dữ liệu · 30 giây

```mermaid
flowchart TD
    A[Setup hardware, NVS and network] --> B[Read radar and update control]
    B --> C[Poll MQTT and update presence LED]
    C --> D{5 seconds elapsed?}
    D -->|No| B
    D -->|Yes| E[Read environmental sensors]
    E --> F[Queue telemetry]
    F --> B
```

Chiếu [loop()](Slide_Code.md#s11). Chỉ vào vị trí kiểm tra thời gian sau khi xử lý radar, điều khiển và MQTT. Trong khoảng chờ chu kỳ đo tiếp theo, firmware vẫn xử lý lệnh và cập nhật LED.

Cảm biến CO₂ cần làm nóng 180 giây. Firmware phân biệt trạng thái đang làm nóng, lỗi UART và giá trị ngoài dải. Chỉ số đo hợp lệ mới cập nhật yêu cầu quạt theo CO₂.

### 12 · Phát hiện hiện diện bằng radar LD2420 · 30 giây

```mermaid
flowchart LR
    R[LD2420 OT2] --> H[3 s presence hold]
    H --> L[Green LED and presence flag]
    R --> V[120 s vacancy timer]
    V --> P[Occupied or vacant limits]
```

Khi radar ngừng báo người, [hai bộ đếm](Slide_Code.md#s12) cùng tính từ lần phát hiện gần nhất. Cờ hiện diện giữ 3 giây. Mặc định sau 120 giây liên tục không phát hiện người, thiết bị mới chuyển ngưỡng nhiệt độ. Có tín hiệu mới thì trở lại ngưỡng có người ngay. Độ phủ thực tế tại từng chỗ ngồi còn cần kiểm chứng.

### 13 · Điều khiển quạt tự động và ngưỡng trễ · 40 giây

```mermaid
flowchart LR
    R[Raw radar] -->|Vacancy timer| T[Select temperature profile]
    T --> H[Temperature hysteresis]
    C[CO₂ hysteresis] --> O{OR}
    H --> O
    S[Active window] --> O
    O -->|Auto| M[Mode selector]
    U[Manual fan setting] -->|Manual| M
    M --> F[Relay]
```

| Trạng thái phòng | Bật khi trên | Tắt khi dưới |
|---|---:|---:|
| Có người | 26 °C | 24 °C |
| Vắng người | 35 °C | 33 °C |

Chiếu [quyết định rơ-le](Slide_Code.md#s13). Bảng dùng cấu hình [bo đã nâng cấp](Occupancy_and_Ventilation.md). Khi cài mới, cặp ngưỡng có người mặc định là 30/28 °C. Trên bo đã lắp, nhiệt độ từ 27 xuống 25 °C vẫn giữ yêu cầu bật. Hai cảm biến giữ yêu cầu riêng khi thiếu số đo. CO₂ không phụ thuộc trạng thái hiện diện. Độ ẩm tham gia cảnh báo.

### 14 · Thông gió chủ động trước giờ học · 40 giây

```mermaid
flowchart LR
    T[Timetable within 24 h] --> L[Choose lead time]
    R[Latest temperature and CO₂] --> L
    L --> W[Merge windows, up to 32]
    W --> V[Sync revision]
    V --> N[ESP32 NVS]
```

| Xét từ trên xuống theo ngưỡng có người | Bật trước | Ca 09:00 |
|---|---:|---|
| Nhiệt độ hoặc CO₂ vượt ngưỡng bật | 15 phút | 08:45 |
| Nhiệt độ hoặc CO₂ vượt ngưỡng tắt | 10 phút | 08:50 |
| Các trường hợp còn lại | 5 phút | 08:55 |

Chiếu [lead_seconds()](Slide_Code.md#s14). Minh họa bằng trục thời gian. Lúc lập lịch, 25 °C và CO₂ dưới ngưỡng tắt cho kết quả 10 phút. Nếu lịch đã lưu, đồng hồ hợp lệ và đang ở chế độ tự động, mất Wi-Fi lúc 08:48 vẫn cho phép kích rơ-le lúc 08:50. Đến 09:00, CO₂ cao vẫn có thể giữ quạt chạy. Lịch sử hiện diện 28 ngày chỉ còn trong so sánh mô phỏng.

### 15 · Đồng bộ lịch xuống ESP32 · 35 giây

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant B as Mosquitto
    participant E as ESP32
    participant R as Receiver and storage
    S->>R: Read latest command and reported revision
    alt Command pending
        Note over S: Wait for the result
    else New schedule required
        S->>B: Publish windows and revision
        B->>E: Deliver schedule command
        E->>E: Validate and save to NVS if accepted
        E->>B: ACK with command ID and status
        B->>R: Record ACK
        E->>B: Telemetry with schedule_revision
        B->>R: Record device revision
    end
```

Chiếu [saveSchedule()](Slide_Code.md#s15). Máy chủ đối chiếu trạng thái lệnh và phiên bản lịch. Lệnh đang chờ chưa được gửi lại. ACK xác nhận kết quả xử lý lệnh, mẫu tiếp theo cho biết phiên bản thiết bị đang giữ. Khi mất mạng, ESP32 dùng lịch đã lưu và chưa nhận được các thay đổi mới.

### 16 · Truyền nhận dữ liệu và chống trùng · 30 giây

```mermaid
sequenceDiagram
    participant E as ESP32
    participant M as Mosquitto
    participant R as Receiver
    participant D as SQLite
    participant A as API
    participant W as Browser
    E->>M: Telemetry (QoS 1)
    M-->>E: PUBACK
    M->>R: Forward sample
    R->>R: Validate room, device, source and values
    R->>D: Insert once per source and sample ID
    W->>A: Request room state
    A->>D: Read latest live sample
    D-->>A: Reading
    A-->>W: JSON
```

Chiếu [unique index và INSERT](Slide_Code.md#s16). MQTT QoS 1 cho phép giao lặp. Minh họa hai bản tin cùng mã mẫu và nguồn chỉ sinh một bản ghi trong CSDL phòng. PUBACK không chứng minh SQLite đã ghi xong.

### 17 · Điều khiển từ xa và xác nhận lệnh · 35 giây

```mermaid
sequenceDiagram
    participant W as Browser
    participant A as API
    participant M as Mosquitto
    participant E as ESP32
    participant R as Receiver and storage
    W->>A: Fan command
    A->>A: Check permission and create command ID
    A->>M: Command with target and expiry
    M->>E: Forward command
    alt Valid ID and matching target
        E->>E: Check clock, expiry and mode
        E->>M: ACK applied or rejected
        M->>R: Store ACK by command ID
    else Invalid ID or wrong target
        E->>E: Ignore message
    end
    W->>A: Request command status
    A->>R: Read status
    R-->>A: Command result
    A-->>W: Display status
    E->>M: Subsequent telemetry
    M->>R: Store reported fan state
```

Chiếu [tạo lệnh và xử lý ACK](Slide_Code.md#s17). Chỉ lệnh có ID hợp lệ và đúng đích mới qua bước áp dụng. PUBACK xác nhận một chặng MQTT, ACK xác nhận quyết định firmware, telemetry cho biết trạng thái thiết bị báo lại. Cần đo riêng để chứng minh quạt quay hay có lưu lượng gió. Máy chủ cấp hạn lệnh 5 giây tính từ khi tạo. Đây là mốc khác với phép đo từ lúc nhấn đến khi thấy ACK.

### 18 · Xử lý mất mạng và phục hồi dữ liệu · 35 giây

```mermaid
stateDiagram-v2
    [*] --> Online
    Online --> Offline: Connection lost
    Offline --> Offline: Local control and RAM buffering
    Offline --> Recovering: Reconnected
    Recovering --> Recovering: Fresh samples and replay
    Recovering --> Online: Queue drained
    Recovering --> Offline: Connection lost
```

Chiếu [flushSamples()](Slide_Code.md#s18). 1.024 mẫu × 5 giây tương đương khoảng 85 phút theo lý thuyết. RAM mất dữ liệu khi mất nguồn. Mẫu đo 08:49 gửi bù 08:53 được đặt tại 08:49 trên lịch sử. Mẫu cũ không làm phòng hiện online. Chỉ ra cách firmware xen mẫu mới vào hàng đợi khi phục hồi.

### 19 · Triển khai trên VPS và bảo mật · 25 giây

```mermaid
flowchart LR
    E[ESP32] -->|WSS /mqtt| N
    W[Browser] -->|HTTPS| N
    subgraph VPS[Ubuntu VPS]
        N[Nginx] -->|WebSocket 18885| M[Mosquitto]
        N -->|HTTP 18081| A[API and scheduler]
        A -->|MQTT TCP| M
        M -->|MQTT TCP| R[Receiver]
        R --> D[(SQLite per room)]
        A <--> D
        A <--> U[(Accounts and sessions)]
    end
```

Người trình bày: Nguyễn Gia Khánh theo phân công ở báo cáo 8.1. Đặt [can_access()](Slide_Code.md#s19) cạnh API. Nginx kết thúc TLS, Mosquitto giới hạn topic theo tài khoản thiết bị, API kiểm tra quyền từng phòng. Mật khẩu dùng scrypt, phiên trên SQLite. Nhóm dùng systemd quản lý dịch vụ. Mỗi quy tắc an toàn được thực thi ở hai điểm độc lập: ACL của broker đi cùng việc receiver kiểm tra lại topic, `device_id` và nguồn; hạn lệnh 5 giây ở máy chủ đi cùng cửa sổ đồng hồ 15 giây và kiểm tra `target` trên firmware. Báo cáo 3.7 có mô hình đe dọa, bảng kiểm soát theo từng lớp và các cặp phòng thủ nhiều lớp để trả lời sâu hơn. Ba thiếu sót còn lại cần nêu thẳng: OTA có chữ ký, mTLS và nhật ký quản trị. Chi tiết cấu hình ở slide dự phòng D.

<a id="part4"></a>
## 04. Trình diễn sản phẩm

### 20 · Giám sát và điều khiển thiết bị · 60 giây

Trước buổi báo cáo, chạy `python3 run.py`, mở `http://localhost:8080`, đăng nhập quản lý demo và chuẩn bị một ca học sau khoảng 30 phút trong ngày, tránh khung quạt đang chạy. Gắn nhãn **Mô phỏng cục bộ** cho cả hai slide. Giữ sẵn ảnh dự phòng dưới đây.

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–15 s | Mở room01 | [Danh sách phòng](screens/rooms.png) và [số đo hiện tại](screens/live.png) |
| 15–40 s | Chọn Thủ công, bật quạt | [ACK và trạng thái quạt ở mẫu tiếp theo](screens/manual.png) |
| 40–60 s | Trở về Tự động | [Lịch sử gần đây](screens/history.png) |

### 21 · Trình diễn chế độ tự động và lịch quạt · 60 giây

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–25 s | Chọn Tự động → Cài đặt → Kịch bản thử nghiệm → Vượt ngưỡng | Nhiệt độ và CO₂ cùng tăng, quan sát yêu cầu quạt |
| 25–45 s | Khôi phục điều kiện bình thường, mở thời khóa biểu | [Giờ học và khung bật quạt](screens/schedule.png) |
| 45–60 s | Mở cài đặt quản lý | [Ngưỡng](screens/thresholds.png) và [phân phòng giảng viên](screens/accounts.png) |

Nếu nhiệt độ hay lịch vẫn yêu cầu chạy quạt, quạt có thể tiếp tục bật khi CO₂ giảm. Giao diện hỗ trợ khôi phục ngoại lệ lịch. Tùy chỉnh và hủy ngoại lệ qua API quản lý. Nếu demo gián đoạn, chuyển sang ảnh chụp. Chuẩn bị thêm video trước buổi bảo vệ nếu có thời gian.

[Kịch bản Vượt ngưỡng](../simulator/device.py#L120) thay đổi cả hai số đo nên không tách riêng được tác động của CO₂. Xóa ca học thử sau khi trình diễn.

<a id="part5"></a>
## 05. Kiểm thử và đánh giá

### 22 · Phương pháp và kịch bản kiểm thử · 20 giây

- Kiểm thử đơn vị với ngưỡng trễ, số đo bị thiếu và quy tắc lập lịch.
- Kiểm thử tích hợp qua trình duyệt, API, MQTT, ESP32 và cơ sở dữ liệu.
- Kiểm thử khi mất kết nối, nhận dữ liệu sai định dạng và tải cao.

Gắn nhãn nguồn cho từng kết quả. Đo trên ESP32 và trình duyệt để kiểm tra độ trễ. Dùng dữ liệu tổng hợp để thử tải và so sánh chính sách thông gió trong cùng điều kiện.

### 23 · Độ trễ và kết quả nghiệm thu · 35 giây

| Mã | Mục tiêu | Kết quả và bằng chứng |
|---|---|---|
| NFR1 | ≤ 10 s | 20/20, tối đa 2,262 giây |
| NFR2a | ≤ 5 s | 10/10, tối đa 2,396 giây |
| NFR2b | Khớp trong 12 giây sau ACK | 10/10 khớp, 8/10 trong 5 giây từ lúc nhấn |
| NFR3 | ≤ 15 s | 14,973 giây, một lần đo |
| NFR4 | 7 ngày, ≤ 600 điểm | [120.960 bản ghi tổng hợp](../evaluation/results/ket-qua-chay.json), [kiểm thử giới hạn](../tests/test_receiver.py#L120) |
| NFR5 | Chặn phòng ngoài phạm vi | [Kiểm thử HTTP đạt](../tests/test_project.py#L208) |

Dùng [CSV đo thật](../evaluation/results/benchmark-cuoi-ky.csv) và [chi tiết ACK](../evaluation/results/do-tre-quat-muc-h.json). Hai lần xác nhận qua telemetry mất khoảng 5,522 và 5,526 giây. Phép đo offline sát ngưỡng, chỉ có một lần. [Bản mô phỏng](../evaluation/results/do-tre-demo-local.json) mất 15,5294 giây, vượt mục tiêu.

### 24 · Dữ liệu thực nghiệm và khả năng phục hồi · 30 giây

[Hồ sơ 60,35 giờ](../evaluation/results/do-that-vps.json) có 7 lần khởi động và nhiều khoảng trống. Nhận được 33.476/35.189 số thứ tự trong các dải quan sát, tương đương 95,13%. Đoạn liên tục bên dưới thuộc lần kiểm tra khác.

| Bằng chứng | Kết quả |
|---|---|
| [Nhận dữ liệu trực tiếp](../evaluation/results/live-receipt-run-20261221.json) | 45 giờ 12 phút 55 giây, một lần khởi động, 32.556 mẫu |
| Ngắt kết nối broker trên thiết bị thật, theo nhật ký nhóm | Mất kết nối 27 giây, gửi bù 4 mẫu |
| [Mất kết nối theo mô hình](../evaluation/results/kich-ban-offline-10-phut.csv) | Kịch bản 10 phút |

Phóng lớn thời lượng nhận liên tục. Khoảng cách lớn nhất giữa hai lần nhận trong đoạn này là 7,25 giây. Thử mất broker chứng minh gửi bù. Tình huống mất Wi-Fi trước giờ học ở slide 01 vẫn là ví dụ minh họa. Xem báo cáo H và I.2.

Chưa có đợt chạy thực tế đủ 7 ngày và nhật ký can thiệp. Không dùng kết quả tải SQLite để suy ra độ tin cậy phần cứng.

### 25 · Hiệu quả thông gió trong mô phỏng · 35 giây

**Mô phỏng bằng dữ liệu tổng hợp** · So sánh bật quạt trước giờ học với chỉ điều khiển theo ngưỡng. Ghép từng cặp cùng điều kiện, sĩ số và hạt giống ngẫu nhiên.

| Trao đổi khí | Số cặp giảm CO₂ lúc vào lớp | Chênh lệch CO₂ | Thời gian quạt tăng |
|---|---:|---:|---:|
| Chỉ tuần hoàn | 0/15 | 0 ppm | 0 phút |
| Thấp | 9/15 | −53,6 ppm | 6,8 phút |
| Trung bình | 12/15 | −133,4 ppm | 8,4 phút |
| Cao | 12/15 | −200,6 ppm | 9,8 phút |

Hai cột cuối là trung vị chênh lệch theo cặp. Trong mô hình, bật sớm giúp giảm CO₂ khi có trao đổi khí với bên ngoài nhưng kéo dài thời gian chạy quạt. [Thí nghiệm](../evaluation/results/ket-qua-thong-gio.csv) có trước hai bộ ngưỡng theo hiện diện. Cần đo thực địa trước khi kết luận về CO₂ hoặc điện năng.

### 26 · Lỗi thực tế và bài học kinh nghiệm · 30 giây

Kể lỗi thật theo báo cáo H.4. Trong lần thử Phòng 101, quạt chạy ngược trạng thái dự kiến. Nhóm đối chiếu jumper H với cấu hình kích mức thấp mặc định và chuyển sang kích mức cao trên bo đã lắp. Bài học bàn giao là ghi cả chân GPIO lẫn mức kích hoạt.

Một lỗi khác liên quan đến đồng hồ. [Hồ sơ thực địa](../evaluation/results/do-that-vps.json) ghi 210 lệnh lịch bị từ chối với lý do `Waiting for NTP`. Trước khi thử gửi lại, cần kiểm tra giờ thiết bị. Đây là bài học vận hành, chưa có bằng chứng rằng máy chủ đã tự chờ đồng hồ sẵn sàng.

<a id="part6"></a>
## 06. Kết luận và hướng phát triển

### 27 · Chi phí, hạn chế và hướng phát triển · 35 giây

| Chi phí ước tính | Đồng |
|---|---:|
| Phần cứng mỗi thiết bị, chưa tính LED hiện diện | 845.000 |
| 5 năm cho một phòng | 32.995.000 |
| 5 năm cho 10 phòng và một thiết bị dự phòng | 65.945.000 |

Gắn nhãn “Ước tính” theo báo cáo §6.4. Chi phí VPS và bảo trì ảnh hưởng lớn tới tổng chi phí. Ưu tiên thử nghiệm đủ 7 ngày, hiệu chỉnh radar, đo lưu lượng và điện năng trước khi kết luận về hiệu quả. Lộ trình bảo mật gồm cập nhật OTA có chữ ký, khôi phục phiên bản cũ, mTLS và nhật ký quản trị.

### 28 · Đóng góp thành viên và kết luận · 25 giây

> Khi mất mạng, ESP32 vẫn có thể kích rơ-le theo lịch đã lưu nếu đồng hồ hợp lệ và thiết bị ở chế độ tự động.

Trở lại trục thời gian slide 01. Thay đổi lịch trong lúc mất mạng phải chờ đồng bộ. Phân công theo báo cáo 8.1 và phụ lục L: Bùi Tiến Dũng phụ trách thiết bị và firmware, Nguyễn Thị Hải Linh phụ trách backend cùng dashboard, Nguyễn Gia Khánh phụ trách VPS, triển khai và bảo mật. Kết thúc bằng hỏi đáp.

## Slide dự phòng

| Slide | Câu hỏi | Tài liệu mở sẵn |
|---|---|---|
| A | Vì sao rơ-le hoặc radar hoạt động khác cấu hình mặc định? | [Sơ đồ đấu nối](ESP32_Wiring.drawio.xml), báo cáo D, H.4–H.5 |
| B | Vì sao tự viết backend? | [So sánh với ThingsBoard và 9 bài lab](Assignments_and_IoT_Backend.md) |
| C | Mẫu phát lại được lưu và truy vấn thế nào? | [ERD tám bảng](Database_Schema.mmd), phụ lục E, [kiểm thử gửi bù](../tests/test_receiver.py#L80) |
| D | Khi bàn giao, cần kiểm tra quyền truy cập và TLS thế nào? | [Cấu hình triển khai](Slide_Code.md#s19), [thiết kế bảo mật](IoT_Group11_Report.md#37-security-design) ở báo cáo 3.7, hồ sơ J và K |
| E | Mỗi thành viên phụ trách gì? | [Bảng phân công đã điền tên và MSSV](IoT_Group11_Report.md#81-role-allocation-by-architecture-layer) ở báo cáo 8.1; còn thiếu work log 8.2 và đánh giá đồng cấp L.2 |
| F | API nào cho phép thay đổi lịch? | Báo cáo F và [máy chủ HTTP](../backend/server.py) |
| G | Chi phí, tiêu chí bảo mật và phép đo lấy từ đâu? | Báo cáo B, I, J, chương 9 và [dữ liệu gốc](../evaluation/results/) |

Trước khi chiếu, rà lại các nhãn “Tình huống minh họa”, “Mô phỏng cục bộ”, “Đo thực tế”, “Theo mô hình”, “Dữ liệu tổng hợp” và “Ước tính”. Không đưa thông tin đăng nhập, cấu hình Wi-Fi riêng hoặc dữ liệu tài khoản thật vào ảnh chụp.
