# Mã nguồn cho phần 2 và 3

[Quay lại dàn ý 28 slide](Slide_Outline.md)

Chọn một đoạn ngắn cho mỗi slide. Dành khoảng 60% diện tích cho sơ đồ, dùng phông chữ đơn cách 18–22 pt, tô sáng 1–3 dòng và ghi tên hàm, đường dẫn ở chân trang. Các đoạn dưới trích nguyên dòng từ mã nguồn, có thể chỉ là một phần của hàm. Khi mã thay đổi, tìm lại theo tên hàm trước khi chụp.

Nếu chỉ đủ thời gian giải thích năm đoạn, chọn [saveSchedule](#s15), [control::update](#s13), [lead_seconds](#s14), [pollCommand](#s17) và [flushSamples](#s18).

<a id="s05"></a>
## 05 · Kiến trúc IoT bốn lớp

Chỉ ghi tên mô-đun ngay trên sơ đồ. Theo luồng số đo từ [sensor_console.ino](../firmware/sensor_console/sensor_console.ino) qua [telemetry.h](../firmware/sensor_console/telemetry.h), [receiver.py](../backend/receiver.py) và [storage.py](../backend/storage.py). [server.py](../backend/server.py) phục vụ [app.js](../web/app.js). [scheduler.py](../backend/scheduler.py) gửi lịch để [control.h](../firmware/sensor_console/control.h) thực thi.

<a id="s06"></a>
## 06 · Lựa chọn phần cứng và cảm biến

Đặt cạnh bảng linh kiện. [Thời gian làm nóng](../firmware/sensor_console/sensor_console.ino#L15) là 180.000 ms. [Phân loại lỗi](../firmware/sensor_console/sensor_console.ino#L175) giúp phân biệt số đo chưa sẵn sàng, lỗi UART và giá trị ngoài dải.

<a id="s07"></a>
## 07 · Sơ đồ đấu nối và thiết bị thực tế

Ưu tiên ảnh và bảng chân. G11_PRESENCE_PIN mặc định 33 và rơ-le mặc định kích mức thấp. Mạch đã lắp dùng GPIO32 và kích mức cao. Chỉ chiếu các định nghĩa công khai.

**Tùy chọn** · [firmware/sensor_console/sensor_console.ino · L8–12](../firmware/sensor_console/sensor_console.ino#L8)

```cpp
constexpr int DHT_PIN = 27;
constexpr int CO2_RX_PIN = 16;
constexpr int CO2_TX_PIN = 17;
constexpr int PRESENCE_PIN = G11_PRESENCE_PIN;
constexpr int OCCUPANCY_LED_PIN = 23;
```

**Dự phòng** · [firmware/sensor_console/control.h · L12–15](../firmware/sensor_console/control.h#L12)

```cpp
constexpr int RELAY_PIN = 26;
constexpr int ALARM_PIN = 25;
constexpr int RELAY_ON = G11_RELAY_ACTIVE_HIGH ? HIGH : LOW;
constexpr int RELAY_OFF = G11_RELAY_ACTIVE_HIGH ? LOW : HIGH;
```

<a id="s08"></a>
## 08 · Thiết kế truyền thông

Đặt cạnh sơ đồ publish/subscribe. Đổi mã phòng sẽ đổi cả ba chủ đề MQTT. Xem thêm [đăng ký nhận lệnh QoS 1](../firmware/sensor_console/telemetry.h#L90).

**Chiếu** · [firmware/sensor_console/telemetry.h · L32–34](../firmware/sensor_console/telemetry.h#L32)

```cpp
constexpr char TELEMETRY_TOPIC[] = "g11/" G11_ROOM_ID "/telemetry";
constexpr char COMMAND_TOPIC[] = "g11/" G11_ROOM_ID "/command";
constexpr char ACK_TOPIC[] = "g11/" G11_ROOM_ID "/ack";
```

**Dự phòng · chứng chỉ CA, duy trì kết nối và kết nối lại** · [firmware/sensor_console/telemetry.h · L153–159](../firmware/sensor_console/telemetry.h#L153)

```cpp
#ifdef G11_MQTT_CA_CERT
  config.broker.verification.certificate = G11_MQTT_CA_CERT;
#endif
  config.session.keepalive = 30;
  config.network.reconnect_timeout_ms = 4000;
  config.network.timeout_ms = 7000;
  config.outbox.limit = 8192;
```

<a id="s09"></a>
## 09 · Thiết kế phần mềm và phân chia xử lý giữa ESP32 và máy chủ

Dùng bảng này để chú thích sơ đồ thành phần. Khi chiếu, chỉ cần lần theo một luồng từ giao diện đến thiết bị.

| Khối trên sơ đồ | Mã nguồn | Trách nhiệm |
|---|---|---|
| Web dashboard | [app.js](../web/app.js) | Hiển thị trạng thái và nhận thao tác |
| REST API | [server.py](../backend/server.py#L12) | Tiếp nhận yêu cầu và phối hợp các mô-đun |
| Access control | [access.py](../backend/access.py#L40) | Kiểm tra phạm vi tòa nhà hoặc phòng |
| Planning engine | [planning.py](../backend/planning.py#L47) | Tính thời gian bật trước và gộp khung giờ |
| Scheduler | [scheduler.py](../backend/scheduler.py#L11) | Đối chiếu phiên bản, đồng bộ lịch |
| Command manager | [commands.py](../backend/commands.py#L11) | Tạo, lưu và gửi lệnh |
| MQTT receiver | [receiver.py](../backend/receiver.py#L79) | Kiểm tra số đo và ACK |
| Room storage | [storage.py](../backend/storage.py#L41) | Mở tệp theo phòng, ghi mẫu và truy vấn |
| Sensor loop | [sensor_console.ino](../firmware/sensor_console/sensor_console.ino#L118) | Đọc radar và cảm biến môi trường |
| MQTT client | [telemetry.h](../firmware/sensor_console/telemetry.h#L272) | Nhận lệnh, gửi ACK và số đo |
| Fan controller | [control.h](../firmware/sensor_console/control.h#L111) | Chọn chế độ và điều khiển rơ-le |

<a id="s10"></a>
## 10 · Lưu trữ và quản lý dữ liệu IoT

| Dữ liệu | Định nghĩa | Truy vấn tiêu biểu |
|---|---|---|
| Số đo và lệnh | [storage.py](../backend/storage.py#L14) | [Lấy mẫu trực tiếp mới nhất](../backend/storage.py#L33) theo nguồn, thiết bị và thời điểm nhận |
| Thời điểm đo | [storage.py](../backend/storage.py#L53) | [Truy vấn lịch sử](../backend/storage.py#L97) dùng thời điểm đo cho mẫu gửi bù |
| Thời khóa biểu và lịch quạt | [planning.py](../backend/planning.py#L7) | [Ghép ca học với ngoại lệ và thời gian bật trước](../backend/planning.py#L58) |
| Lệnh đồng bộ lịch | [commands.py](../backend/commands.py#L18) | [Đối chiếu trạng thái lệnh](../backend/commands.py#L40) qua mã lệnh |
| Tài khoản và phiên | [access.py](../backend/access.py#L101) | Truy vấn phiên theo người dùng và thời hạn |

**Chiếu nếu cần giải thích chỉ mục thời gian** · [storage.py](../backend/storage.py#L55)

```sql
CREATE INDEX IF NOT EXISTS readings_observed_time
                    ON readings(coalesce(observed, received))
```

Chỉ mục chống trùng được minh họa riêng ở [slide 16](#s16).

<a id="s11"></a>
## 11 · Lập trình ESP32 và thu thập dữ liệu

Dùng hai đoạn liên tiếp trên hình, ngăn bằng dấu lược bỏ. Các dòng 124–132 ở giữa xử lý hiện diện và LED. Đọc radar, cập nhật điều khiển và xử lý MQTT trước khi kiểm tra chu kỳ 5 giây.

**Chiếu** · [firmware/sensor_console/sensor_console.ino · L118–123](../firmware/sensor_console/sensor_console.ino#L118)

```cpp
void loop() {
  const unsigned long now = millis();
  const bool detected = digitalRead(PRESENCE_PIN) == HIGH;
  control::observeRadar(detected, now);
  control::update();
  telemetry::poll();
```

**Chiếu** · [firmware/sensor_console/sensor_console.ino · L133–138](../firmware/sensor_console/sensor_console.ino#L133)

```cpp
  if (now - lastSampleAt < SAMPLE_INTERVAL_MS) {  // 5 secs
    delay(1);
    return;
  }
  lastSampleAt = now;
  const float humidity = dht.readHumidity();
```

<a id="s12"></a>
## 12 · Phát hiện hiện diện bằng radar LD2420

[Đọc tín hiệu radar và cập nhật LED](../firmware/sensor_console/sensor_console.ino#L118) dùng thời gian giữ ngắn. [Bộ điều khiển](../firmware/sensor_console/control.h#L59) theo dõi tín hiệu thô để chọn ngưỡng nhiệt độ.

**Dự phòng · thời gian vắng tính từ radar thô** · [firmware/sensor_console/control.h · L113–115](../firmware/sensor_console/control.h#L113)

```cpp
  const uint32_t elapsed = uint32_t(millis()) - lastDetectionMs;
  const uint32_t timeout = config.vacancySeconds * 1000U;
  vacant = !radarHigh && elapsed >= timeout;
```

<a id="s13"></a>
## 13 · Điều khiển quạt tự động và ngưỡng trễ

Tô sáng biểu thức chọn chế độ. Chế độ thủ công ưu tiên giá trị người dùng chọn. Chế độ tự động bật quạt khi một trong ba đầu vào yêu cầu. [Vòng duyệt lịch](../firmware/sensor_console/control.h#L130) dùng khoảng từ start đến trước end.

**Chiếu** · [firmware/sensor_console/control.h · L137–139](../firmware/sensor_console/control.h#L137)

```cpp
  fan = manualMode ? manualFan : thermalDemand || co2Demand || scheduled;
  digitalWrite(RELAY_PIN, fan ? RELAY_ON : RELAY_OFF);
  digitalWrite(ALARM_PIN, alarm || sensorError ? HIGH : LOW);
```

**Dự phòng · hai trạng thái trễ độc lập** · [firmware/sensor_console/control.h · L117–124](../firmware/sensor_console/control.h#L117)

```cpp
  if (isfinite(temperature)) {
    if (temperature > (vacant ? config.vacantOn : config.tempOn)) thermalDemand = true;
    else if (temperature < (vacant ? config.vacantOff : config.tempOff)) thermalDemand = false;
  }
  if (co2 >= 0) {
    if (co2 > config.co2On) co2Demand = true;
    else if (co2 < config.co2Off) co2Demand = false;
  }
```

<a id="s14"></a>
## 14 · Thông gió chủ động trước giờ học

Đọc điều kiện từ trên xuống. Hàm trả về giây. [predictions](../backend/planning.py#L58) lấy thời khóa biểu 24 giờ tới, [fan_windows](../backend/planning.py#L99) gộp các khoảng chồng nhau rồi giới hạn số khung.

**Chiếu** · [backend/planning.py · L47–56](../backend/planning.py#L47)

```python
def lead_seconds(reading):
    config = reading.get('config') or DEFAULTS
    temp, co2 = reading.get('temperature'), reading.get('co2')
    if ((temp is not None and temp > config['temp_on']) or
            (co2 is not None and co2 > config['co2_on'])):
        return 15 * 60
    if ((temp is not None and temp > config['temp_off']) or
            (co2 is not None and co2 > config['co2_off'])):
        return 10 * 60
    return 5 * 60
```

<a id="s15"></a>
## 15 · Đồng bộ lịch xuống ESP32

Tô sáng nvs.putBytes. Thiết bị bỏ qua thao tác ghi nếu trùng phiên bản lịch. [Bộ lập lịch](../backend/scheduler.py#L24) đối chiếu ACK và phiên bản báo về trước khi tạo lệnh tiếp theo.

**Chiếu** · [firmware/sensor_console/control.h · L149–154](../firmware/sensor_console/control.h#L149)

```cpp
inline bool saveSchedule(const Schedule &value) {
  if (value.revision == schedule.revision) return true;
  if (!storageReady || nvs.putBytes("schedule", &value, sizeof(value)) != sizeof(value)) return false;
  schedule = value;
  return true;
}
```

**Dự phòng · phía máy chủ** · [backend/scheduler.py · L39–41](../backend/scheduler.py#L39)

```python
        version = max(int(now*1000), observed+1, last['value']['revision']+1 if last else 1)
        cmd = queue_command(db, room, 'schedule', {'revision': version, 'windows': windows}, now)
    deliver(store, room, cmd)
```

Đối chiếu [nội dung ACK](../firmware/sensor_console/telemetry.h#L284) với [phiên bản trong telemetry](../firmware/sensor_console/telemetry.h#L328).

<a id="s16"></a>
## 16 · Truyền nhận dữ liệu và chống trùng

Tô sáng cặp source và sample_id. Chỉ mục áp dụng cho mẫu có ID trong CSDL phòng. [Receiver](../backend/receiver.py#L79) kiểm tra nguồn và thiết bị trước khi lưu. [Retention](../backend/storage.py#L79) dùng thời điểm quan sát nếu có.

**Chiếu** · [backend/storage.py · L21–23](../backend/storage.py#L21)

```python
CREATE UNIQUE INDEX IF NOT EXISTS reading_sample ON readings(
    json_extract(payload, '$.source'), json_extract(payload, '$.sample_id')
) WHERE json_extract(payload, '$.sample_id') IS NOT NULL;
```

**Chiếu kèm nếu đủ chỗ** · [backend/storage.py · L71–75](../backend/storage.py#L71)

```python
            inserted = db.execute("""
                INSERT INTO readings(received,payload,observed) VALUES(?,?,?) ON CONFLICT DO NOTHING
                """, (received, encode(payload), observed)).rowcount
            if not inserted:
                return False
```

<a id="s17"></a>
## 17 · Điều khiển từ xa và xác nhận lệnh

Đặt đoạn pollCommand cạnh nhánh nhận lệnh. [Backend](../backend/commands.py#L8) cấp hạn 5 giây. [apply](../firmware/sensor_console/telemetry.h#L241) kiểm tra giờ, hạn và chế độ. Cận now + 15 kiểm tra timestamp quá xa trong tương lai. Lệnh sai đích bị bỏ qua. [Các dòng 284–287](../firmware/sensor_console/telemetry.h#L284) tạo và gửi ACK theo reason.

**Chiếu** · [firmware/sensor_console/telemetry.h · L276–282](../firmware/sensor_console/telemetry.h#L276)

```cpp
  const auto id = cJSON_GetObjectItemCaseSensitive(command, "id");
  const auto target = cJSON_GetObjectItemCaseSensitive(command, "target");
  if (cJSON_IsString(id) && strlen(id->valuestring) == 32 &&
      strspn(id->valuestring, "0123456789abcdef") == 32 &&
      cJSON_IsString(target) && strcmp(target->valuestring, DEVICE_ID) == 0) {
    const char *reason = apply(command);
    control::update();
```

**Dự phòng · tạo lệnh** · [backend/commands.py · L11–13](../backend/commands.py#L11)

```python
def queue_command(db, room, kind, value, now, actor=None):
    cmd = {'id': uuid.uuid4().hex, 'type': kind, 'value': value,
           'expires_at': now+ACK_SECONDS, 'target': room.device_id}
```

**Dự phòng · kiểm tra đồng hồ** · [firmware/sensor_console/telemetry.h · L241–247](../firmware/sensor_console/telemetry.h#L241)

```cpp
inline const char *apply(const cJSON *command) {
  const int64_t now = control::clockTime();
  double expires;
  if (!now) return "Waiting for NTP";
  if (!number(cJSON_GetObjectItemCaseSensitive(command, "expires_at"), now, now + 15, expires)) {
    return "Command expired or clock out of sync";
  }
```

<a id="s18"></a>
## 18 · Xử lý mất mạng và phục hồi dữ liệu

Tô sáng phép chọn newest hoặc firstSample. [Dung lượng](../firmware/sensor_console/telemetry.h#L26) là 1.024 mẫu. [observation_time](../backend/receiver.py#L56) xác định thời điểm đo. Điều kiện observed IS NULL trong latest loại mẫu gửi bù khỏi trạng thái trực tiếp.

**Chiếu** · [firmware/sensor_console/telemetry.h · L354–362](../firmware/sensor_console/telemetry.h#L354)

```cpp
  if (!hasIP || !connected || now < retryAtMs) return;
  if (!pendingActive && queuedSamples) {
    const size_t newest = (firstSample + queuedSamples - 1) % SAMPLE_CAPACITY;
    const bool fresh = (preferFresh.exchange(false) || now - lastFreshMs >= FRESH_PUBLISH_INTERVAL_MS)
                       && now - samples[newest].capturedMs < FRESH_SAMPLE_MS;
    pending = samples[fresh ? newest : firstSample];
    if (!fresh) firstSample = (firstSample + 1) % SAMPLE_CAPACITY;
    --queuedSamples;
    pendingActive = true;
```

**Dự phòng · truy vấn trạng thái** · [backend/storage.py · L33–38](../backend/storage.py#L33)

```python
def latest(db, room):
    row = db.execute("""
        SELECT received,payload FROM readings WHERE json_extract(payload, '$.source')=?
        AND json_extract(payload, '$.device_id')=? AND observed IS NULL
        ORDER BY received DESC, id DESC LIMIT 1
        """, (room.source, room.device_id)).fetchone()
```

<a id="s19"></a>
## 19 · Triển khai trên VPS và bảo mật

Chỉ vào [điểm kiểm tra quyền ở API](../backend/server.py#L76). Quản lý được phân quyền theo tòa nhà, giảng viên theo phòng. Xem thêm [phiên](../backend/access.py#L91), [Mosquitto](../deploy/ubuntu/mqtt-local.conf), [cấp cấu hình](../deploy/ubuntu/provision.py) và [cài đặt](../deploy/ubuntu/install.sh).

**Chiếu** · [backend/access.py · L40–41](../backend/access.py#L40)

```python
    def can_access(self, room):
        return (room.building if self.role == 'manager' else room.id) in self.scope
```

**Dự phòng · scrypt** · [backend/access.py · L43–44](../backend/access.py#L43)

```python
def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32).hex()
```

**Dự phòng · chuyển tiếp WebSocket** · [deploy/ubuntu/nginx-https.conf · L28–35](../deploy/ubuntu/nginx-https.conf#L28)

```nginx
    location = /mqtt {
        proxy_pass http://127.0.0.1:18885;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 180s;
    }
```

**Dự phòng · tải firmware có token** · [backend/firmware.py · L14–22](../backend/firmware.py#L14)

```python
    if (not re.fullmatch(r'Bearer [a-f0-9]{64}', auth)
            or not re.fullmatch(r'[0-9]{1,10}', version)
            or not any(r.source == 'hardware' and r.device_id == device for r in rooms.values())):
        return handler.reply({'error': 'Unavailable'}, 404)
    expected = (directory/f'{device}.sha256').read_bytes().strip()
    actual = hashlib.sha256(auth[7:].encode()).hexdigest().encode()
    if not hmac.compare_digest(expected, actual):
        return handler.reply({'error': 'Unavailable'}, 404)
```

**Dự phòng · ký gói OTA** · [firmware/ota.py · L47–53](../firmware/ota.py#L47)

```python
def package(key, marker, device, version, image):
    if not image.startswith(b'\xe9') or len(image) > SLOT_SIZE or marker.encode()+b'\0' not in image:
        raise ValueError('Wrong target, build, key, token or partition size')
    header = HEADER.pack(version, device.encode(), hashlib.sha256(image).digest())
    signature = key.sign(header, ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(signature)
    return header + r.to_bytes(32, 'big') + s.to_bytes(32, 'big') + image
```
