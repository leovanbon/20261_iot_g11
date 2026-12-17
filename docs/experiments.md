# Đo trên bộ mẫu và sinh dữ liệu phòng học

Nhóm có thể dùng số đo thật để kiểm chứng thiết bị và ước lượng nhiễu. Thể tích phòng học, số người và lưu lượng trao đổi khí dùng làm tham số mô phỏng riêng. Tách hai tập dữ liệu từ lúc lưu để các kết quả mô hình có thể tái lập.

## 1. Đo những gì với thiết bị hiện có

| Phiên đo | Cách đo | Lấy gì từ kết quả |
|---|---|---|
| Nền CO₂, nhiệt độ và độ ẩm | Cho cảm biến ổn định theo thời gian làm nóng. Đặt cố định tại một vị trí trong không gian đang dùng, cách nguồn hơi thở trực tiếp và luồng gió quạt. Ghi mẫu mỗi 5 giây trong 20–30 phút khi khu vực ít biến động. Đo nền ngoài trời ở vị trí thoáng nếu thuận tiện, ghi rõ thời điểm và vị trí. Lặp lại ở vài thời điểm. | Mức nền cùng độ dao động ngắn hạn, số mẫu thiếu và trạng thái lỗi. |
| Khoảng có người và không có người | Ghi giờ vào/ra và số người bằng quan sát, sau đó đối chiếu mmWave. Thử khi người ngồi yên và khi đi vào/ra. Lặp cả khi có người ở gần nhưng ngoài vùng cần phát hiện. | Dương giả, âm giả, độ trễ phát hiện và thời gian giữ trạng thái. Dữ liệu mmWave trong hệ thống là có/không; số người đến từ nhãn quan sát hoặc kịch bản mô phỏng. |
| Điều khiển và truyền thông | Đặt ngưỡng thử gần số đo đang có hoặc dùng simulator. Ghi thời điểm gửi bản tin, hiển thị, gửi lệnh, nhận ACK và chuyển relay. Dùng quạt nhỏ hoặc LED tải của bộ mẫu. Rút Wi-Fi đủ lâu để quan sát điều khiển tại chỗ trước khi nối lại. | Độ trễ web, độ trễ ACK, thời gian báo ngoại tuyến, tỷ lệ mẫu mất và thực thi lịch cục bộ. |
| CO₂ suy giảm tự nhiên, nếu có đợt phù hợp | Nếu số đo trong khu vực tăng trong quá trình sử dụng bình thường, tiếp tục ghi khi mọi người ra khỏi khu vực và trạng thái cửa/quạt giữ ổn định. Ghi cùng giá trị nền ngoài trời. | Có thể ước lượng tốc độ giảm của **không gian đo** nếu chênh lệch đủ lớn và đường giảm phù hợp mô hình. Nếu tín hiệu gần nhiễu hoặc khu vực quá mở, giữ kết quả mô tả và dùng dải lưu lượng giả định cho phòng học. |

Độ chính xác tuyệt đối của CO₂ cần thiết bị tham chiếu. Số đo lặp trên bộ mẫu cho biết độ ổn định và mức nhiễu. Điều khiển relay/quạt nhỏ kiểm chứng cơ cấu chấp hành của bộ mẫu. Thí nghiệm suy giảm chỉ dùng cho đoạn có nguồn phát và điều kiện trao đổi khí đủ rõ. [ASHRAE Position Document on Indoor Carbon Dioxide](https://www.ashrae.org/file%20library/about/position%20documents/pd-on-indoor-carbon-dioxide-english.pdf).

Phiếu đo tối thiểu nên có `timestamp`, `session_id`, `room_id`, `co2_ppm`, `temperature_c`, `rh_pct`, `occupied_sensor`, `people_observed`, `fan_command`, `relay_state`, `co2_status` và ghi chú trạng thái cửa/quạt. Tránh ghi tên hoặc định danh cá nhân khi mục tiêu chỉ là số người và thời điểm hiện diện.

### Kiểm tra hiện diện khi quạt quay

1. Cố định vị trí radar và quạt. Để vùng radar trống, tắt quạt và chờ khoảng 30 giây để thời gian giữ trạng thái đã qua.
2. Giữ vùng đo trống và quan sát **Lịch sử hiện diện** trong một phút khi quạt tắt, rồi một phút khi quạt bật. Ghi lại thời điểm thao tác và trạng thái radar. Lặp lại ít nhất hai lượt.
3. Tính tỷ lệ báo nhầm bằng số mẫu radar báo có người chia cho số mẫu hiện diện hợp lệ trong từng điều kiện phòng trống. Ghi riêng các khoảng thiếu bản tin.
4. Lặp phép thử sau mỗi lần đổi hướng hoặc vị trí radar. Kiểm tra thêm một người ngồi yên tại vị trí cần giám sát để đo khả năng giữ trạng thái hiện diện.

## 2. Sinh chuỗi CO₂ có căn cứ

Dùng mô hình cân bằng khối lượng một vùng trộn đều. Mỗi bước `dt = 5 s` có số người `N`, thể tích `V` (m³), nồng độ ngoài trời `Cout` (ppm) và lưu lượng khí ngoài trời `Q` (m³/s). Tốc độ phát CO₂ của một người là `g` (m³/s/người), lấy theo mức hoạt động trong tài liệu và dùng theo dải. Đổi L/s sang m³/s trước khi tính. [NIST Indoor Carbon Dioxide Metric Analysis Tool](https://www.nist.gov/publications/indoor-carbon-dioxide-metric-analysis-tool), [NIST Carbon Dioxide Generation Rates for Building Occupants](https://www.nist.gov/publications/carbon-dioxide-generation-rates-building-occupants).

```text
G = N * g
k = Q / V
Ceq = Cout + 1_000_000 * G / Q
C_next = Ceq + (C - Ceq) * exp(-k * dt)    nếu Q > 0
C_next = C + 1_000_000 * G * dt / V      nếu Q = 0
```

- Dùng kích thước từ phòng mục tiêu nếu đo được. Nếu chưa có, đánh dấu kích thước là giả định. Lấy giờ có người từ thời khóa biểu rồi tạo các biến thể đến sớm, đến muộn, hủy tiết và thay đổi sĩ số.
- Dùng vài mức trao đổi khí để khảo sát độ nhạy. Ví dụ, chọn 0,5 / 2 / 5 lần trao đổi khí mỗi giờ làm **ba kịch bản mô phỏng**. Đổi `Q = ACH * V / 3600`. Trong kịch bản quạt hút/cấp khí ngoài trời, gán hai giá trị `Q` theo trạng thái quạt. Quạt chỉ tuần hoàn khí trong phòng giữ nguyên `Q` trong mô hình một vùng.
- Dùng độ dao động từ phiên đo nền để thêm nhiễu và các đoạn mẫu thiếu đã ghi được. Giữ chuỗi lý tưởng `co2_model` và chuỗi mà thuật toán nhìn thấy `co2_observed`. Gắn `data_origin=synthetic`, `scenario_id`, seed và các tham số mô hình. Dữ liệu đo thật dùng `data_origin=measured`.
- Với nhiệt độ và độ ẩm, có thể phát lại một đoạn số đo thật hoặc tạo các kịch bản thử luồng xử lý có ghi nguồn. Nếu chưa có mô hình nhiệt và ẩm, đánh giá ảnh hưởng thông gió bằng chuỗi CO₂ mô phỏng và báo rõ giả định.

## 3. Báo cáo kết quả

Chạy **theo ngưỡng** và **theo ngưỡng kết hợp thông gió trước** trên cùng tập kịch bản, cùng điều kiện ban đầu, cùng sĩ số, cùng kịch bản trao đổi khí và cùng seed. So sánh CO₂ tại giờ vào lớp, số phút vượt ngưỡng demo và tổng phút quạt bật. Dùng ngày hoặc buổi riêng để kiểm tra độ chính xác dự đoán hiện diện khi đã có nhãn thật. Trong bảng kết quả, ghi độ trễ, lỗi thiết bị và ACK từ thử nghiệm bộ mẫu, còn hiệu quả thông gió của phòng học ghi là kết quả mô phỏng.
