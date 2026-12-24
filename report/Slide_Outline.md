# Giám sát môi trường và thông gió chủ động cho phòng học

**IT4735E · Nhóm 11 · 26 slide · 15 phút, gồm 2 phút demo**

Dùng bảng dưới làm mục lục. Thời lượng đã tính cả trang bìa, chưa tính hỏi đáp.

| Phần | Trang | Thời lượng |
|---|---|---|
| [01. Giới thiệu đề tài và phân tích yêu cầu](#part1) | 01–04 | 2 phút |
| [02. Kiến trúc và thiết kế hệ thống](#part2) | 05–11 | 3 phút |
| [03. Triển khai hệ thống](#part3) | 12–18 | 5 phút |
| [04. Trình diễn sản phẩm](#part4) | 19–20 | 2 phút |
| [05. Kiểm thử và đánh giá](#part5) | 21–24 | 2 phút |
| [06. Kết luận và hướng phát triển](#part6) | 25–26 | 1 phút |

[Đoạn mã cho slide 05–18](Slide_Code.md) · [Bản rút gọn 12 phút](Slide_Outline_12min.md) · [Báo cáo và phụ lục](IoT_Group11_Report.md)

**Câu chuyện xuyên suốt.** Một lớp học bắt đầu lúc 09:00. ESP32 đã nhận lịch bật quạt lúc 08:50. Wi-Fi mất lúc 08:48. Đặt câu hỏi ở slide 01, giải thích cơ chế ở slide 08, trả lời ở slide 14 và đối chiếu với bằng chứng ở slide 23. Đây là tình huống minh họa. Các phép đo thực tế có nguồn riêng.

<a id="part1"></a>
## 01. Giới thiệu đề tài và phân tích yêu cầu

### 01 · Giám sát môi trường và thông gió chủ động cho phòng học · 20 giây

> Mất Wi-Fi lúc 08:48. Quạt có bật lúc 08:50 để chuẩn bị cho tiết học lúc 09:00 không?

Chiếu tên môn, nhóm, tên và MSSV đã xác nhận. Dùng ảnh mạch thật nếu có hoặc [ảnh dashboard](screens/live.png) ghi rõ “Mô phỏng cục bộ”. Phòng đông người có thể tích tụ CO₂. Nếu đợi đến khi giảng viên vào phòng mới bật quạt, ta bỏ lỡ thời gian chuẩn bị trước tiết học.

### 02 · Mục tiêu đề tài · 30 giây

- Theo dõi nhiệt độ, độ ẩm, CO₂ và sự hiện diện trong phòng.
- Bật quạt trước giờ học 5, 10 hoặc 15 phút.
- Duy trì điều khiển tại phòng khi mất kết nối mạng.

Vẽ chu trình Cảm biến → MQTT → Xử lý dữ liệu và lịch học → Rơ-le quạt. Liên hệ bốn bước thu thập, truyền, phân tích và hành động với mục tiêu quản lý nhiều phòng.

### 03 · Người dùng và yêu cầu chức năng · 35 giây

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

### 04 · Tiêu chí nghiệm thu · 35 giây

| Mã | Phép đo | Mục tiêu |
|---|---|---|
| NFR1 | Từ lúc đo đến khi hiển thị | ≤ 10 giây |
| NFR2a | Từ lúc nhấn đến khi thấy ACK ứng dụng | ≤ 5 giây |
| NFR2b | Mẫu mới sau lệnh | Đối chiếu riêng trạng thái quạt |
| NFR3 | Từ mẫu cuối đến khi báo mất kết nối | ≤ 15 giây |
| NFR4 | Lưu trữ và truy vấn lịch sử | 7 ngày, ≤ 600 điểm |
| NFR5 | Giảng viên truy cập phòng chưa được giao | Từ chối cả đọc và ghi |

Dùng lại các mã này ở slide 22 và 24. Phân biệt chu kỳ lấy mẫu 5 giây với độ trễ hiển thị. NFR2a dừng đồng hồ khi người dùng thấy ACK. Xem báo cáo A.

<a id="part2"></a>
## 02. Kiến trúc và thiết kế hệ thống

### 05 · Kiến trúc tổng thể hệ thống · 30 giây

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

### 06 · Thiết kế phần cứng · 20 giây

| Linh kiện | Kết nối | Vai trò |
|---|---|---|
| DHT22 | GPIO27 | Đo nhiệt độ và độ ẩm |
| MH-Z19/C8 | UART RX16 / TX17 | CO₂ |
| LD2420 OT2 | GPIO32 | Phát hiện hiện diện |
| Rơ-le | GPIO26, kích mức cao | Điều khiển quạt |
| LED | GPIO23 / GPIO25 | Hiện diện / cảnh báo |

Đặt [sơ đồ đấu nối draw.io](ESP32_Wiring.drawio.xml) bên cạnh bảng. ESP32 có Wi-Fi tích hợp, radar hỗ trợ phát hiện chuyển động nhỏ. Cần thử thêm với người ngồi yên. Mạch dùng nguồn liên tục. Đối chiếu [cấu hình GPIO](Slide_Code.md#s06) với [ghi chép hiện diện](Occupancy_and_Ventilation.md).

### 07 · Thiết kế truyền thông · 20 giây

```mermaid
flowchart LR
    E[ESP32] -->|Telemetry and ACK| B[Mosquitto]
    B -->|Telemetry and ACK| R[Receiver]
    A[API and scheduler] -->|Command| B
    B -->|Command| E
    W[Browser] <-->|HTTPS REST| A
```

Sơ đồ logic đã lược Nginx. Chiếu [ba topic](Slide_Code.md#s07) cạnh hình. Mỗi phòng dùng tiền tố riêng, QoS 1, không retain trên VPS. MQTT hỗ trợ đẩy lệnh bất đồng bộ, REST phục vụ truy vấn có phiên đăng nhập. ESP32 đồng bộ giờ qua SNTP và có thể lấy Date qua HTTPS khi cần.

### 08 · Phân chia xử lý giữa ESP32 và máy chủ · 25 giây

```mermaid
flowchart LR
    A[Timetable] --> B[Server computes windows]
    B -->|Schedule and revision| C[ESP32 saves to NVS]
    C --> D[Local clock and sensors]
    D --> E[Relay]
    C -->|ACK and reported revision| B
```

Chiếu [saveSchedule()](Slide_Code.md#s08) cạnh sơ đồ. Máy chủ quản lý nhiều phòng, thiết bị quyết định đầu ra rơ-le. Khi mất mạng, thay đổi mới của quản lý chưa thể đến phòng. Phân biệt lịch trong NVS với mẫu chưa gửi trong RAM.

### 09 · Thiết kế phần mềm · 30 giây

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

### 10 · Thiết kế cơ sở dữ liệu · 35 giây

```mermaid
flowchart LR
    subgraph Room[One SQLite database per room]
        R["readings · PK id<br/>received, observed, payload"]
        C["commands · PK id<br/>created, status, payload, response"]
        S["schedule_commands<br/>PK source + revision"]
        T["timetable · PK id<br/>title, start, end"]
        L["plan_leads<br/>PK source + key + start"]
        O["plan_overrides<br/>PK source + key"]
        S -.->|id| C
        L -.->|class key| T
        O -.->|class key| T
    end
    subgraph Accounts[Shared accounts.sqlite]
        U["lecturers · PK name<br/>rooms, enabled"]
        V["sessions · PK token_hash<br/>username, expires"]
        V -.->|lecturer username| U
    end
```

Sơ đồ rút gọn dùng PK cho khóa chính. Nét đứt chỉ quan hệ do mã ứng dụng đối chiếu, không phải ràng buộc khóa ngoại trong SQLite. Mỗi phòng có tệp riêng cho số đo, lệnh và lịch. Tài khoản giảng viên và phiên đăng nhập dùng chung một tệp để một người có thể truy cập nhiều phòng được giao.

Minh họa bằng một mẫu gửi bù. Chỉ mục duy nhất theo nguồn và mã mẫu ngăn ghi trùng. Chỉ mục thời gian dùng thời điểm đo nếu có, nếu thiếu thì dùng thời điểm nhận. Xem [lược đồ và chỉ mục](Slide_Code.md#s10).

### 11 · Lựa chọn công nghệ và giải pháp · 20 giây

Đối chiếu [các thành phần triển khai](Slide_Code.md#s11) với những phương án nhóm đã cân nhắc.

| Lựa chọn                   | Phương án khác                    | Lý do                                   |
| -------------------------- | --------------------------------- | --------------------------------------- |
| MQTT                       | Truy vấn HTTP định kỳ             | Gửi lệnh bất đồng bộ đến thiết bị       |
| SQLite theo phòng          | PostgreSQL                        | Dễ triển khai với một máy chủ xử lý     |
| Dịch vụ Python trên Ubuntu | ThingsBoard                       | Tùy chỉnh thuật toán lập lịch và gửi bù |
| Điều khiển tại biên        | Điều khiển hoàn toàn trên đám mây | Vẫn ra quyết định khi mất mạng          |

Nhắc C++/Arduino, hàng đợi FreeRTOS và giao diện HTML/CSS/JS. Tự vận hành VPS đòi hỏi nhóm quản lý TLS, dịch vụ và sao lưu. Tham khảo [so sánh với Lab 9](Assignments_and_IoT_Backend.md). Để cấu hình triển khai cho slide 18.

<a id="part3"></a>
## 03. Triển khai hệ thống

### 12 · Vòng lặp trên ESP32 và chu kỳ lấy mẫu · 35 giây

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

Chiếu [loop()](Slide_Code.md#s12). Chỉ vào vị trí kiểm tra thời gian sau khi xử lý radar, điều khiển và MQTT. Trong khoảng chờ chu kỳ đo tiếp theo, firmware vẫn xử lý lệnh và cập nhật LED.

### 13 · Điều khiển quạt theo hiện diện và ngưỡng trễ · 55 giây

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

Chiếu [quyết định rơ-le](Slide_Code.md#s13). Mất tín hiệu radar bắt đầu hai bộ đếm độc lập. Chỉ báo hiện diện giữ 3 giây, ngưỡng nhiệt độ chuyển sau 120 giây mặc định. Phòng có người, nhiệt độ từ 27 xuống 25 °C vẫn giữ yêu cầu bật. Mỗi cảm biến giữ trạng thái yêu cầu riêng khi số đo lỗi. Độ ẩm tham gia cảnh báo. Có thể cho bảng và đoạn mã xuất hiện lần lượt.

### 14 · Vì sao quạt bật lúc 08:50? · 55 giây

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

### 15 · Từ cảm biến đến bảng điều khiển · 40 giây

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

Chiếu [unique index và INSERT](Slide_Code.md#s15). MQTT QoS 1 cho phép giao lặp. Minh họa hai bản tin cùng mã mẫu và nguồn chỉ sinh một bản ghi trong CSDL phòng. PUBACK không chứng minh SQLite đã ghi xong.

### 16 · Trạng thái “Đã áp dụng” xác nhận điều gì? · 45 giây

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

Chiếu [tạo lệnh và xử lý ACK](Slide_Code.md#s16). Chỉ lệnh có ID hợp lệ và đúng đích mới qua bước áp dụng. PUBACK xác nhận một chặng MQTT, ACK xác nhận quyết định firmware, telemetry cho biết trạng thái thiết bị báo lại. Cần đo riêng để chứng minh quạt quay hay có lưu lượng gió.

### 17 · Vận hành khi mất mạng và gửi bù dữ liệu · 40 giây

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

Chiếu [flushSamples()](Slide_Code.md#s17). 1.024 mẫu × 5 giây tương đương khoảng 85 phút theo lý thuyết. RAM mất dữ liệu khi mất nguồn. Mẫu đo 08:49 gửi bù 08:53 được đặt tại 08:49 trên lịch sử. Mẫu cũ không làm phòng hiện online. Chỉ ra cách firmware xen mẫu mới vào hàng đợi khi phục hồi.

### 18 · Triển khai trên VPS và phân quyền · 30 giây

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

Đặt [can_access()](Slide_Code.md#s18) cạnh API. Nginx kết thúc TLS, Mosquitto giới hạn topic theo tài khoản thiết bị, API kiểm tra quyền từng phòng. Mật khẩu dùng scrypt, phiên trên SQLite. Nhóm dùng systemd quản lý dịch vụ. Chi tiết cấu hình ở slide dự phòng D.
<a id="part4"></a>
## 04. Trình diễn sản phẩm

### 19 · Giám sát trực tiếp và điều khiển thủ công · 60 giây

Trước buổi báo cáo, chạy `python3 run.py`, mở `http://localhost:8080`, đăng nhập quản lý demo và chuẩn bị một ca học trong 24 giờ tới. Gắn nhãn **Mô phỏng cục bộ** cho cả hai slide. Giữ sẵn ảnh dự phòng dưới đây.

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–15 s | Mở room01 | [Danh sách phòng](screens/rooms.png) và [số đo hiện tại](screens/live.png) |
| 15–40 s | Chọn Thủ công, bật quạt | [ACK và trạng thái quạt ở mẫu tiếp theo](screens/manual.png) |
| 40–60 s | Trở về Tự động | [Lịch sử gần đây](screens/history.png) |

### 20 · Điều khiển tự động và thời khóa biểu · 60 giây

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–25 s | Chọn kịch bản CO₂ cao ở chế độ tự động | CO₂ tăng và yêu cầu bật quạt |
| 25–45 s | Khôi phục điều kiện bình thường, mở thời khóa biểu | [Giờ học và khung bật quạt](screens/schedule.png) |
| 45–60 s | Mở cài đặt quản lý | [Ngưỡng](screens/thresholds.png) và [phân phòng giảng viên](screens/accounts.png) |

Nếu nhiệt độ hay lịch vẫn yêu cầu chạy quạt, quạt có thể tiếp tục bật khi CO₂ giảm. Giao diện hỗ trợ khôi phục ngoại lệ lịch. Tùy chỉnh và hủy ngoại lệ qua API quản lý. Nếu demo gián đoạn, chuyển sang ảnh chụp. Chuẩn bị thêm video trước buổi bảo vệ nếu có thời gian.

<a id="part5"></a>
## 05. Kiểm thử và đánh giá

### 21 · Chiến lược kiểm thử và một lỗi phần cứng · 30 giây

- Kiểm thử đơn vị với ngưỡng trễ, số đo bị thiếu và quy tắc lập lịch.
- Kiểm thử tích hợp qua trình duyệt, API, MQTT, ESP32 và cơ sở dữ liệu.
- Kiểm thử khi mất kết nối, nhận dữ liệu sai định dạng và tải cao.

Kể lỗi thật theo báo cáo H.4. Trong lần thử Phòng 101, quạt chạy ngược trạng thái dự kiến. Nhóm đối chiếu jumper H với cấu hình kích mức thấp mặc định và chuyển sang kích mức cao trên bo đã lắp. Bài học bàn giao là ghi cả chân GPIO lẫn mức kích hoạt.

### 22 · Độ trễ từ ESP32 qua VPS đến Firefox · 35 giây

| Mã | Mục tiêu | Kết quả trên phần cứng |
|---|---|---|
| NFR1 | ≤ 10 s | 20/20, tối đa 2,262 giây |
| NFR2a | ≤ 5 s | 10/10, tối đa 2,396 giây |
| NFR2b | Trạng thái quạt khớp lệnh | 10/10 khớp, 8/10 trong 5 giây từ lúc nhấn |
| NFR3 | ≤ 15 s | 14,973 giây, một lần đo |

Dùng [CSV đo thật](../evaluation/results/benchmark-cuoi-ky.csv) và [chi tiết ACK](../evaluation/results/do-tre-quat-muc-h.json). Hai lần xác nhận qua telemetry mất khoảng 5,522 và 5,526 giây. Phép đo offline sát ngưỡng, chỉ có một lần. [Bản mô phỏng](../evaluation/results/do-tre-demo-local.json) mất 15,5294 giây, vượt mục tiêu.

### 23 · Phục hồi kết nối và thời gian nhận dữ liệu liên tục · 30 giây

| Bằng chứng | Kết quả |
|---|---|
| [Nhận dữ liệu trực tiếp](../evaluation/results/live-receipt-run-20261221.json) | 45 giờ 12 phút 55 giây, một lần khởi động, 32.556 mẫu |
| Ngắt kết nối broker trên thiết bị thật, theo nhật ký nhóm | Mất kết nối 27 giây, gửi bù 4 mẫu |
| [Mất kết nối theo mô hình](../evaluation/results/kich-ban-offline-10-phut.csv) | Kịch bản 10 phút |

Phóng lớn thời lượng nhận liên tục. Khoảng cách lớn nhất giữa hai lần nhận trong đoạn này là 7,25 giây. Thử mất broker chứng minh gửi bù. Tình huống mất Wi-Fi trước giờ học ở slide 01 vẫn là ví dụ minh họa. Xem báo cáo H và I.2.

### 24 · Lưu trữ, phân quyền và các mục còn thiếu · 25 giây

- NFR4 · [Tải thử bằng dữ liệu tổng hợp](../evaluation/results/ket-qua-chay.json) gồm 120.960 bản ghi, [giới hạn truy vấn lịch sử](../tests/test_receiver.py#L120) là 600 điểm.
- NFR5 · [Kiểm thử phân quyền qua HTTP](../tests/test_project.py#L208) kiểm tra quyền truy cập phòng của giảng viên.
- Còn thiếu đợt chạy thực tế 7 ngày, tỷ lệ nhận mẫu và nhật ký can thiệp.

Tách tải SQLite tương đương 7 ngày khỏi vận hành phần cứng liên tục. Chưa đủ dữ liệu để kết luận về độ tin cậy cả tuần.

<a id="part6"></a>
## 06. Kết luận và hướng phát triển

### 25 · Chi phí triển khai và hướng phát triển · 35 giây

| Chi phí ước tính | Đồng |
|---|---:|
| Phần cứng mỗi thiết bị, chưa tính LED hiện diện | 845.000 |
| 5 năm cho một phòng | 32.995.000 |
| 5 năm cho 10 phòng và một thiết bị dự phòng | 65.945.000 |

Gắn nhãn “Ước tính” theo báo cáo §6.4. Chi phí VPS và bảo trì ảnh hưởng lớn tới tổng chi phí. Ưu tiên thử nghiệm đủ 7 ngày, hiệu chỉnh radar, đo lưu lượng và điện năng trước khi kết luận về hiệu quả. Lộ trình bảo mật gồm cập nhật OTA có chữ ký, khôi phục phiên bản cũ, mTLS và nhật ký quản trị.

### 26 · Điều gì xảy ra lúc 08:50? · 25 giây

> Khi mất mạng, ESP32 vẫn có thể kích rơ-le theo lịch đã lưu nếu đồng hồ hợp lệ và thiết bị ở chế độ tự động.

Trở lại trục thời gian slide 01. Thay đổi lịch trong lúc mất mạng phải chờ đồng bộ. Thêm dòng đóng góp theo tên thật, phần việc và commit hoặc test đã xác nhận. Kết thúc bằng hỏi đáp.

## Slide dự phòng

| Slide | Câu hỏi | Tài liệu mở sẵn |
|---|---|---|
| A | Vì sao rơ-le hoặc radar hoạt động khác cấu hình mặc định? | [Sơ đồ đấu nối](ESP32_Wiring.drawio.xml), báo cáo D, H.4–H.5 |
| B | Vì sao tự viết backend? | [So sánh với ThingsBoard và 9 bài lab](Assignments_and_IoT_Backend.md) |
| C | Mẫu phát lại được lưu và truy vấn thế nào? | Sơ đồ CSDL ở phụ lục E, [kiểm thử gửi bù](../tests/test_receiver.py#L80) |
| D | Khi bàn giao, cần kiểm tra quyền truy cập và TLS thế nào? | [Cấu hình triển khai](Slide_Code.md#s18), báo cáo J–K |
| E | Mỗi thành viên phụ trách gì? | Báo cáo 8 và L, bổ sung tên, MSSV và bằng chứng trước buổi trình bày |

Trước khi chiếu, rà lại các nhãn “Tình huống minh họa”, “Mô phỏng cục bộ”, “Đo thực tế”, “Theo mô hình”, “Dữ liệu tổng hợp” và “Ước tính”. Không đưa thông tin đăng nhập, cấu hình Wi-Fi riêng hoặc dữ liệu tài khoản thật vào ảnh chụp.
