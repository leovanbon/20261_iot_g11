# Giám sát môi trường và thông gió chủ động cho phòng học

**IT4735E · Nhóm 11 · 28 slide · 15 phút, gồm 2 phút demo**

Dùng bảng dưới làm mục lục. Báo cáo chính [README.md](../README.md) là nguồn đối chiếu lập luận và phụ lục A–L. Thời lượng đã tính cả trang bìa, chưa tính hỏi đáp.

| Phần | Trang | Thời lượng |
|---|---|---|
| [01. Giới thiệu đề tài và phân tích yêu cầu](#part1) | 01–04 | 1 phút 30 giây |
| [02. Kiến trúc và thiết kế hệ thống](#part2) | 05–10 | 3 phút |
| [03. Triển khai hệ thống](#part3) | 11–19 | 5 phút |
| [04. Trình diễn sản phẩm](#part4) | 20–21 | 2 phút |
| [05. Kiểm thử và đánh giá](#part5) | 22–26 | 2 phút 30 giây |
| [06. Kết luận và hướng phát triển](#part6) | 27–28 | 1 phút |

[Đoạn mã cho slide 05–19](Slide_Code.md) · [Báo cáo chính](../README.md)

**Câu chuyện xuyên suốt.** Một lớp học bắt đầu lúc 09:00. ESP32 đã nhận lịch bật quạt lúc 08:50. Wi-Fi mất lúc 08:48. Đặt câu hỏi ở slide 01, giải thích cơ chế ở slide 09, trả lời ở slide 14 và đối chiếu với bằng chứng ở slide 24. Đây là tình huống minh họa. Các phép đo thực tế có nguồn riêng.

**Cách đọc ghi chú.** Mỗi slide có bốn dòng: **Nói** là thông điệp chính cần lời, **Chỉ vào** là vị trí cần trỏ trên slide, **Chuyển tiếp** là câu nối sang slide sau, **Nếu bị hỏi** là câu hỏi thường gặp kèm nơi tra trả lời. Hai slide demo thay **Chuyển tiếp** bằng kịch bản thao tác. Không đọc nguyên văn ghi chú; dùng như khung lời.

<a id="part1"></a>
## 01. Giới thiệu đề tài và phân tích yêu cầu

### 01 · Giám sát môi trường và thông gió chủ động cho phòng học · 15 giây

> Mất Wi-Fi lúc 08:48. Quạt có bật lúc 08:50 để chuẩn bị cho tiết học lúc 09:00 không?

Chiếu tên môn, nhóm và ba thành viên đã xác nhận: Bùi Tiến Dũng 202416167, Nguyễn Thị Hải Linh 202416263, Nguyễn Gia Khánh 202416803. Dùng ảnh mạch thật nếu có hoặc [ảnh dashboard](screens/live.png) ghi rõ “Mô phỏng cục bộ”. Phòng đông người có thể tích tụ CO₂. Nếu đợi đến khi giảng viên vào phòng mới bật quạt, ta bỏ lỡ thời gian chuẩn bị trước tiết học.

**Nói** · Một câu duy nhất: lớp 09:00 cần quạt chạy từ 08:50, Wi-Fi vừa mất lúc 08:48, cả buổi báo cáo sẽ trả lời câu hỏi này.
**Chỉ vào** · Ảnh mạch thật nếu có; nếu không, ảnh dashboard kèm nhãn “Mô phỏng cục bộ”.
**Chuyển tiếp** · “Vì sao phải bật quạt trước giờ học” dẫn sang slide 02.

### 02 · Đặt vấn đề và mục tiêu · 25 giây

- Theo dõi nhiệt độ, độ ẩm, CO₂ và sự hiện diện trong phòng.
- Bật quạt trước giờ học 5, 10 hoặc 15 phút.
- Duy trì điều khiển tại phòng khi mất kết nối mạng.

Vẽ chu trình Cảm biến → MQTT → Xử lý dữ liệu và lịch học → Rơ-le quạt. Liên hệ bốn bước thu thập, truyền, phân tích và hành động với mục tiêu quản lý nhiều phòng.

Phạm vi thử nghiệm gồm một phòng có ESP32 thật và các phòng mô phỏng. Mục tiêu là chủ động chạy quạt. Hiệu quả giảm CO₂ còn phụ thuộc vào trao đổi khí với bên ngoài.

**Nói** · Ba mục tiêu theo thứ tự: đo đủ bốn đại lượng mỗi 5 giây, chủ động thông gió trước giờ học, giữ điều khiển tại phòng khi mất mạng. Mục tiêu số ba là điều khiến hệ thống khác bản demo điều khiển từ xa thông thường.
**Chỉ vào** · Vòng bốn bước; nhấn mạnh quyết định cuối cùng nằm ở ESP32, không phải máy chủ.
**Chuyển tiếp** · “Ai dùng hệ thống và cần gì” sang slide 03.
**Nếu bị hỏi** · “Vì sao không dùng nền tảng có sẵn?” → mở slide dự phòng B kèm [so sánh ThingsBoard](Assignments_and_IoT_Backend.md).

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

**Nói** · Hai vai trò, bốn quyền: cả hai xem số đo; cả hai điều khiển quạt; chỉ quản lý sửa ngưỡng và thời khóa biểu; chỉ quản lý tạo tài khoản giảng viên.
**Chỉ vào** · Sơ đồ vai trò; quyền được kiểm tra lại ở mỗi yêu cầu, không chỉ ở lúc đăng nhập.
**Nếu bị hỏi** · “Chặn giảng viên xem phòng khác thế nào?” → NFR5 và [kiểm thử phân quyền HTTP](../tests/test_project.py#L208) trả 403 (báo cáo A.2).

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

**Nói** · Đọc sáu dòng từ trên xuống. Hai điểm dễ nhầm: chu kỳ lấy mẫu 5 giây không phải độ trễ hiển thị; NFR2a dừng đồng hồ ở ACK, NFR2b kiểm tra mẫu mới riêng trong cửa sổ 12 giây.
**Chỉ vào** · Bảng sáu dòng; khẳng định các mã sẽ dùng lại ở slide 23 để đối chiếu kết quả.
**Nếu bị hỏi** · “Vì sao chọn mốc 10, 5, 15 giây?” → nguyên tắc của môn học: mục tiêu phải đo được bằng số và phép thử cụ thể, không ghi “nhanh” chung chung (báo cáo 2.3).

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

**Nói** · Đi bốn lớp và nêu giao thức từng chặng: GPIO và UART trong phòng, MQTT trên WSS ra internet, MQTT TCP trên loopback nội bộ, HTTPS REST cho trình duyệt. Một cổng công khai duy nhất là 443.
**Chỉ vào** · Hai màu đường đi: số đo đi lên màu một, lệnh đi xuống màu hai. Ghi rõ phần nhóm viết và phần dùng sẵn.
**Chuyển tiếp** · “Từng lớp chọn phần cứng và giao thức ra sao” sang slide 06.
**Nếu bị hỏi** · “Vì sao không CoAP hay HTTP polling?” → bảng cân nhắc và loại lựa chọn trong báo cáo 3.3.

### 06 · Lựa chọn phần cứng và cảm biến · 25 giây

| Thành phần | Vì sao chọn | Giới hạn cần kiểm tra |
|---|---|---|
| ESP32 | Có Wi-Fi và đủ giao tiếp cho cảm biến, rơ-le | Cần cấp nguồn liên tục |
| DHT22 | Đo nhiệt độ và độ ẩm trên cùng cảm biến | Phải xử lý số đo thiếu |
| MH-Z19/C8 | Đo CO₂ qua UART | Cần thời gian làm nóng, chưa có chứng nhận hiệu chuẩn |
| LD2420 | Phát hiện chuyển động nhỏ qua radar | Cần thử với người ngồi yên ở nhiều vị trí |

Dùng ảnh linh kiện có sẵn của nhóm khi dựng slide. Giải thích [cách firmware nhận biết số đo CO₂ hợp lệ](Slide_Code.md#s06).

**Nói** · Đọc bốn dòng theo cột “vì sao chọn” rồi “giới hạn”. Nhấn: CO₂ là đại lượng quyết định bài toán, không dùng cảm biến VOC thay thế; radar thân thiện riêng tư hơn camera nhưng cần kiểm chứng người ngồi yên.
**Chỉ vào** · Ảnh linh kiện thật khi dựng slide.
**Nếu bị hỏi** · “Đổi BME280 được không?” → đắt hơn, cần I2C thêm chân, và vẫn không đo CO₂ trực tiếp (báo cáo 3.2).

### 07 · Sơ đồ đấu nối và thiết bị thực tế · 25 giây

| Linh kiện | Kết nối | Vai trò |
|---|---|---|
| DHT22 | GPIO27 | Đo nhiệt độ và độ ẩm |
| MH-Z19/C8 | UART RX16 / TX17 | CO₂ |
| LD2420 OT2 | GPIO32 | Phát hiện hiện diện |
| Rơ-le | GPIO26, kích mức cao | Điều khiển quạt |
| LED | GPIO23 / GPIO25 | Hiện diện / cảnh báo |

Đặt [sơ đồ đấu nối draw.io](ESP32_Wiring.drawio.xml) bên cạnh bảng. Đối chiếu [chân GPIO](Slide_Code.md#s07) với ảnh mạch thật khi có. Chú thích rõ GPIO32 và mức kích cao trên mạch đã lắp. Cấu hình mặc định là GPIO33 và kích mức thấp.

**Nói** · Đọc bảng chân, rồi nhấn hai khác biệt so với cấu hình mặc định của mã nguồn: radar ở GPIO32 chứ không phải GPIO33, rơ-le kích mức cao chứ không phải mức thấp.
**Chỉ vào** · [Sơ đồ draw.io](ESP32_Wiring.drawio.xml); GPIO23 là LED hiện diện, GPIO25 là LED cảnh báo.
**Nếu bị hỏi** · “Vì sao lệch mặc định?” → hai lỗi thật H.4 và H.5; bài học bàn giao là ghi cả chân lẫn mức kích hoạt (báo cáo D).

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

**Nói** · Ba topic cho mỗi phòng: telemetry đi lên, command đi xuống, ack xác nhận. QoS 1, không retain trên VPS. Thiết bị đẩy qua MQTT, trình duyệt kéo qua REST; hai luồng tách bạch để trình duyệt không dùng chung kênh với thiết bị.
**Chỉ vào** · [Ba topic](Slide_Code.md#s08); nói rõ sơ đồ đã lược Nginx cho gọn, thật ra mọi thứ đi qua Nginx.
**Nếu bị hỏi** · “Vì sao WSS?” → tái dùng một cổng 443 đã có TLS của Nginx; thiết bị không cần mở cổng riêng ra internet (báo cáo 3.3).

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

**Nói** · Kể một luồng cụ thể: giảng viên lưu buổi học, API kiểm tra quyền và ghi CSDL, scheduler tính khung giờ kèm thời gian bật trước, module lệnh phát bản tin có phiên bản, ESP32 xác nhận và bộ điều khiển quyết định rơ-le. Đổi cách tính lịch không phải đổi giao thức MQTT.
**Chỉ vào** · [Tệp tương ứng từng khối](Slide_Code.md#s09); dừng ở hai khối Plan và Sync để chỉ ranh giới.
**Chuyển tiếp** · “Dữ liệu nằm ở đâu, giữ bao lâu” sang slide 10.
**Nếu bị hỏi** · “Vì sao tự viết backend thay ThingsBoard?” → tự chủ cách lập lịch, gửi bù và phân quyền theo phòng; đổi lại nhóm tự quản chứng chỉ, sao lưu và dịch vụ.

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

**Nói** · Đọc phép nhân: 720 mẫu mỗi giờ, 17.280 mỗi ngày, 120.960 trong 7 ngày nếu gửi đủ. Ba quyết định trong bảng là ba câu trả lời cho ba vấn đề của dữ liệu thời gian trên MQTT.
**Chỉ vào** · [Chỉ mục thời gian](Slide_Code.md#s10) khi có câu hỏi chi tiết; [ERD tám bảng](Database_Schema.mmd) để mở dự phòng C.
**Nếu bị hỏi** · “Vì sao SQLite thay PostgreSQL?” → một máy chủ, một tiến trình, mỗi phòng một tệp; tránh vận hành thêm dịch vụ CSDL (báo cáo 3.5 và K). “Vì sao 600 điểm?” → giữ kích thước biểu đồ và thời gian truy vấn ổn định; tải 7 ngày đạt trung vị 294,68 ms (báo cáo 5.5).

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

**Nói** · Vòng loop không bao giờ chặn mạng: radar, bộ điều khiển và MQTT được xử lý trong từng vòng; sau đủ 5 giây mới đọc cảm biến môi trường. CO₂ có bốn trạng thái tách bạch: ok, warmup, uart_error, out_of_range; số đo lỗi thành null chứ không thành 0.
**Chỉ vào** · [loop()](Slide_Code.md#s11); điểm kiểm tra 5 giây nằm sau radar, điều khiển và MQTT.
**Nếu bị hỏi** · “DHT22 treo thì sao?” → số đo NaN đánh dấu `sensor_error`, LED cảnh báo sáng, yêu cầu nhiệt bị bỏ qua nhưng CO₂ vẫn hoạt động (báo cáo 4.1).

### 12 · Phát hiện hiện diện bằng radar LD2420 · 30 giây

```mermaid
flowchart LR
    R[LD2420 OT2] --> H[3 s presence hold]
    H --> L[Green LED and presence flag]
    R --> V[120 s vacancy timer]
    V --> P[Occupied or vacant limits]
```

Khi radar ngừng báo người, [hai bộ đếm](Slide_Code.md#s12) cùng tính từ lần phát hiện gần nhất. Cờ hiện diện giữ 3 giây. Mặc định sau 120 giây liên tục không phát hiện người, thiết bị mới chuyển ngưỡng nhiệt độ. Có tín hiệu mới thì trở lại ngưỡng có người ngay. Độ phủ thực tế tại từng chỗ ngồi còn cần kiểm chứng.

**Nói** · Hai bộ đếm song song: cờ hiện diện giữ 3 giây để chống nhấp nháy; bộ đếm vắng 120 giây (chỉnh được 5 đến 1800 giây) quyết định đổi bộ ngưỡng nhiệt độ. CO₂ không phụ thuộc hiện diện.
**Chỉ vào** · [Hai bộ đếm](Slide_Code.md#s12); LED xanh GPIO23 phản ánh ba trạng thái: đang phát hiện, giữ 3 giây, hết giữ.
**Nếu bị hỏi** · “Radar báo sai khi có người thì sao?” → thừa nhận H.11: quan sát không đều, chưa có bản ghi có nhãn độc lập; lộ trình đặt việc đo độ phủ từng chỗ ngồi ở mức ưu tiên cao.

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

**Nói** · Hai yêu cầu độc lập: nhiệt độ theo cặp ngưỡng của phiên bản hiện diện, CO₂ theo cặp 1000/800 ppm cố định. Thiếu cảm biến chỉ mất riêng yêu cầu của cảm biến đó. Chế độ thủ công đè lên mọi yêu cầu tự động. Độ ẩm chỉ vào cảnh báo, không vào điều khiển.
**Chỉ vào** · [Quyết định rơ-le](Slide_Code.md#s13); đọc bảng ngưỡng kèm nguồn: bo nâng cấp 26/24 °C, cài mới 30/28 °C, phòng vắng 35/33 °C.
**Nếu bị hỏi** · “27 °C thì quạt thế nào với ngưỡng 26/24?” → giữ bật cho đến khi xuống dưới 24 °C; trễ chống bật tắt liên tục. “Vì sao phòng vắng 35/33?” → tiết kiệm quạt khi không có người nhưng vẫn chặn nhiệt độ quá cao.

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

**Nói** · Nguồn duy nhất là thời khóa biểu trong 24 giờ tới; ước tính hiện diện theo lịch sử 28 ngày đã chuyển vào so sánh mô phỏng từ 24/12. Thứ tự xét ba mức bật trước: 15, 10 rồi 5 phút theo ngưỡng có người. Gộp tối đa 32 khung rồi đồng bộ theo phiên bản.
**Chỉ vào** · [lead_seconds()](Slide_Code.md#s14); trục thời gian 08:45, 08:50, 08:55 cho ca 09:00.
**Nếu bị hỏi** · “Mất Wi-Fi lúc 08:48 thì sao?” → lịch 08:50 đã nằm trong NVS từ trước; nếu đồng hồ hợp lệ và đang tự động, rơ-le vẫn kích. Đó là tình huống minh họa; bằng chứng gửi bù thật ở slide 24.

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

**Nói** · Chu kỳ 2 giây mỗi phòng, ba nhánh: lệnh đang chờ thì không gửi lại; khung giống và phiên bản khớp thì bỏ qua; cần đổi thì tăng phiên bản đơn điệu rồi phát. Thiết bị từ chối phiên bản cũ nên không sợ lệnh lạc thứ tự.
**Chỉ vào** · [saveSchedule()](Slide_Code.md#s15); nhấn vai trò của `schedule_revision` trên telemetry.
**Nếu bị hỏi** · “210 lệnh bị từ chối `Waiting for NTP` nghĩa là gì?” → thiết bị chưa có giờ hợp lệ nên từ chối mọi lệnh có hạn; lỗi thật H.1, nói ở slide 26.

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

**Nói** · QoS 1 là at-least-once nên bắt buộc chống trùng; chỉ mục duy nhất theo nguồn và mã mẫu chặn bản ghi đôi ngay ở câu INSERT. PUBACK chỉ chứng minh broker nhận được, chưa chứng minh CSDL ghi xong.
**Chỉ vào** · [Chỉ mục và INSERT](Slide_Code.md#s16); hai bản tin cùng mã mẫu, một dòng.
**Nếu bị hỏi** · “Mẫu gửi bù đặt thời gian nào?” → thời điểm đo từ `measured_at` và tuổi mẫu, không phải thời điểm nhận; và mẫu bù không làm phòng hiện online (báo cáo 3.5, H.7).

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

**Nói** · Ba tầng xác nhận khác nhau: PUBACK của MQTT, ACK của firmware, và trạng thái trên telemetry. Lệnh sai ID hoặc sai đích bị bỏ qua ngay. Hạn 5 giây do máy chủ cấp; firmware chỉ nhận cửa sổ từ bây giờ đến 15 giây nữa và cần đồng hồ hợp lệ.
**Chỉ vào** · [Tạo lệnh và xử lý ACK](Slide_Code.md#s17); nhánh bỏ qua lệnh không hợp lệ.
**Nếu bị hỏi** · “Chứng minh quạt quay?” → kiểm tra mạch 16/16 đạt, người theo dõi xác nhận quạt quay khi Bật và dừng khi Tắt (báo cáo 5.7); lưu lượng gió chưa đo, nói thẳng.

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

**Nói** · Khi mất mạng thiết bị vẫn đo và đẩy vào bộ đệm 1.024 mẫu, khoảng 85 phút lý thuyết. Khi có mạng lại: ưu tiên mẫu mới trước, rồi bù mẫu cũ nhất trước; mẫu bù mang thời điểm đo và cờ `buffered`; quá 7 ngày tuổi thì bỏ.
**Chỉ vào** · [flushSamples()](Slide_Code.md#s18); chỉ vào chỗ xen mẫu mới vào giữa hàng đợi khi phục hồi.
**Nếu bị hỏi** · “Mất nguồn thì sao?” → RAM mất bộ đệm nhưng NVS giữ ngưỡng và lịch, thiết bị tự điều khiển lại ngay sau khởi động (báo cáo 4.1).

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

Người trình bày: Nguyễn Gia Khánh theo phân công ở báo cáo 8.1. Chi tiết cấu hình ở slide dự phòng D; báo cáo 3.7 có mô hình đe dọa, bảng kiểm soát theo từng lớp và các cặp phòng thủ nhiều lớp.

**Dựng slide** · Chia hai cột. Cột trái giữ sơ đồ cổng và [can_access()](Slide_Code.md#s19) cạnh API. Cột phải đặt bảng sáu dòng "Lớp: kiểm soát chính" để người nghe chụp được toàn cảnh trong 10 giây:

| Lớp      | Kiểm soát chính                                                             |
| -------- | --------------------------------------------------------------------------- |
| Thiết bị | TLS ghim CA; lệnh cần ID 32 hex, đúng đích, hạn 5 giây, đồng hồ hợp lệ      |
| Kết nối  | MQTT trên WSS, TLS 1.2/1.3, một cổng 443 công khai duy nhất                 |
| Cổng vào | Giới hạn đăng nhập 10 lượt/phút; thân bài tối đa 4 KiB                      |
| Ứng dụng | scrypt; phiên SQLite 8 giờ; kiểm tra quyền từng phòng ở từng yêu cầu        |
| Dữ liệu  | Chống trùng theo mã mẫu; giữ 7 ngày; kiểm tra kích thước và phạm vi payload |
| Vận hành | systemd khoá sandbox; bí mật ghi một lần; tệp mật khẩu và ACL chế độ 0400   |

**Nói** (khoảng 25 giây) · Mọi thứ vào qua một cổng 443: Nginx kết thúc TLS cho cả WSS và HTTPS. Broker chỉ nghe loopback, mỗi thiết bị một tài khoản với ACL ba topic. API kiểm tra quyền từng phòng ở từng yêu cầu; mật khẩu scrypt, phiên có hạn 8 giờ. Cập nhật firmware từ xa dùng gói ký ECDSA P-256, đã xác minh trên thiết bị thật từ bản 3 đến bản 4. Mỗi quy tắc an toàn đều có lớp thứ hai: ACL của broker đi cùng receiver kiểm tra lại topic, `device_id` và nguồn; hạn lệnh 5 giây ở máy chủ đi cùng cửa sổ đồng hồ 15 giây và kiểm tra `target` trên firmware. Phần còn thiếu nêu thẳng: diễn tập rollback OTA có kiểm soát, mTLS, nhật ký quản trị và cơ sở pháp lý cho dữ liệu hiện diện.
**Chỉ vào** · Bảng sáu lớp bên phải; kết thúc ở dòng Vận hành rồi đọc câu phần còn thiếu.
**Nếu bị hỏi** · Mở slide dự phòng D (chi tiết dưới bảng dự phòng). Báo cáo 3.7: mô hình đe dọa 3.7.1, kiểm soát theo lớp 3.7.2, phòng thủ nhiều lớp 3.7.3, kiểm tra dữ liệu vào 3.7.4. Câu hỏi cập nhật firmware → báo cáo 4.1, 5.9 và J.8.
**Nếu thiếu giờ** · Đọc đúng cột phải của bảng, bỏ phần hai lớp, giữ câu phần còn thiếu.

<a id="part4"></a>
## 04. Trình diễn sản phẩm

### 20 · Giám sát và điều khiển thiết bị · 60 giây

Trước buổi báo cáo, chạy `python3 run.py`, mở `http://localhost:8080`, đăng nhập quản lý demo và chuẩn bị một ca học sau khoảng 30 phút trong ngày, tránh khung quạt đang chạy. Gắn nhãn **Mô phỏng cục bộ** cho cả hai slide. Giữ sẵn ảnh dự phòng dưới đây.

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–15 s | Mở room01 | [Danh sách phòng](screens/rooms.png) và [số đo hiện tại](screens/live.png) |
| 15–40 s | Chọn Thủ công, bật quạt | [ACK và trạng thái quạt ở mẫu tiếp theo](screens/manual.png) |
| 40–60 s | Trở về Tự động | [Lịch sử gần đây](screens/history.png) |

**Nói** · Trong khi chờ ACK, đọc to trạng thái lệnh chuyển từ Đợi xác nhận sang Đã áp dụng; mẫu kế tiếp phải hiện quạt bật, đó là NFR2a và NFR2b chạy trước mắt người nghe.
**Chỉ vào** · Bảng lệnh gần đây ở cuối trang; biểu đồ cập nhật theo mẫu mới.
**Kịch bản dự phòng** · Demo hỏng thì chuyển ngay sang ảnh chụp trong bảng; nói tiếp phần mô tả mà không dừng buổi báo cáo.
**Chuyển tiếp** · “Chế độ tự động và lịch quạt” sang slide 21.

### 21 · Trình diễn chế độ tự động và lịch quạt · 60 giây

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–25 s | Chọn Tự động → Cài đặt → Kịch bản thử nghiệm → Vượt ngưỡng | Nhiệt độ và CO₂ cùng tăng, quan sát yêu cầu quạt |
| 25–45 s | Khôi phục điều kiện bình thường, mở thời khóa biểu | [Giờ học và khung bật quạt](screens/schedule.png) |
| 45–60 s | Mở cài đặt quản lý | [Ngưỡng](screens/thresholds.png) và [phân phòng giảng viên](screens/accounts.png) |

Nếu nhiệt độ hay lịch vẫn yêu cầu chạy quạt, quạt có thể tiếp tục bật khi CO₂ giảm. Giao diện hỗ trợ khôi phục ngoại lệ lịch. Tùy chỉnh và hủy ngoại lệ qua API quản lý. Nếu demo gián đoạn, chuyển sang ảnh chụp. Chuẩn bị thêm video trước buổi bảo vệ nếu có thời gian.

[Kịch bản Vượt ngưỡng](../simulator/device.py#L120) thay đổi cả hai số đo nên không tách riêng được tác động của CO₂. Xóa ca học thử sau khi trình diễn.

**Nói** · Nói rõ giới hạn demo: kịch bản Vượt ngưỡng tăng cả nhiệt độ và CO₂ nên không tách riêng tác động của CO₂. Chỉ hai view còn lại: Lịch với khung bật quạt và Cài đặt với ngưỡng, phân phòng.
**Chỉ vào** · Khung bật quạt trên thời khóa biểu; số 5, 10, 15 phút ở slide 14 áp đúng vào giờ học vừa tạo.
**Nếu bị hỏi** · “Khôi phục ngoại lệ lịch ở đâu?” → trong view Lịch; tùy chỉnh và hủy qua API quản lý (báo cáo 4.3). “Xóa dữ liệu demo?” → xóa ca học thử sau khi trình diễn.

<a id="part5"></a>
## 05. Kiểm thử và đánh giá

### 22 · Phương pháp và kịch bản kiểm thử · 20 giây

- Kiểm thử đơn vị với ngưỡng trễ, số đo bị thiếu và quy tắc lập lịch.
- Kiểm thử tích hợp qua trình duyệt, API, MQTT, ESP32 và cơ sở dữ liệu.
- Kiểm thử khi mất kết nối, nhận dữ liệu sai định dạng và tải cao.

Gắn nhãn nguồn cho từng kết quả. Đo trên ESP32 và trình duyệt để kiểm tra độ trễ. Dùng dữ liệu tổng hợp để thử tải và so sánh chính sách thông gió trong cùng điều kiện.

**Nói** · Ba mức kiểm thử. Bộ kiểm thử hiện tại đạt 25 test trong 82,282 giây (chạy ngày 25/12), gồm cả kiểm thử host cho việc chọn profile C++, chuyển đổi cài đặt trên bo, mạng Wi-Fi dự phòng và gói OTA ký cùng điểm cuối tải firmware. Sau khi nâng cấp, bản ghi trực tiếp từ room01 cho thấy profile có người và rơ-le nghỉ trong giai đoạn làm nóng CO₂ (báo cáo 5.1).
**Chỉ vào** · Nhãn nguồn ở góc từng bảng kết quả: Đo thực tế, Theo mô hình, Dữ liệu tổng hợp.
**Nếu bị hỏi** · “Chạy lại được không?” → `python3 -m unittest discover -s tests -v`; các script đo trong `evaluation/`. “OTA được kiểm thử thế nào?” → `tests/test_ota.py` phủ đóng gói và điểm cuối tải; cài đặt thật trên bo ở báo cáo 5.9.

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

**Nói** · Đọc từng dòng kèm bối cảnh: NFR1 tách hai chặng, đo đến VPS tối đa 1,903 giây và VPS đến màn hình tối đa 1,009 giây. NFR2a trung vị 1,448 giây. NFR2b khớp 10/10 trong cửa sổ 12 giây; cộng thêm thời gian đến ACK thì 8/10 dưới 5 giây, hai lượt còn lại 5,522 và 5,526 giây. NFR3 chỉ một lần chuyển trạng thái, cách ngưỡng 27 ms.
**Chỉ vào** · [CSV đo thật](../evaluation/results/benchmark-cuoi-ky.csv); mỗi dòng NFR trong CSV ứng một lượt thử có thời gian.
**Nếu bị hỏi** · “Vì sao bản mô phỏng vượt 15 giây?” → dashboard hỏi mỗi giây nên hiển thị có thể trễ thêm một chu kỳ hỏi (H.6); bản đo trên thiết bị thật đạt.

### 24 · Dữ liệu thực nghiệm và khả năng phục hồi · 30 giây

[Hồ sơ 60,35 giờ](../evaluation/results/do-that-vps.json) có 7 lần khởi động và nhiều khoảng trống. Nhận được 33.476/35.189 số thứ tự trong các dải quan sát, tương đương 95,13%. Đoạn liên tục bên dưới thuộc lần kiểm tra khác.

| Bằng chứng | Kết quả |
|---|---|
| [Nhận dữ liệu trực tiếp](../evaluation/results/live-receipt-run-20261221.json) | 45 giờ 12 phút 55 giây, một lần khởi động, 32.556 mẫu |
| Ngắt kết nối broker trên thiết bị thật, theo nhật ký nhóm | Mất kết nối 27 giây, gửi bù 4 mẫu |
| [Mất kết nối theo mô hình](../evaluation/results/kich-ban-offline-10-phut.csv) | Kịch bản 10 phút |

Phóng lớn thời lượng nhận liên tục. Khoảng cách lớn nhất giữa hai lần nhận trong đoạn này là 7,25 giây. Thử mất broker chứng minh gửi bù. Tình huống mất Wi-Fi trước giờ học ở slide 01 vẫn là ví dụ minh họa. Xem báo cáo H và I.2.

Chưa có đợt chạy thực tế đủ 7 ngày và nhật ký can thiệp. Không dùng kết quả tải SQLite để suy ra độ tin cậy phần cứng.

**Nói** · Hai khoảng đo khác nhau, không cộng dồn: hồ sơ 60,35 giờ với 7 lần khởi động, và lần kiểm tra 45 giờ 12 phút 55 giây từ một lần khởi động với 32.556 mẫu trực tiếp. Ngắt broker 27 giây trên thiết bị thật chứng minh đường gửi bù; kịch bản 10 phút là mô hình.
**Nếu bị hỏi** · “95,13% có nghĩa là mất 4,87% dữ liệu?” → chưa hẳn: mẫu số là tổng độ dài dải số thứ tự quan sát được của từng lần khởi động, phần trước mẫu đầu và sau mẫu cuối của mỗi lần khởi động nằm ngoài ước lượng (I.2).
**Nêu thẳng** · Chưa đủ 7 ngày chạy liên tục và chưa có nhật ký can thiệp; đó là việc còn lại, không giấu.

### 25 · Hiệu quả thông gió trong mô phỏng · 35 giây

**Mô phỏng bằng dữ liệu tổng hợp** · So sánh bật quạt trước giờ học với chỉ điều khiển theo ngưỡng. Ghép từng cặp cùng điều kiện, sĩ số và hạt giống ngẫu nhiên.

| Trao đổi khí | Số cặp giảm CO₂ lúc vào lớp | Chênh lệch CO₂ | Thời gian quạt tăng |
|---|---:|---:|---:|
| Chỉ tuần hoàn | 0/15 | 0 ppm | 0 phút |
| Thấp | 9/15 | −53,6 ppm | 6,8 phút |
| Trung bình | 12/15 | −133,4 ppm | 8,4 phút |
| Cao | 12/15 | −200,6 ppm | 9,8 phút |

Hai cột cuối là trung vị chênh lệch theo cặp. Trong mô hình, bật sớm giúp giảm CO₂ khi có trao đổi khí với bên ngoài nhưng kéo dài thời gian chạy quạt. [Thí nghiệm](../evaluation/results/ket-qua-thong-gio.csv) có trước hai bộ ngưỡng theo hiện diện. Cần đo thực địa trước khi kết luận về CO₂ hoặc điện năng.

**Nói** · Cách ghép cặp: cùng kịch bản, sĩ số và hạt giống ngẫu nhiên thì so trực tiếp. Chỉ tuần hoàn thì 0/15 vì phòng kín, đúng vật lý. Thí nghiệm được hiệu chỉnh theo số đo thật (CO₂ trung vị 656, P95 1566 ppm) và có trước hai bộ ngưỡng theo hiện diện.
**Chỉ vào** · Cột thời gian quạt tăng: 6,8 đến 9,8 phút mỗi ca, trong đó 7 đến 15 phút chạy khi phòng trống; đó là cái giá phải nhận.
**Nếu bị hỏi** · “Tin được đến đâu?” → là mô hình tổng hợp, không phải đo thực địa; nhạy với tốc độ trao đổi khí; kết luận cứng cần đo thực địa (báo cáo 5.5).

### 26 · Lỗi thực tế và bài học kinh nghiệm · 30 giây

Kể lỗi thật theo báo cáo H.4. Trong lần thử Phòng 101, quạt chạy ngược trạng thái dự kiến. Nhóm đối chiếu jumper H với cấu hình kích mức thấp mặc định và chuyển sang kích mức cao trên bo đã lắp. Bài học bàn giao là ghi cả chân GPIO lẫn mức kích hoạt.

Một lỗi khác liên quan đến đồng hồ. [Hồ sơ thực địa](../evaluation/results/do-that-vps.json) ghi 210 lệnh lịch bị từ chối với lý do `Waiting for NTP`. Trước khi thử gửi lại, cần kiểm tra giờ thiết bị. Đây là bài học vận hành, chưa có bằng chứng rằng máy chủ đã tự chờ đồng hồ sẵn sàng.

Thêm một lỗi đang mở: người vận hành báo radar phát hiện không đều khi có người ngồi, chưa có bản ghi có nhãn độc lập để phân biệt lỗi cảm biến với vị trí ngồi (H.11). Bài học: đo hành vi cảm biến trước khi nối tín hiệu đó vào quyết định điều khiển.

**Nói** · Ba lỗi, ba bài học: rơ-le lệch cấu hình mặc định dạy ghi nhận as-built; đồng hồ chưa sẵn sàng dạy rằng thời gian là vấn đề hệ phân tán; radar chưa kiểm chứng dạy phải đo cảm biến trước khi ghép vào điều khiển.
**Chỉ vào** · Báo cáo H nếu cần mở nguyên văn; mỗi lỗi có Symptom, Diagnosis, Fix, Lesson.
**Nếu bị hỏi** · “Lỗi radar xử lý ra sao?” → LED GPIO23 tách ba trạng thái giúp quan sát; bài thử chi tiết nằm trong tài liệu bộ điều khiển (báo cáo H.11).

<a id="part6"></a>
## 06. Kết luận và hướng phát triển

### 27 · Chi phí, hạn chế và hướng phát triển · 35 giây

| Chi phí ước tính | Đồng |
|---|---:|
| Phần cứng mỗi thiết bị, chưa tính LED hiện diện | 845.000 |
| 5 năm cho một phòng | 32.995.000 |
| 5 năm cho 10 phòng và một thiết bị dự phòng | 65.945.000 |

Gắn nhãn “Ước tính” theo báo cáo §6.4. Chi phí VPS và bảo trì ảnh hưởng lớn tới tổng chi phí. Ưu tiên thử nghiệm đủ 7 ngày, hiệu chỉnh radar, đo lưu lượng và điện năng trước khi kết luận về hiệu quả. Lộ trình bảo mật gồm diễn tập rollback OTA có kiểm soát, mTLS, nhật ký quản trị và cơ sở pháp lý cho dữ liệu hiện diện.

**Nói** · Đọc ba dòng chi phí kèm nhãn Ước tính. OpEx chiếm 97,4% tổng chi phí 5 năm; bảo trì là khoản lớn nhất, đúng cảnh báo chương 1 của môn học. Lộ trình theo mức ưu tiên: chạy đủ 7 ngày, đo độ phủ radar, diễn tập rollback OTA có kiểm soát, mTLS, nhật ký quản trị, và cơ sở pháp lý cho dữ liệu hiện diện theo luật bảo vệ dữ liệu cá nhân 2025. Nêu thêm: cập nhật OTA có chữ ký đã chạy được trên thiết bị thật từ bản 3 đến bản 4 (báo cáo 5.9), nên lộ trình chỉ còn phần diễn tập rollback.
**Chỉ vào** · Bảng chi phí; ba dòng là ba kịch bản trong bảng độ nhạy của báo cáo 6.4.
**Nếu bị hỏi** · “10 phòng tính thế nào?” → 11 thiết bị gồm một dự phòng, cùng một VPS, bảo trì 4 giờ mỗi tháng: 65.945.000 đồng. “Vì sao không dùng đám mây?” → kịch bản đám mây có dịch vụ quản lý nâng TCO 5 năm lên khoảng 191.995.000 đồng; đổi chi phí bảo trì lấy chi phí thuê bao.

### 28 · Đóng góp thành viên và kết luận · 25 giây

> Khi mất mạng, ESP32 vẫn có thể kích rơ-le theo lịch đã lưu nếu đồng hồ hợp lệ và thiết bị ở chế độ tự động.

Trở lại trục thời gian slide 01. Thay đổi lịch trong lúc mất mạng phải chờ đồng bộ. Phân công theo báo cáo 8.1 và phụ lục L: Bùi Tiến Dũng phụ trách thiết bị và firmware, Nguyễn Thị Hải Linh phụ trách backend cùng dashboard, Nguyễn Gia Khánh phụ trách VPS, triển khai và bảo mật. Kết thúc bằng hỏi đáp.

**Nói** · Một câu chốt: hệ thống đo đủ bốn đại lượng, tự quyết định khi mất mạng, và chủ động thông gió theo thời khóa biểu; những phần chưa xong được nêu rõ ở lộ trình thay vì giấu.
**Chỉ vào** · Bảng phân công; mỗi người nêu một câu về phần mình nếu được yêu cầu.
**Nếu bị hỏi** · Slide dự phòng E; bảng phân công đã điền tên và MSSV, còn thiếu work log 8.2 và đánh giá đồng cấp L.2 nếu hỏi chi tiết.

## Slide dự phòng

| Slide | Câu hỏi | Tài liệu mở sẵn |
|---|---|---|
| A | Vì sao rơ-le hoặc radar hoạt động khác cấu hình mặc định? | [Sơ đồ đấu nối](ESP32_Wiring.drawio.xml), báo cáo D, H.4–H.5 |
| B | Vì sao tự viết backend? | [So sánh với ThingsBoard và 9 bài lab](Assignments_and_IoT_Backend.md) |
| C | Mẫu phát lại được lưu và truy vấn thế nào? | [ERD tám bảng](Database_Schema.mmd), phụ lục E, [kiểm thử gửi bù](../tests/test_receiver.py#L80) |
| D | Khi bàn giao, cần kiểm tra quyền truy cập và TLS thế nào? | [Cấu hình triển khai](Slide_Code.md#s19), [thiết kế bảo mật](../README.md#37-security-design) ở báo cáo 3.7, hồ sơ J và K |
| E | Mỗi thành viên phụ trách gì? | [Bảng phân công đã điền tên và MSSV](../README.md#81-role-allocation-by-architecture-layer) ở báo cáo 8.1; còn thiếu work log 8.2 và đánh giá đồng cấp L.2 |
| F | API nào cho phép thay đổi lịch? | Báo cáo F và [máy chủ HTTP](../backend/server.py) |
| G | Chi phí, tiêu chí bảo mật và phép đo lấy từ đâu? | Báo cáo B, I, J, chương 9 và [dữ liệu gốc](../evaluation/results/) |

### D · Bảo mật và bàn giao (chi tiết dự phòng)

Chỉ mở khi hội đồng hỏi sâu về bảo mật; không trình bày nếu không được hỏi. Slide dựng sẵn gồm ba khối, tương ứng ba phần của báo cáo 3.7 và phụ lục J.

**Hình chủ đạo của slide dự phòng** · Ba đường vào, mỗi đường tối thiểu hai điểm kiểm tra; nhãn theo báo cáo 3.7.3:

```mermaid
flowchart LR
    subgraph P1["Telemetry up: untrusted device frame"]
        direction LR
        T1["Mosquitto ACL<br/>device writes own 3 topics"] --> T2["Receiver<br/>topic + device + source<br/>ranges, co2_status, profile"] --> T3[("SQLite<br/>unique source + sample_id<br/>replay at capture time")]
    end
    subgraph P2["Command down: expiry and target"]
        direction LR
        C1["Backend<br/>authz per room<br/>expires_at = now + 5 s"] --> C2["ESP32<br/>valid clock, window now to now + 15 s<br/>target and value checks"] --> C3["ACK applied or rejected<br/>one update per command"]
    end
    subgraph P3["Browser request: session and scope"]
        direction LR
        U1["Nginx<br/>TLS 1.2/1.3, login 10 per min<br/>body max 4k"] --> U2["Backend<br/>session + origin check<br/>room authorization"]
    end
```

Cách chỉ vào hình: đi từng đường từ trái sang phải, dừng ở mỗi hộp và đọc một cụm từ; hình trả lời câu "nếu vượt qua một lớp thì còn lớp nào". Ba khối bảng dưới dùng để trả lời chi tiết khi hội đồng chỉ vào một hộp.

**Khối 1: mô hình đe dọa rút gọn** (theo 3.7.1):

| Ranh giới | Kẻ xấu và hành vi | Đáp ứng thiết kế |
|---|---|---|
| Internet → Nginx | Dò API, dò mật khẩu, thân bài quá lớn | Chỉ 80/443 công khai; TLS 1.2/1.3; giới hạn đăng nhập hai lớp; thân bài 4 KiB |
| Wi-Fi → thiết bị | Nghe lén hoặc chèn khung broker | WSS xác minh chứng chỉ máy chủ ghim CA; tài khoản riêng từng thiết bị |
| Thiết bị → backend | Thiết bị giả phát dữ liệu sai, ghi phòng khác, gửi lặp | ACL ba topic; receiver kiểm tra lại topic, `device_id`, nguồn; chống trùng theo mã mẫu |
| Người dùng → API | Giảng viên vượt phạm vi; lệnh cũ nổ muộn | Kiểm tra quyền từng yêu cầu; lệnh có ID, đích, hạn 5 giây; ACK một lần |
| Vận hành | Lộ bí mật, cấu hình sai | Bí mật ghi một lần, chế độ 0400/0640; systemd sandbox; rollback listener WSS |

**Khối 2: phòng thủ nhiều lớp** (theo 3.7.3), mỗi quy tắc hai điểm kiểm tra độc lập:

| Quy tắc | Lớp một | Lớp hai |
|---|---|---|
| Tách topic | ACL broker: một thiết bị, ba topic của đúng phòng | Receiver kiểm tra lại topic với `device_id` và nguồn từ `site.json` |
| Kích thước dữ liệu | Nginx `client_max_body_size 4k` | Backend 4.096 byte; receiver bỏ phong bì quá 32 KiB |
| Lạm dụng đăng nhập | Nginx 10 lượt/phút mỗi IP, trả 429 | Backend 15 lỗi trong 60 giây mỗi IP và tài khoản |
| Lệnh còn hiệu lực | Máy chủ ghi hạn `expires_at = now + 5` s | Firmware cần đồng hồ hợp lệ, nhận cửa sổ `now` đến `now + 15` s, sai đích thì bỏ qua |
| Yêu cầu chéo trang | Cookie `SameSite=Strict` | So `Origin` với nguồn công khai ở mọi thao tác ghi |
| Dữ liệu cũ và lặp | Broker cấm retain | Receiver bỏ retain và mẫu cũ; mẫu bù đặt tại thời điểm đo, không thành trạng thái trực tiếp |

**Khối 3: trạng thái 12 mục checklist** (theo phụ lục J):

| Trạng thái | Mục |
|---|---|
| Đã làm (7) | Đổi mật khẩu mặc định; định danh riêng từng thiết bị; mã hóa kênh (chấp nhận TCP loopback nội bộ); thiết bị xác minh chứng chỉ máy chủ; không còn bí mật trong mã nguồn; API xác thực và phân quyền, chặn chéo phòng; đóng cổng và dịch vụ thừa; giữ và xóa dữ liệu đúng hạn |
| Một phần (2) | Danh mục tài sản: có ID và vị trí, thiếu phiên bản firmware và ngày cấp, ngày hết hạn chứng chỉ. Cập nhật OTA: ký ECDSA P-256, đã xác minh trên thiết bị thật từ bản 3 đến bản 4 (báo cáo 5.9); còn thiếu diễn tập rollback có kiểm soát |
| Chưa làm (2) | Nhật ký thao tác quản trị; cơ sở pháp lý và cơ chế đồng thuận cho dữ liệu hiện diện |

**Lời khi mở slide** (khoảng 45 giây) · Hệ thống áp dụng phòng thủ nhiều lớp: mỗi quy tắc được kiểm tra ở hai điểm độc lập, nên cấu hình sai một điểm không mở được hệ thống; bốn ví dụ cụ thể là tách topic, kích thước dữ liệu, lạm dụng đăng nhập và hạn lệnh. Theo checklist mười hai mục của môn học: bảy mục đạt, hai mục một phần là danh mục tài sản và cập nhật OTA (ký ECDSA, đã cài được bản 3 và 4 qua mạng trên thiết bị thật, chỉ còn diễn tập rollback), hai mục chưa làm là nhật ký quản trị và cơ sở pháp lý cho dữ liệu hiện diện. Những mục đó nằm trong lộ trình ưu tiên của nhóm.

**Nếu bị hỏi tiếp**:
- “TLS giữa thiết bị và VPS thế nào?” → J.3 và J.4: thiết bị đi qua `/mqtt` trên WSS do Nginx kết thúc TLS; firmware ghim CA ISRG Root X1; không có lệnh tắt xác minh trong mã nguồn.
- “Mật khẩu và phiên lưu thế nào?” → scrypt n=2^14; token phiên 32 byte ngẫu nhiên chỉ lưu dưới dạng SHA-256; dấu vân phiên gắn vai trò, phòng và mã băm, nên đổi quyền là thu hồi ngay.
- “OTA xác nhận cài đặt thành công thế nào?” → một HTTP 200 chưa đủ; phải thấy `firmware_version` tăng và `ota_trial` về `false` trên bản tin trực tiếp sau khi thiết bị có MQTT và PUBACK; nếu 180 giây không xác nhận, firmware tự yêu cầu rollback. Bản ghi `ota-20261225.json` ghi đủ 5 mốc quan sát của bản 1, 3, 4.
- “Vì sao chưa có mTLS?” → hiện danh tính thiết bị dựa trên tài khoản riêng và ACL; chứng chỉ khách là việc tiếp theo, báo cáo 3.7.6 và 7.3 ghi rõ.
- “Dữ liệu hiện diện có phải dữ liệu cá nhân?” → có theo luật 2025; hệ thống chưa có thông báo đồng thuận và đường xóa dữ liệu, đây là khoảng hở được ghi nhận chứ không phủ nhận.

Trước khi chiếu, rà lại các nhãn “Tình huống minh họa”, “Mô phỏng cục bộ”, “Đo thực tế”, “Theo mô hình”, “Dữ liệu tổng hợp” và “Ước tính”. Không đưa thông tin đăng nhập, cấu hình Wi-Fi riêng hoặc dữ liệu tài khoản thật vào ảnh chụp.

**Ba câu hỏi dễ gặp nhất và chỗ tra** · Một, “vì sao tự viết backend”: slide dự phòng B. Hai, “thiết bị thật chạy liên tục bao lâu”: slide 24 với hai khoảng đo riêng. Ba, “phần bảo mật còn thiếu gì”: slide 19, rồi slide dự phòng D nếu bị hỏi sâu; trả lời thẳng diễn tập rollback OTA có kiểm soát, mTLS, nhật ký quản trị và cơ sở pháp lý dữ liệu hiện diện.
