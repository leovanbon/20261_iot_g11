# Đối chiếu 26 slide với báo cáo nhóm 11

Đối chiếu [dàn ý 15 phút](Slide_Outline.md) và [trích mã](Slide_Code.md) với [báo cáo chính](IoT_Group11_Report.md). Số mục dưới đây thuộc báo cáo. Bảng ghi nhận hiện trạng và đề xuất sửa, chưa thay đổi ba tài liệu trên.

## Những điểm cần xử lý trước khi trình bày

| Vị trí | Phát hiện | Cách trình bày chính xác |
|---|---|---|
| Báo cáo [§4.6](IoT_Group11_Report.md#L650), slide 13 | Báo cáo gọi `automatic()` là thuật toán dùng chung. [common.py](../common.py#L91) ghi rõ hàm này chỉ còn dùng cho mô phỏng cũ. | Giữ sơ đồ slide 13. Thay ví dụ trong báo cáo bằng [control::update](../firmware/sensor_console/control.h#L111) và [FanController](../common.py#L57). Nhiệt độ và CO₂ giữ hai trạng thái độc lập. [Thiết bị mô phỏng](../simulator/device.py#L36) dùng FanController. |
| Báo cáo [§4.5](IoT_Group11_Report.md#L627), slide 08 và 14 | Sơ đồ vẽ nhánh gửi lại khi lệnh đang chờ và ghi phiên bản lịch trong ACK. [Scheduler](../backend/scheduler.py#L32) thực tế chờ lệnh đang xử lý. | Vẽ hai bước riêng. [ACK](../firmware/sensor_console/telemetry.h#L284) mang mã lệnh, trạng thái và lỗi. [Telemetry](../firmware/sensor_console/telemetry.h#L328) mang `schedule_revision`. Không đưa sơ đồ cũ lên slide nguyên trạng. |
| Slide 04 và 22, [§2.3](IoT_Group11_Report.md#L253) | Slide thiếu giới hạn quan sát NFR2b. Con số 8/10 dễ bị hiểu thành kết quả nghiệm thu. | “NFR2a đạt 10/10 ACK trong 5 giây từ khi nhấn. NFR2b đạt 10/10 mẫu mới khớp trạng thái trong 12 giây sau ACK.” 8/10 trong 5 giây từ khi nhấn là phép tính bổ sung. [Cách đo](../evaluation/check_hardware_browser.mjs#L240). |
| Slide 20, [G.2](IoT_Group11_Report.md#L1625) | Dàn ý hướng dẫn chọn “CO₂ cao”. [Nút thực tế](../web/index.html#L170) là “Vượt ngưỡng”. | “Chọn Tự động → Cài đặt → Kịch bản thử nghiệm → Vượt ngưỡng.” [Kịch bản](../simulator/device.py#L120) tăng cả nhiệt độ lên khoảng 32 °C và CO₂ lên khoảng 1.400 ppm. Không dùng lần này để kết luận riêng về tác động của CO₂. |

## Đối chiếu từng phần

| Slide | Mục báo cáo | Nhận xét |
|---|---|---|
| 01–02 | §1.1–1.6 | Bài toán và mục tiêu phù hợp. Nên nói rõ phạm vi một phòng có ESP32 thật và các phòng giả lập. Ca học 09:00 là ví dụ. |
| 03–04 | §2, A | Có hai vai trò và các NFR. Bổ sung cửa sổ NFR2b như trên. Có thể đưa FR2 về lỗi CO₂ vào lời dẫn slide 12. |
| 05–06 | §3.1–3.2, B–D, H.4–H.5 | Sơ đồ và chân lắp thực tế khớp. GPIO32 và kích mức cao khác mặc định GPIO33 và kích mức thấp. |
| 07–08 | §3.3–3.4, §4.5 | Phân chia MQTT và REST hợp lý. Khi nói về đồng bộ lịch, tách ACK và phiên bản do thiết bị báo về. |
| 09–11 | §3.3, §3.5–3.6, §4.2, E–F | Có mô-đun, cơ sở dữ liệu và lựa chọn công nghệ. Dùng F cho câu hỏi về đường dẫn API và quyền. Các liên kết nét đứt ở slide 10 là quan hệ trong mã ứng dụng. |
| 12–13 | §4.1, §4.6, §5.2, H.2 và H.11 | Ghi rõ 26/24 °C là ngưỡng có người trên [bo đã nâng cấp](IoT_Group11_Report.md#L718). Mặc định khi cài mới là [30/28 °C](IoT_Group11_Report.md#L500). Thời gian giữ chỉ báo 3 giây độc lập với bộ đếm vắng 120 giây. |
| 14 | §4.2, §5.5, FR10–11a | Chỉ dùng thời khóa biểu 24 giờ tới. So sánh có lịch sử trong §5.5 là thí nghiệm cũ. |
| 15–17 | §3.5, §4.5, §5.6, E, H.8 | Khớp về chống trùng, xác nhận lệnh và gửi bù. Phân biệt hạn lệnh 5 giây do [máy chủ cấp](../backend/commands.py#L8) với [kiểm tra đồng hồ](../firmware/sensor_console/telemetry.h#L241) trên ESP32. |
| 18 | §3.7–3.8, §4.4, §6.5, J–K | Phù hợp ở mức tổng quan. Dùng J.13 khi hỏi về OTA, mTLS, nhật ký quản trị và căn cứ xử lý dữ liệu hiện diện. |
| 19–20 | §4.3, G | Hai phút là bản rút gọn của kịch bản năm phút. Chuẩn bị sẵn ca học, tránh khung quạt đang chạy khi thử ngưỡng và xóa ca thử sau demo. |
| 21–22 | §5.1–5.3, H.4, H.6 | Lỗi cực tính rơ-le và số liệu đúng. Nêu rõ phép đo mất kết nối trên phần cứng chỉ có một lần, bản mô phỏng vượt mốc 15 giây. |
| 23–24 | §5.4–5.7, §6.1, H.8, I | Phân biệt thử ngắt broker 27 giây, mô hình mất mạng 10 phút và tải SQLite tổng hợp 7 ngày. Chưa có nhật ký can thiệp đủ một tuần. |
| 25 | §6.3–6.5, §7.3, B | Hai kịch bản chi phí khớp §6.4, chưa tính giá LED hiện diện và điện trở. Nêu rõ kịch bản 10 phòng tính 11 thiết bị. |
| 26 | §6.6, §7–8, L | Kết luận trả lời tình huống mở đầu. Còn thiếu tên, MSSV và minh chứng đóng góp đã xác nhận. Chuẩn bị một bài học cụ thể cho từng người. |
| Dự phòng A–E | §9, phụ lục A–L | Dùng tài liệu tham khảo của §9 và đường dẫn bằng chứng ở chân trang. Giữ bảng API, nhật ký thử nghiệm và bàn giao để trả lời câu hỏi. |

## Bằng chứng số liệu

- [CSV phần cứng](../evaluation/results/benchmark-cuoi-ky.csv) ghi 20/20 mẫu hiển thị trong 10 giây, tối đa 2,262 giây. 10/10 ACK hiển thị trong 5 giây, tối đa 2,396 giây. Mất kết nối hiển thị sau 14,973 giây. [Mô phỏng cục bộ](../evaluation/results/do-tre-demo-local.json) mất 15,5294 giây.
- [Chi tiết lệnh](../evaluation/results/do-tre-quat-muc-h.json) ghi 10/10 mẫu mới khớp. Cộng thời gian tới ACK và từ ACK tới mẫu mới theo từng lần cho thấy lần 2 và 10 mất khoảng 5,522 và 5,526 giây từ lúc nhấn.
- [Hồ sơ 60,35 giờ](../evaluation/results/do-that-vps.json) có 7 lần khởi động. Tỷ lệ 33.476/35.189 = 95,13% chỉ xét dải số thứ tự quan sát được ở từng lần khởi động. [Đợt kiểm tra khác](../evaluation/results/live-receipt-run-20261221.json) ghi 32.556 mẫu trực tiếp trong 45 giờ 12 phút 55 giây từ một lần khởi động, khoảng cách tối đa 7,25 giây. Không suy ra số lần can thiệp từ hai số liệu này.
- [Tải SQLite](../evaluation/results/ket-qua-chay.json) gồm 120.960 bản ghi tổng hợp. Tổng chi phí 5 năm theo [§6.4](IoT_Group11_Report.md#L1091) là 32.995.000 đồng cho một phòng và 65.945.000 đồng cho 10 phòng. Đây là ước tính.

## Nếu chỉ bổ sung một kết quả đánh giá

Ở slide 23 hoặc phần hỏi đáp, nêu cả lợi ích dự kiến và chi phí vận hành của thông gió trước giờ học. [Dữ liệu mô phỏng lưu trữ](../evaluation/results/ket-qua-thong-gio.csv) cho phép ghép từng cặp cùng kịch bản, sĩ số và hạt giống ngẫu nhiên. Trong điều kiện trao đổi khí trung bình, 12/15 cặp có CO₂ lúc vào lớp thấp hơn. Trung vị chênh lệch là −133,4 ppm, đổi lại quạt chạy thêm 8,4 phút. Khi chỉ tuần hoàn khí, 0/15 cặp cải thiện. Thí nghiệm này có trước hai bộ ngưỡng theo hiện diện. Chưa thể dùng kết quả để khẳng định mức giảm CO₂ hoặc tiết kiệm điện ở phòng thật.
