# Giám sát môi trường và thông gió chủ động cho phòng học

**IT4735E · Nhóm 11 · 15 slide · 12 phút gồm cả trình diễn**

Dùng một phòng và một ca học xuyên suốt. Các mốc 08:48, 08:50 và 09:00 là tình huống minh họa.

## 01 · Giám sát môi trường và thông gió chủ động cho phòng học · 20 giây

> Tiết học bắt đầu lúc 09:00. Wi-Fi mất lúc 08:48. Quạt có bật lúc 08:50 không?

Đặt câu hỏi cạnh ảnh thiết bị của nhóm hoặc [màn hình phòng mô phỏng](screens/live.png) có nhãn “Mô phỏng cục bộ”. Thêm tên và MSSV đã xác nhận. Để ngỏ câu trả lời đến slide 7.

## 02 · Một phòng học, hai nhóm người dùng · 35 giây

- Quản lý tòa nhà chuẩn bị phòng trước giờ học và theo dõi nhiều phòng.
- Giảng viên kiểm tra môi trường và điều khiển phòng được giao.

Chia đôi màn hình bằng [danh sách phòng](screens/rooms.png) và [điều khiển thủ công](screens/manual.png). Nêu vấn đề cụ thể. Nếu đợi đến khi giảng viên vào phòng mới bật quạt, hệ thống bỏ lỡ khoảng thời gian chuẩn bị trước tiết học.

## 03 · Tiêu chí nghiệm thu · 35 giây

| Sự kiện | Tiêu chí nghiệm thu |
|---|---|
| Cảm biến lấy mẫu | Hiển thị trong 10 giây |
| Giảng viên nhấn nút điều khiển quạt | Hiển thị ACK ứng dụng trong 5 giây |
| Phòng ngừng gửi mẫu | Báo mất kết nối trong 15 giây từ lần nhận cuối |
| Giảng viên truy cập phòng chưa được giao | Từ chối truy cập |

Giữ lại ba dòng thời gian để đối chiếu ở slide 12. Phân biệt chu kỳ lấy mẫu 5 giây với độ trễ từ lúc đo đến lúc hiển thị.

## 04 · Máy chủ lập lịch, ESP32 điều khiển rơ-le · 55 giây

Vẽ bốn lớp theo [sơ đồ kiến trúc](Group11_Defense.md#2-four-layers-and-two-paths-to-the-vps).

1. **Thiết bị** · Cảm biến → ESP32 → rơ-le và LED.
2. **Kết nối** · Wi-Fi, MQTT qua WSS tới Nginx → Mosquitto.
3. **Xử lý** · MQTT qua TCP nội bộ ↔ bộ nhận và bộ lập lịch Python, SQLite theo phòng.
4. **Ứng dụng** · Trình duyệt ↔ HTTPS REST/JSON ↔ Nginx ↔ API HTTP nội bộ.

Dùng hai màu cho đường số đo đi lên và lịch đi xuống. MQTT cho phép thiết bị nhận lệnh bất đồng bộ. REST phục vụ truy vấn lịch sử theo phiên đăng nhập. Đặt quyết định cuối ở ESP32 để quạt vẫn hoạt động khi mất kết nối.

## 05 · Thiết bị trong phòng đo những gì? · 45 giây

- DHT22 đo nhiệt độ và độ ẩm. MH-Z19/C8 gửi số đo CO₂ qua UART.
- LD2420 báo hiện diện qua GPIO32. LED xanh nối GPIO23.
- Rơ-le quạt nối GPIO26, kích mức cao trên mạch thực tế. LED cảnh báo nối GPIO25.

Dùng ảnh mạch đã chú thích nếu có, hoặc vẽ lại theo [tài liệu hiện diện](Occupancy_and_Ventilation.md). Kể lỗi thật ở phụ lục H.4. Quạt chạy ngược trạng thái mong đợi vì rơ-le lắp thực tế kích mức cao trong khi cấu hình mặc định kích mức thấp. Nhóm đã đổi cấu hình cho bo này.

## 06 · Sự hiện diện ảnh hưởng đến điều khiển quạt ra sao? · 60 giây

| Trạng thái phòng | Bật khi trên | Tắt khi dưới |
|---|---:|---:|
| Có người | 26 °C | 24 °C |
| Vắng người | 35 °C | 33 °C |

**Ở chế độ tự động, quạt bật khi nhiệt độ, CO₂ hoặc lịch yêu cầu.**

Vẽ hai đường thời gian cùng bắt đầu từ lần cuối radar phát hiện người. Chỉ báo hiện diện giữ 3 giây. Bộ điều khiển mặc định chờ 120 giây mới chuyển sang ngưỡng phòng trống. Hai bộ đếm chạy độc lập. Với phòng có người, nhiệt độ từ 27 xuống 25 °C vẫn giữ yêu cầu bật quạt. CO₂ có cặp ngưỡng riêng. Chế độ thủ công ưu tiên lệnh người dùng. Các ngưỡng trên là cấu hình thiết bị, chưa được tối ưu qua thử nghiệm tại lớp.

## 07 · Vì sao quạt bật lúc 08:50? · 65 giây

> Thời khóa biểu → Chọn bật trước 5, 10 hoặc 15 phút → Gộp khung giờ → Đánh phiên bản → Lưu trên ESP32

Vẽ trục thời gian. Chỉ dùng thời khóa biểu trong 24 giờ tới. Với ngưỡng có người ở slide 6, giả sử lúc lập lịch nhiệt độ là 25 °C và CO₂ dưới ngưỡng tắt. Nhiệt độ vượt 24 °C nhưng chưa vượt 26 °C nên [backend](../backend/planning.py) chọn 10 phút.

- **Trước 08:48** · ESP32 lưu khung 08:50–09:00 vào NVS.
- **08:48** · Mất Wi-Fi. Thiết bị chưa nhận được thay đổi lịch tiếp theo.
- **08:50** · ESP32 kích rơ-le nếu đồng hồ hợp lệ và đang ở chế độ tự động.
- **09:00** · Hết khung giờ. CO₂ cao vẫn có thể giữ quạt chạy.

Chốt câu hỏi mở đầu. Máy chủ đồng bộ tối đa 32 khung. Thiết bị dùng phiên bản đã nhận gần nhất.

## 08 · Dữ liệu đi đâu khi mất mạng? · 50 giây

> Mất mạng → Lưu đệm RAM → Ưu tiên mẫu mới → Gửi bù vào lịch sử

Vẽ một mẫu đo lúc 08:49, gửi bù lúc 08:53. Đặt điểm lên biểu đồ tại 08:49. Bộ đệm RAM chứa 1.024 mẫu, khoảng 85 phút ở chu kỳ 5 giây và mất khi mất nguồn. MQTT QoS 1 có thể giao lặp, nên backend dùng `sample_id` để loại trùng. Mẫu gửi bù không cập nhật trạng thái online. SQLite giữ 7 ngày, mỗi truy vấn lịch sử trả tối đa 600 điểm.

## 09 · Ai được phép gửi lệnh? · 40 giây

- Quản lý theo tòa nhà, giảng viên theo phòng được giao.
- Phiên đăng nhập → API kiểm tra quyền → Chủ đề lệnh của phòng.
- Máy chủ MQTT kiểm tra quyền thiết bị. ESP32 kiểm tra đích và thời hạn lệnh.

Vẽ một lệnh hợp lệ tới phòng được giao và một lệnh bị chặn tại API. Nêu vai trò của TLS trên VPS và hạn lệnh 5 giây để tránh thực thi lệnh cũ. Dẫn [kiểm thử phân quyền](../tests/test_project.py) khi được hỏi.

## 10 · Trạng thái “Đã áp dụng” xác nhận điều gì? · 45 giây

> Nhấn nút → API → Lệnh MQTT → ESP32 → ACK ứng dụng → Mẫu mới

Đánh dấu ba mốc. PUBACK xác nhận giao nhận MQTT ở một chặng. ACK “applied” cho biết firmware đã áp dụng lệnh. Mẫu mới cho biết trạng thái quạt thiết bị báo lại. Muốn xác nhận quạt quay hoặc lưu lượng gió cần phép đo độc lập.

## 11 · Trình diễn với hai phòng mô phỏng · 90 giây

Chuẩn bị trước bằng `python3 run.py`, mở `http://localhost:8080` và đăng nhập tài khoản quản lý demo. Giữ nhãn **Mô phỏng cục bộ** trong suốt phần này.

| Thời gian | Thao tác | Nội dung trình bày |
|---|---|---|
| 0–20 s | Mở room01 | [Số đo và chế độ hiện tại](screens/live.png) |
| 20–45 s | Chuyển sang Thủ công, bật quạt | [ACK và trạng thái quạt báo về](screens/manual.png) |
| 45–70 s | Về Tự động và chọn CO₂ cao | Yêu cầu bật quạt và số đo mới |
| 70–90 s | Khôi phục trạng thái bình thường và mở lịch | [Thời khóa biểu và khung bật quạt](screens/schedule.png) |

Chuẩn bị sẵn một ca học trong 24 giờ tới. Nếu demo gián đoạn, chuyển sang ảnh đã liên kết và giải thích các bước. Phần này minh họa thao tác. Số liệu tiếp theo lấy từ phép đo riêng trên phần cứng.

## 12 · Đối chiếu kết quả phần cứng với mục tiêu · 60 giây

**ESP32 → VPS → Firefox**

| Phép đo | Mục tiêu | Kết quả |
|---|---:|---:|
| Từ lúc đo đến hiển thị | ≤ 10 s | 20/20, tối đa 2,262 giây |
| Từ lúc nhấn đến khi thấy ACK | ≤ 5 s | 10/10, tối đa 2,396 giây |
| Từ mẫu cuối đến khi báo mất kết nối | ≤ 15 s | 14,973 giây, một lần đo |

Dùng [CSV đo thật](../evaluation/results/benchmark-cuoi-ky.csv). Cả 10 lệnh đều có [mẫu mới khớp trạng thái](../evaluation/results/do-tre-quat-muc-h.json), trong đó 8/10 hiển thị xác nhận này trong 5 giây tính từ lúc nhấn. Phép đo offline sát giới hạn và chỉ có một lần. [Bản mô phỏng](../evaluation/results/do-tre-demo-local.json) mất 15.5294 giây, vượt mục tiêu.

## 13 · Hệ thống đã chạy liên tục bao lâu? · 50 giây

| Bằng chứng | Kết quả |
|---|---|
| [Nhận trực tiếp từ ESP32](../evaluation/results/live-receipt-run-20261221.json) | 45 giờ 12 phút 55 giây, một lần khởi động, 32.556 mẫu |
| Ngắt kết nối broker trên thiết bị thật, theo nhật ký nhóm | Mất kết nối 27 giây, gửi bù 4 mẫu |
| [Mất kết nối theo mô hình](../evaluation/results/kich-ban-offline-10-phut.csv) | Kịch bản 10 phút |
| [Tải SQLite bằng dữ liệu tổng hợp](../evaluation/results/ket-qua-chay.json) | 120.960 bản ghi, tương đương 7 ngày |

Phóng lớn thời lượng đo thật. Khoảng cách lớn nhất giữa hai lần nhận trong đoạn này là 7,25 giây. Nhóm còn thiếu đợt vận hành liên tục 7 ngày và nhật ký can thiệp.

## 14 · Chi phí và điều kiện mở rộng · 40 giây

- Ước tính phần cứng mỗi thiết bị 845.000 đồng, chưa tính LED hiện diện.
- Tổng chi phí 5 năm ước tính 33 triệu đồng cho một phòng, 65,9 triệu đồng cho 10 phòng kèm một thiết bị dự phòng.
- Cần đo vùng phủ radar, lưu lượng gió, điện năng và độ tin cậy trong 7 ngày.

Ghi “Ước tính” theo [báo cáo §6.4](IoT_Group11_Report.md). Chi phí VPS và công bảo trì ảnh hưởng lớn đến tổng chi phí. Chưa có phép đo để kết luận tiết kiệm điện hoặc cải thiện trao đổi khí.

## 15 · ESP32 thực thi lịch đã lưu khi mất mạng · 30 giây

> Lúc 08:50, ESP32 có thể bật quạt khi mất mạng. Thiết bị cần kết nối lại để nhận lịch mới.

Quay lại trục thời gian slide 7. Nhắc lại hai điều kiện là đồng hồ hợp lệ và chế độ tự động. Kết bằng một dòng phân công theo tên thật, hạng mục phụ trách và minh chứng đã xác nhận. Mời đặt câu hỏi.

## Trang dự phòng khi hỏi đáp

| Slide | Nội dung chuẩn bị | Nguồn |
|---|---|---|
| A · Đấu nối và chẩn đoán lỗi | Chân nối thực tế, cực rơ-le, GPIO32 so với mặc định GPIO33 | Báo cáo D, H.4–H.5 |
| B · Vì sao chọn Python và SQLite? | So sánh ThingsBoard, chi phí tự vận hành, giới hạn một backend | [Lab 9 và backend](Assignments_and_IoT_Backend.md) |
| C · Gửi bù và lưu trữ | Truy vấn theo thời gian, chống trùng, kiểm thử gửi bù | [Kiểm thử bộ nhận](../tests/test_receiver.py), báo cáo E |
| D · Bảo mật và bàn giao | ACL, phiên, triển khai systemd, phần còn thiếu gồm cập nhật OTA có chữ ký, khôi phục phiên bản cũ, mTLS và nhật ký quản trị | Báo cáo J–K |
| E · Đóng góp thành viên | Thành viên, đầu việc, commit hoặc test, bài học cụ thể | Báo cáo 8 và L, nhóm xác nhận trước khi chiếu |

**Lưu ý khi lấy hình và mã**. Dùng [firmware hiện tại](../firmware/sensor_console/control.h) cho slide 6 và [scheduler](../backend/scheduler.py) cùng [planning.py](../backend/planning.py) cho slide 7. Sơ đồ lịch sử hiện diện và đoạn mã dùng chung một trạng thái trễ trong tài liệu cũ đã lỗi thời. Nếu chỉ có 10 phút, chuyển slide 5 và 14 sang dự phòng, rút demo còn 55 giây.
