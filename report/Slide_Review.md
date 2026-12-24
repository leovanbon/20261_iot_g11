# Đối chiếu 28 slide với báo cáo nhóm 11

[Dàn ý 15 phút](Slide_Outline.md) · [Mã nguồn theo slide](Slide_Code.md) · [Báo cáo chính](IoT_Group11_Report.md)

## Bảng tra cứu khi bảo vệ

| Slide | Báo cáo | Điểm cần giải thích |
|---|---|---|
| 01–04 | §1–2, A | Một phòng phần cứng, các phòng mô phỏng và mục tiêu nghiệm thu. Ca học 09:00 là ví dụ minh họa. |
| 05–07 | §3.1–3.2, B–D, H.4–H.5 | Thiết bị thực tế dùng GPIO32 và rơ-le kích mức cao. Cấu hình mặc định là GPIO33 và kích mức thấp. |
| 08–09 | §3.3–3.4, §4.2, F | Phân biệt luồng MQTT của thiết bị với REST của trình duyệt. ESP32 quyết định đầu ra rơ-le. |
| 10 | §3.5, E | [ERD chi tiết](Database_Schema.mmd) dùng khi hỏi về khóa, chỉ mục và liên kết do ứng dụng quản lý. |
| 11–13 | §4.1, §4.6, §5.2, H.2, H.11 | Cờ hiện diện giữ 3 giây. Chờ vắng mặc định 120 giây. Ngưỡng có người trên bo nâng cấp là 26/24 °C, cài mới là 30/28 °C. [Hai yêu cầu độc lập](../firmware/sensor_console/control.h#L117) thay thế thuật toán cũ trong bản mô phỏng lưu trữ. |
| 14–15 | §4.2, §4.5, A | Lập lịch từ thời khóa biểu 24 giờ tới. [Scheduler](../backend/scheduler.py#L32) chờ lệnh đang xử lý. [ACK](../firmware/sensor_console/telemetry.h#L284) xác nhận theo mã lệnh, [telemetry](../firmware/sensor_console/telemetry.h#L328) báo phiên bản lịch. |
| 16–18 | §4.5, §5.6, H.8 | Phân biệt QoS 1 với ACK ứng dụng. Hạn lệnh 5 giây do máy chủ cấp khác với cận kiểm tra đồng hồ 15 giây trong firmware. |
| 19 | §3.7–3.8, §4.4, J–K | Trình bày quyền theo phòng, triển khai VPS và giới hạn về OTA, mTLS, nhật ký quản trị. |
| 20–21 | §4.3, G | Bản trình diễn 2 phút rút gọn từ G.2. [Vượt ngưỡng](../simulator/device.py#L120) tăng cả nhiệt độ và CO₂. |
| 22–23 | §5.1–5.3, §6.1, H.6 | NFR2a đo từ lúc nhấn đến ACK. [NFR2b](../evaluation/check_hardware_browser.mjs#L240) kiểm tra mẫu mới trong 12 giây sau ACK. |
| 24 | §5.4, §5.6, H.8, I | Tách hai khoảng đo thực tế, lần ngắt broker 27 giây, mô hình 10 phút và tải tổng hợp 7 ngày. |
| 25 | §5.5 | Nêu cả thay đổi CO₂ khi vào lớp và thời gian chạy quạt. Giữ nhãn mô phỏng. |
| 26 | §5.8, H.1, H.4 | Lỗi cực tính rơ-le đã có cách xử lý. Đợi đồng hồ sẵn sàng trước khi gửi lịch là đề xuất cải tiến phía máy chủ. |
| 27–28 | §6.3–6.6, §7–9, B, L | Xác nhận chi phí và phần việc từng người. Gắn nguồn từ chương 9 hoặc tệp bằng chứng vào chân slide. |

## Bằng chứng số liệu

- [CSV phần cứng](../evaluation/results/benchmark-cuoi-ky.csv) ghi 20/20 mẫu hiển thị trong 10 giây, tối đa 2,262 giây. 10/10 ACK hiển thị trong 5 giây, tối đa 2,396 giây. Mất kết nối hiển thị sau 14,973 giây. [Mô phỏng cục bộ](../evaluation/results/do-tre-demo-local.json) mất 15,5294 giây.
- [Chi tiết lệnh](../evaluation/results/do-tre-quat-muc-h.json) ghi 10/10 mẫu mới khớp. Cộng thời gian tới ACK và từ ACK tới mẫu mới theo từng lần cho thấy lần 2 và 10 mất khoảng 5,522 và 5,526 giây từ lúc nhấn.
- [Hồ sơ 60,35 giờ](../evaluation/results/do-that-vps.json) có 7 lần khởi động. Tỷ lệ 33.476/35.189 = 95,13% chỉ xét dải số thứ tự quan sát được ở từng lần khởi động. [Đợt kiểm tra khác](../evaluation/results/live-receipt-run-20261221.json) ghi 32.556 mẫu trực tiếp trong 45 giờ 12 phút 55 giây từ một lần khởi động, khoảng cách tối đa 7,25 giây. Không suy ra số lần can thiệp từ hai số liệu này.
- [Tải SQLite](../evaluation/results/ket-qua-chay.json) gồm 120.960 bản ghi tổng hợp. Tổng chi phí 5 năm theo [§6.4](IoT_Group11_Report.md#64-cost-and-tco) là 32.995.000 đồng cho một phòng và 65.945.000 đồng cho 10 phòng. Đây là ước tính.

## Cách đọc slide 25

Ở slide 25, nêu cả lợi ích dự kiến và chi phí vận hành của thông gió trước giờ học. [Dữ liệu mô phỏng lưu trữ](../evaluation/results/ket-qua-thong-gio.csv) cho phép ghép từng cặp cùng kịch bản, sĩ số và hạt giống ngẫu nhiên. Trong điều kiện trao đổi khí trung bình, 12/15 cặp có CO₂ lúc vào lớp thấp hơn. Trung vị chênh lệch là −133,4 ppm, đổi lại quạt chạy thêm 8,4 phút. Khi chỉ tuần hoàn khí, 0/15 cặp cải thiện. Thí nghiệm này có trước hai bộ ngưỡng theo hiện diện. Chưa thể dùng kết quả để khẳng định mức giảm CO₂ hoặc tiết kiệm điện ở phòng thật.
