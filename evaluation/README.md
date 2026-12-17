# Bộ dữ liệu và kết quả báo cáo

- [Benchmark cuối kỳ trên ESP32 và dashboard](results/benchmark-cuoi-ky.md) có số đo cập nhật dashboard, ACK lệnh và thời điểm báo ngoại tuyến từ Firefox qua HTTPS.
- [Báo cáo dữ liệu, mô phỏng và thử tải](results/bao-cao-ket-qua.md) và [workbook](results/so-lieu-bao-cao.xlsx) ghi lại đợt thống kê và kiểm thử trước đó.
- [Phương pháp thực nghiệm](../docs/experiments.md) hướng dẫn đo phần cứng, kiểm tra hiện diện và tạo dữ liệu mô phỏng có căn cứ.

Chỉ tiêu nghiệm thu lấy từ slide 6 của `iot-1.pdf`. Kiểm thử lưu trữ 7 ngày dùng 120.960 bản ghi mô phỏng trên SQLite. Kịch bản offline 10 phút đã chạy trong mô hình. Phép thử gửi bù trên thiết bị thật sử dụng lần gián đoạn broker 27 giây.

## Tạo lại từ thống kê đã lưu

Chạy ở thư mục gốc của repo. Kiểm thử demo cần Python 3 và các lệnh Mosquitto của dự án. Bước xuất báo cáo cần `matplotlib` và `openpyxl`.

```sh
python3 evaluation/check_demo_timing.py evaluation/results/do-tre-demo-local.json
python3 evaluation/generate_scenarios.py evaluation/results/do-that-vps.json evaluation/results
python3 evaluation/render_report.py evaluation/results
```

Đo độ trễ mất khoảng hai phút. Mô phỏng dùng seed cố định. Số đo thời gian và kích thước SQLite có thể thay đổi theo máy.

Để tạo lại thống kê đo thật, chạy `profile_measurements.py` trên máy giữ tệp SQLite. Script mở tệp ở chế độ chỉ đọc và ghi JSON tổng hợp ra stdout. Tham số `--device` chọn ESP32 khi cơ sở dữ liệu có nhiều nguồn.

```sh
python3 evaluation/profile_measurements.py /var/lib/iot-g11/room.sqlite
```

## Cột dùng khi phân tích

| Tệp | Một dòng đại diện cho | Cột cần lưu ý |
|---|---|---|
| `mo-phong-thong-gio.csv.gz` | Một bước mô phỏng 5 giây | Cặp so sánh trùng `scenario`, `class_size` và `seed`. `co2_model_ppm` là nồng độ theo mô hình. `co2_sensor_ppm` có nhiễu và để trống khi lỗi. `fan_on` mô tả trạng thái quạt mô phỏng, `scheduled_fan` mô tả đóng góp của lịch. |
| `ket-qua-thong-gio.csv` | Một lượt chạy của một phương án | `entry_co2_ppm` tính vào giờ có người thực tế trong kịch bản. `occupied_minutes_over_1000` tính trong các bước có người. `fan_minutes` tính trên toàn lượt chạy. |
| `du-doan-hien-dien-kiem-tra.csv` | Một khung 30 phút trong hai tuần kiểm tra | `actual_occupied` là nhãn từ kịch bản. Hai cột còn lại là dự đoán. Các tuần dùng để chấm điểm nằm sau tập lịch sử. |
| `kich-ban-offline-10-phut.csv` | Một bước của tình huống mô phỏng offline | Giữ nguyên cửa sổ đã lưu, đổi CO₂ để thử nhánh ngưỡng và đệm số mẫu. `replayed_in_model` ghi số mẫu bàn giao khi mô hình chuyển sang online. |
| `tai-sqlite-7-ngay.csv.gz` | Một bản ghi tải SQLite | Bộ 120.960 dòng có chu kỳ 5 giây. Thời gian xử lý đo trên SQLite tạm trên máy local. |

File `do-that-vps.json` lưu thống kê đo thật theo thiết bị và theo giờ. Toàn bộ tệp mô phỏng mang `data_origin=synthetic` ngay trong dữ liệu. Số đo thời gian ở demo được ghi trực tiếp khi chạy thử localhost với nguồn vào giả lập.

## Đo trên dashboard với ESP32 thật

Dùng Node.js 22 trở lên và Firefox. Tệp đăng nhập cục bộ chứa `url`, `username` và `password` của hệ thống dự án. Giữ tệp này trong thư mục dữ liệu riêng.

```sh
node evaluation/check_hardware_browser.mjs display data/vps-quanly.local.json evaluation/results/do-tre-hien-thi-thiet-bi-that.json
node evaluation/check_hardware_browser.mjs commands data/vps-quanly.local.json evaluation/results/do-tre-quat-muc-h.json
node evaluation/check_hardware_browser.mjs offline data/vps-quanly.local.json evaluation/results/do-tre-offline-thiet-bi-that.json
python3 evaluation/render_hardware_benchmark.py
```

Phép thử `display` ghi thời điểm giá trị được cập nhật trong DOM. Dấu thời gian gốc từ ESP32 có độ phân giải một giây. Phép thử `commands` bấm các nút điều khiển thật, ghi thời gian từ lúc bấm đến khi dashboard hiện ACK và đối chiếu trạng thái quạt trong bản tin tiếp theo. Chạy phép thử lệnh khi tải đang ở điều kiện thử được phép bật tắt. Thời điểm cánh quạt bắt đầu quay cần phép đo vật lý riêng.

Phép thử `offline` quan sát một lần gián đoạn đã lên kế hoạch và lần phục hồi sau đó. Ở đợt đo cuối kỳ, gián đoạn xảy ra khi nạp firmware để chỉnh radar.
