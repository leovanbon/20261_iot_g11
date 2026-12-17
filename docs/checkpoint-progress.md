# Bằng chứng tiến độ tại Checkpoint 1

Biên bản dưới đây ghi nhận kết quả tại mốc Checkpoint 1. Xem [README dự án](../README.md) để vận hành bản hiện tại và [bộ kết quả cuối kỳ](../evaluation/README.md) để đối chiếu kiểm thử mô phỏng, mạch thật và VPS.

Đã triển khai luồng giả lập cảm biến → MQTT Mosquitto → backend Python → SQLite → dashboard web. Lệnh từ web đi qua API và MQTT tới simulator, có xác nhận thực thi. Đây là demo phần mềm với dữ liệu giả lập, chưa phải dữ liệu cảm biến thật.

## Kiểm tra đã chạy

- `node --check web/app.js`: đạt.
- Python compile cho backend, simulator, runner và luật điều khiển: đạt.
- `python3 -m unittest discover -s tests -v`: 3 tests đạt trong khoảng 66 giây.
- Kiểm thử đầu cuối dùng broker thật, HTTP thật và database tạm riêng; không sửa database demo.
- Đã kiểm tra cảnh báo/quạt khi CO₂ cao, hạ về bình thường, xác nhận/từ chối lệnh, điều khiển thủ công, mẫu lỗi null, từ chối ngưỡng sai, lưu ngưỡng, truy vấn lịch sử, phát hiện offline và tự phục hồi.

## Chưa kiểm chứng

- DHT22, MH-Z19C, relay, nguồn và quạt thật.
- Hoạt động liên tục 7 ngày; hiện đã có cơ chế giữ dữ liệu 7 ngày nhưng chưa chạy đủ thời gian này.
- Giao diện trên thiết bị di động thật và nghiệm thu độ trễ trên Wi-Fi thực tế.
- TLS, đăng nhập, phân quyền và cloud.

Backend thực tế là Python + SQLite; slide trước đây đề xuất Node.js cần cập nhật nếu báo cáo phần đã triển khai.
