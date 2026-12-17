# Kiểm thử thiết bị thật và dashboard cuối kỳ

Đo ngày 16/12/2026 với ESP32 thật, VPS đang triển khai và Firefox chạy dashboard qua HTTPS. Các số dưới đây là kết quả chạy thật trên hệ thống.

## Kiểm tra lệnh quạt

Nút **Bật quạt** gửi fan=true, nút **Tắt quạt** gửi fan=false. Khi chạy thủ công, ESP32 áp dụng trạng thái vào GPIO26 rồi phát ACK. Lệnh Bật đặt GPIO26 ở HIGH, lệnh Tắt đặt chân ở LOW. Mạch thử dùng jumper H và tải qua COM–NO theo xác nhận tại mạch. Log khởi động xác nhận GPIO26 dùng cấu hình kích mức cao.

Trong phép thử hai lệnh qua API, client nhận ACK của Bật sau 2,073 s và Tắt sau 2,004 s. Hai bản tin mới lần lượt xác nhận fan=true và fan=false.
Trong benchmark trình duyệt ngày 16/12/2026 sau khi chuyển sang kích mức cao, 10/10 bản tin sau lệnh phản ánh đúng giá trị được yêu cầu. Phép đo ACK kết thúc khi dashboard hiển thị xác nhận của ESP32.

Người dùng quan sát tại mạch trong lượt thử hai lệnh qua API và xác nhận quạt quay khi Bật, dừng khi Tắt. Mốc bắt đầu quay của cánh quạt chưa được bấm giờ.

Bộ kiểm thử tích hợp và đơn vị của dự án đạt 16/16 phép thử.

## Benchmark độ trễ

| Hạng mục | Lượt đạt hoặc phạm vi đo | P50 / P95 / lớn nhất (s) |
|---|---:|---:|
| NFR1 · hiển thị trong 10 s | 20/20 bản tin | 2,232 / 2,260 / 2,262 |
| NFR2 · hiện ACK trong 5 s | 10/10 lệnh Bật/Tắt | 1,448 / 2,174 / 2,396 |
| NFR3 · báo ngoại tuyến trong 15 s | Một lần gián đoạn khi nạp firmware | 14,973 s |

Chuỗi hiển thị gồm 20 bản tin liên tiếp theo số thứ tự ESP32. Ước lượng thời gian từ lúc đo đến VPS là 1,258 / 1,875 / 1,903 s. Từ thời điểm VPS tiếp nhận đến lúc DOM cập nhật là 0,762 / 0,983 / 1,009 s. Dấu giờ đo trên ESP32 làm tròn theo giây, nên các số từ thời điểm đo là ước lượng. RTT nhỏ nhất dùng để đối chiếu đồng hồ trình duyệt và VPS là 68,0 ms.

![Độ trễ hiển thị và ACK trên dashboard](benchmark-cuoi-ky.png)

Dòng NFR3 tính từ lúc VPS nhận bản tin cuối đến khi DOM báo ngoại tuyến. Thời gian từ lúc báo ngoại tuyến đến khi giao diện báo kết nối lại là 20,039 s. RTT dùng đối chiếu đồng hồ trong lần đo này là 58,0 ms. Giá trị quan sát ở sát mốc 15 s.

## Cấu hình radar sau kiểm thử

Đã thu vùng thử về gate 1, tương ứng bước khoảng cách khoảng 0,7 m. Đọc lại sau khi khởi động radar xác nhận thời gian giữ 15 giây. Firmware giám sát đọc OT2 qua GPIO32.

## Bằng chứng bổ sung từ đợt đo trước

NFR4 có thử nghiệm SQLite cục bộ trên 120.960 bản ghi mô phỏng, tương đương 7 ngày ở chu kỳ 5 s. NFR5 có thử nghiệm gửi bù thực tế sau khi gián đoạn broker 27 s và kịch bản mất mạng 10 phút trên mô hình. Chưa có kết quả nghiệm thu điều khiển vật lý liên tục 10 phút khi offline.

Chi tiết có trong [bộ số liệu thực nghiệm trước](bao-cao-ket-qua.md).

## Tệp đính kèm

- [CSV tổng hợp theo lượt](benchmark-cuoi-ky.csv)
- [Chi tiết 20 lần hiển thị](do-tre-hien-thi-thiet-bi-that.json)
- [Chi tiết 10 lệnh quạt](do-tre-quat-muc-h.json)
- [Chi tiết lệnh quạt trước khi chỉnh cực tính](do-tre-quat-thiet-bi-that.json)
- [Chi tiết chuyển trạng thái ngoại tuyến](do-tre-offline-thiet-bi-that.json)

[Cách tái lập phép đo](../README.md).
