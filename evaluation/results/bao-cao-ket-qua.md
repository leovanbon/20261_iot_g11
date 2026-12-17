# Kết quả đo và đánh giá hệ thống IoT nhóm 11

## 1. Đo thật trên bộ mẫu

Trích thống kê SQLite lúc 16:51:33 15/12/2026 (UTC+7). Có **35.107 bản ghi** từ ESP32, từ 18:01:13 12/12/2026 đến 06:22:26 15/12/2026, trải qua **60,35 giờ** có gián đoạn. Cả ba kênh có giá trị được receiver chấp nhận ở 34.455 bản ghi (98,14%).

| Kênh đo | Mẫu hợp lệ | Nhỏ nhất | P05 | Trung vị | P95 | Lớn nhất |
|---|---:|---:|---:|---:|---:|---:|
| Nhiệt độ (°C) | 35.092 | -12,3 | 23,0 | 25,4 | 26,3 | 30,4 |
| Độ ẩm (%RH) | 35.092 | 33,2 | 66,2 | 71,8 | 78,3 | 80,2 |
| CO₂ (ppm) | 34.468 | 413 | 429 | 656 | 1.566 | 1.929 |

- CO₂ vượt ngưỡng demo 1.000 ppm ở 3.489/34.468 mẫu hợp lệ (10,12%). Cảm biến báo làm nóng ở 454 mẫu và lỗi UART ở 185 mẫu. Các cờ lỗi được giữ trong thống kê.
- DHT22 có 1 mẫu dưới 0 °C. Giá trị gốc vẫn nằm trong bảng, còn mô phỏng lấy trung vị làm mức nền. Đợt đo chưa đi kèm cảm biến tham chiếu để đánh giá độ chính xác tuyệt đối.
- Có 10.651 mẫu gửi bù (30,34%). Khoảng cách trung vị giữa hai mẫu trên trục thời gian là 5,201 s. Sau khi xếp các mẫu theo thời điểm đo của lịch sử, vẫn có 342 khoảng cách trên 15 s. Trong 7 phiên khởi động của firmware mới, SQLite có 33.476/35.189 số thứ tự, thiếu 1.713 (4,87%). Mẫu số tính từ số thứ tự nhỏ nhất đến lớn nhất trong từng phiên. Các khoảng trước mẫu đầu, sau mẫu cuối và khi thiết bị mất nguồn nằm ngoài phép tính.
- Ước lượng từ dấu giờ đo của ESP32 đến thời điểm nhận bản tin ở VPS có P50 1,356 s và P95 3,340 s trên 20.148 mẫu gửi mới có tuổi khi gửi ≤ 1 s, có dấu giờ lệch thời điểm nhận ≤ 15 s. Dấu giờ mạch có độ phân giải một giây. Đây là độ trễ tới bộ nhận, trước bước hiển thị.
- mmWave báo có người ở 35.106/35.107 bản ghi có cờ hiện diện. Chưa có nhãn đối chứng vào/ra cho đợt đo, nên tỷ lệ này mô tả tín hiệu mà thiết bị gửi.
- Trong khoảng đo, VPS có 210 ACK từ chối đồng bộ lịch với lý do `Waiting for NTP`. Số đếm theo lệnh lưu trong SQLite, gồm cả các lần thử lại. Phân bố trạng thái có trong workbook.

![Thống kê số đo thật theo giờ](do-that-theo-gio.png)

## 2. Mô phỏng CO₂ và thông gió phòng học

Giả định phòng trộn đều 180 m³, CO₂ ngoài trời 420 ppm, phát thải 0,0045 L/s/người, tốc độ trao đổi khi tắt quạt 0,5 ACH. Các giá trị này là tham số kịch bản. Đợt đo bộ mẫu cung cấp mức CO₂ ban đầu trong khoảng P50–P95, trung vị nhiệt/ẩm và dao động ngắn hạn ước lượng từ P68 độ lớn chênh lệch giữa các mẫu cách nhau 4–6 s. Độ lệch chuẩn của nhiễu thêm vào là 0,05 °C, 0,071 điểm %RH và 1,41 ppm. Xác suất mẫu CO₂ lỗi ngoài warm-up là 0,53%. Quạt tuần hoàn giữ nguyên trao đổi khí ngoài. Giá trị 1.000 ppm là ngưỡng điều khiển của demo. [Mô hình CO₂ trong nhà của NIST](https://www.nist.gov/publications/indoor-carbon-dioxide-metric-analysis-tool). [Tốc độ phát CO₂ theo người](https://www.nist.gov/publications/carbon-dioxide-generation-rates-building-occupants).

Chạy 60 cặp, gồm 4 mức thông gió × 3 sĩ số (20, 35, 50) × 5 seed. Hai nhánh dùng cùng điều kiện ban đầu, giờ đến thực tế, chuỗi hiện diện, nhiễu và lỗi cảm biến. Nhánh thông gió trước dùng cùng luật ngưỡng với nhánh cơ sở và thêm 5, 10 hoặc 15 phút chạy trước lịch. Mỗi lượt dài 2 giờ, bước 5 giây, tổng 172.800 dòng. Chênh lệch dưới đây tính theo từng cặp bằng kết quả có thông gió trước trừ kết quả theo ngưỡng, rồi lấy trung vị trong mỗi nhóm.

| Kịch bản | ACH khi bật | Cặp giảm CO₂ lúc vào lớp | Δ CO₂ lúc vào (ppm) | Δ phút có người trên 1.000 ppm | Δ phút quạt chạy |
|---|---:|---:|---:|---:|---:|
| Tuần hoàn | 0,5 | 0/15 | 0,00 | 0,00 | 0,00 |
| Trao đổi thấp | 2,0 | 9/15 | -53,59 | -1,25 | 6,83 |
| Trao đổi vừa | 3,5 | 12/15 | -133,44 | -1,83 | 8,42 |
| Trao đổi cao | 5,0 | 12/15 | -200,64 | -2,67 | 9,83 |

Ví dụ phòng giả định 35 người và 3,5 ACH khi bật quạt, CO₂ lúc vào lớp lần lượt là 734,54 và 568,58 ppm. Tổng thời gian quạt chạy lần lượt là 70,75 và 82,42 phút. Giảm CO₂ đầu giờ có thể đi kèm tăng thời gian quạt chạy. Kịch bản tuần hoàn chỉ thay đổi lịch bật quạt, vì lưu lượng khí ngoài trong mô hình giữ cố định.

![Hai phương án trên cùng một kịch bản mô phỏng](mo-phong-so-sanh.png)

## 3. Đánh giá dự đoán hiện diện trên dữ liệu mô phỏng

Tạo 8 tuần có lịch học, giờ đến lệch lịch, tiết hủy và một số khung sử dụng lặp lại ngoài thời khóa biểu. Sáu tuần đầu tạo lịch sử, hai tuần cuối dành riêng để chấm điểm. Nhãn có người được gán khi phòng có người ít nhất 15 phút trong khung 30 phút. Lịch sử giả lập cảm biến dùng tỷ lệ âm giả và dương giả giả định 2%. Bản kết hợp dùng hàm dự đoán hiện có trong backend và chỉ nhìn lịch sử trước tập kiểm tra.

| Phương án | Khung | Accuracy | Precision | Recall | F1 | TP / TN / FP / FN |
|---|---:|---:|---:|---:|---:|---|
| Thời khóa biểu | 336 | 92,56% | 80,77% | 86,30% | 83,44% | 63 / 248 / 15 / 10 |
| Thời khóa biểu + lịch sử | 336 | 94,94% | 82,56% | 97,26% | 89,31% | 71 / 248 / 15 / 2 |

## 4. Đối chiếu yêu cầu báo cáo

Các mốc dưới đây lấy từ slide 6 của báo cáo Checkpoint 1 nhóm 11 (`iot-1.pdf`).

| Yêu cầu | Nguồn | Quan sát | Kết luận |
|---|---|---|---|
| NFR1 – Cập nhật ≤ 10 s, 20 bản tin | Kiểm thử localhost với thiết bị giả lập | 20 mẫu · P50 0,311 s · P95 0,394 s · tối đa 0,404 s | Đạt ở client HTTP poll 1 s của demo. Chưa đo đến bước vẽ trên trình duyệt qua Internet. |
| NFR2 – ACK ≤ 5 s, 10 lệnh quạt | Kiểm thử localhost với thiết bị giả lập | 10/10 lệnh applied trong 5 s · tối đa 1,011 s | Đạt ở demo. Cơ sở dữ liệu VPS lưu kết quả ACK phần cứng mà thiếu dấu giờ nhận ACK. |
| NFR3 – Báo ngoại tuyến ≤ 15 s | Kiểm thử localhost với thiết bị giả lập | Client thấy offline sau 15,529 s tính từ mẫu cuối | Vượt mục tiêu ở lần thử. Backend dùng ngưỡng 15 s, client truy vấn mỗi 1 s. |
| NFR4 – Truy vấn 7 ngày, mỗi 5 s | SQLite cục bộ với tải mô phỏng | 120.960 dòng · 600 điểm lịch sử · P50 truy vấn 294,68 ms | Đạt kiểm thử dung lượng và truy vấn. VPS có ít hơn 7 ngày đo thật tại thời điểm chốt. |
| NFR5 – Điều khiển độc lập khi mất mạng 10 phút | Kịch bản mô phỏng + lần thử ESP32 trước đó | Mô phỏng giữ lịch/điều khiển ngưỡng và đệm 120 mẫu trong 10 phút. ESP32 đã gửi bù 4 mẫu trong lần ngắt broker 27 s ngày 13/12. | Đã kiểm chứng gửi bù trong lần thử ngắn. Cần phiên đo phần cứng riêng để nghiệm thu đủ 10 phút. |

Các phép đo độ trễ cục bộ dùng MQTT và backend thật với dữ liệu từ simulator. Kiểm thử lưu trữ nạp lô vào SQLite tạm và gọi hàm truy vấn lịch sử của ứng dụng. Thời gian truy vấn phản ánh máy chạy phép thử này. Các phép thử này dùng thư mục dữ liệu và cổng riêng.

## Dữ liệu và cách tái lập

- [Workbook tổng hợp](so-lieu-bao-cao.xlsx) có bảng đo thật, số liệu theo giờ, độ trễ từng lượt, bảng NFR và kết quả mô phỏng.
- [Thống kê VPS](do-that-vps.json) gồm kết quả tổng hợp, theo giờ, phân bố và ACK. `data_origin=measured`.
- [Chuỗi thông gió 5 giây](mo-phong-thong-gio.csv.gz) và [kết quả từng lượt](ket-qua-thong-gio.csv) có nhãn `data_origin=synthetic`.
- [Dữ liệu dự đoán](du-doan-hien-dien-kiem-tra.csv), [offline 10 phút](kich-ban-offline-10-phut.csv) và [tải 7 ngày](tai-sqlite-7-ngay.csv.gz) đều là dữ liệu mô phỏng.
- [Chi tiết đo thời gian demo](do-tre-demo-local.json) và [tham số mô phỏng, kết quả benchmark](ket-qua-chay.json).
- [Hướng dẫn chạy lại](../README.md).
