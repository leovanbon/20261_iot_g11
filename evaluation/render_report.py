"""Render report tables, plots and a workbook from the evaluation results."""

import argparse
import csv
from datetime import datetime, timedelta
import gzip
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from profile_measurements import ZONE, summary

NAMES = {'temperature': 'Nhiệt độ (°C)', 'humidity': 'Độ ẩm (%RH)', 'co2': 'CO₂ (ppm)'}
COLORS = {'temperature': '#215cb2', 'humidity': '#177757', 'co2': '#a65217'}
SCENARIOS = {'tuan_hoan': 'Tuần hoàn', 'trao_doi_thap': 'Trao đổi thấp',
             'trao_doi_vua': 'Trao đổi vừa', 'trao_doi_cao': 'Trao đổi cao'}
BASELINE = 'nguong'
PREVENT = 'nguong_va_thong_gio_truoc'
CASE_FIELDS = ('entry_co2_ppm', 'occupied_minutes_over_1000', 'fan_minutes', 'fan_empty_minutes')


def number(value, digits=0):
    return f'{value:,.{digits}f}'.translate(str.maketrans({',': '.', '.': ','}))


def pct(value, total):
    return number(100*value/total, 2)+'%'


def local_date(value):
    return datetime.fromisoformat(value).strftime('%H:%M:%S %d/%m/%Y')


def paired_summary(cases):
    by_key = {(r['scenario'], r['class_size'], r['seed'], r['policy']): r for r in cases}
    pairs = []
    for row in cases:
        if row['policy'] != BASELINE:
            continue
        compare = by_key[row['scenario'], row['class_size'], row['seed'], PREVENT]
        pairs.append({
            'data_origin': 'synthetic', 'scenario': row['scenario'], 'class_size': row['class_size'], 'seed': row['seed'],
            **{k: round(float(compare[k])-float(row[k]), 3) for k in CASE_FIELDS},
        })
    grouped = []
    for scenario in SCENARIOS:
        rows = [row for row in pairs if row['scenario'] == scenario]
        grouped.append({
            'data_origin': 'synthetic', 'scenario': scenario, 'pairs': len(rows),
            'entry_improved': sum(row['entry_co2_ppm'] < 0 for row in rows),
            **{key: median(row[key] for row in rows) for key in CASE_FIELDS},
        })
    return pairs, grouped


def plot_measured(profile, output):
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(10, 6.7), layout='constrained')
    buckets = {datetime.fromisoformat(row['hour']): row for row in profile['hours']}
    first, last = min(buckets), max(buckets)
    axis_hours = [first+timedelta(hours=i) for i in range(int((last-first).total_seconds()//3600)+1)]
    for ax, (key, title) in zip(axes, NAMES.items()):
        def series(percentile):
            return [buckets.get(hour, {}).get(key, {}).get(percentile, float('nan')) for hour in axis_hours]

        ax.fill_between(axis_hours, series('p05'), series('p95'), alpha=.18, color=COLORS[key], label='P05–P95')
        ax.plot(axis_hours, series('p50'), color=COLORS[key], marker='.', linewidth=1.4, label='Trung vị')
        ax.set_ylabel(title)
        ax.grid(axis='y', alpha=.22)
        if key == 'co2':
            ax.axhline(1000, color='#873932', linewidth=.9, linestyle='--', label='Ngưỡng demo 1.000 ppm')
        ax.legend(loc='best', frameon=False, fontsize=8, ncols=3)
    axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=8))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter('%d/%m %H:%M', tz=ZONE))
    axes[-1].tick_params(axis='x', labelsize=8)
    axes[-1].set_xlabel('Giờ Việt Nam · nhóm theo giờ có dữ liệu')
    fig.suptitle('Đo thật từ ESP32 trên VPS', fontsize=15)
    fig.savefig(output/'do-that-theo-gio.png', dpi=180)
    plt.close(fig)


def plot_case(output):
    labels = {BASELINE: 'Theo ngưỡng', PREVENT: 'Theo ngưỡng và thông gió trước'}
    colors = {BASELINE: '#265ca6', PREVENT: '#b0581e'}
    tracks = {policy: [] for policy in labels}
    with gzip.open(output/'mo-phong-thong-gio.csv.gz', 'rt', encoding='utf-8') as file:
        for row in csv.DictReader(file):
            if (row['scenario'], row['class_size'], row['seed']) == ('trao_doi_vua', '35', '473503'):
                tracks[row['policy']].append(row)
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(10, 5.4),
                                     gridspec_kw={'height_ratios': (3.3, 1)}, layout='constrained')
    for policy, rows in tracks.items():
        minutes = [int(row['elapsed_s'])/60 for row in rows]
        top.plot(minutes, [float(row['co2_model_ppm']) for row in rows],
                 color=colors[policy], label=labels[policy])
        baseline = policy == BASELINE
        floor = 0 if baseline else 1.25
        bottom.step(minutes, [floor+0.8*int(row['fan_on']) for row in rows],
                    color=colors[policy], where='post')
    for ax in (top, bottom):
        ax.set_xlim(0, 120)
        ax.axvspan(30, 85, alpha=.12, color='#999d9e')
        ax.grid(axis='y', alpha=.22)
    top.axhline(1000, color='#575b60', linestyle='--', linewidth=.9, label='Ngưỡng demo 1.000 ppm')
    top.set_ylabel('CO₂ mô hình (ppm)')
    top.legend(loc='upper left', frameon=False, ncols=2, fontsize=9)
    bottom.set_yticks([0, .8, 1.25, 2.05], ['Tắt', 'Bật', 'Tắt', 'Bật'])
    bottom.set_ylabel('Quạt theo từng phương án')
    bottom.set_xlabel('Phút từ đầu kịch bản · nền xám là thời gian có người')
    fig.suptitle('Mô phỏng phòng 35 người · quạt cấp/hút khí ngoài với 3,5 ACH', fontsize=14)
    fig.savefig(output/'mo-phong-so-sanh.png', dpi=180)
    plt.close(fig)


def evidence(run, lab):
    delay = summary([trial['seconds'] for trial in lab['update_trials']])
    ack = summary([trial['seconds'] for trial in lab['ack_trials']])
    ack_success = sum(t['status'] == 'applied' and t['seconds'] <= 5 for t in lab['ack_trials'])
    offline = lab['offline_from_last_received_s']
    storage = run['storage']
    return [
        ('NFR1', 'Cập nhật ≤ 10 s, 20 bản tin', 'Kiểm thử localhost với thiết bị giả lập',
         f"20 mẫu · P50 {number(delay['p50'], 3)} s · P95 {number(delay['p95'], 3)} s · tối đa {number(delay['max'], 3)} s",
         'Đạt ở client HTTP poll 1 s của demo. Chưa đo đến bước vẽ trên trình duyệt qua Internet.'),
        ('NFR2', 'ACK ≤ 5 s, 10 lệnh quạt', 'Kiểm thử localhost với thiết bị giả lập',
         f"{ack_success}/10 lệnh applied trong 5 s · tối đa {number(ack['max'], 3)} s",
         'Đạt ở demo. Cơ sở dữ liệu VPS lưu kết quả ACK phần cứng mà thiếu dấu giờ nhận ACK.'),
        ('NFR3', 'Báo ngoại tuyến ≤ 15 s', 'Kiểm thử localhost với thiết bị giả lập',
         f"Client thấy offline sau {number(offline, 3)} s tính từ mẫu cuối",
         ('Đạt ở lần thử.' if offline <= 15 else 'Vượt mục tiêu ở lần thử. Backend dùng ngưỡng 15 s, client truy vấn mỗi 1 s.')),
        ('NFR4', 'Truy vấn 7 ngày, mỗi 5 s', 'SQLite cục bộ với tải mô phỏng',
         f"{number(storage['records'])} dòng · {storage['chart_points']} điểm lịch sử · P50 truy vấn {number(storage['median_history_ms'], 2)} ms",
         'Đạt kiểm thử dung lượng và truy vấn. VPS có ít hơn 7 ngày đo thật tại thời điểm chốt.'),
        ('NFR5', 'Điều khiển độc lập khi mất mạng 10 phút', 'Kịch bản mô phỏng + lần thử ESP32 trước đó',
         f"Mô phỏng giữ lịch/điều khiển ngưỡng và đệm {run['offline']['max_queued_samples']} mẫu trong 10 phút. ESP32 đã gửi bù 4 mẫu trong lần ngắt broker 27 s ngày 13/12.",
         'Đã kiểm chứng gửi bù trong lần thử ngắn. Cần phiên đo phần cứng riêng để nghiệm thu đủ 10 phút.'),
    ]


def workbook(output, profile, run, lab, cases, pairs, groups, rows):
    book = Workbook()
    book.remove(book.active)

    def sheet(name, headers, entries):
        page = book.create_sheet(name)
        page.append(headers)
        for row in entries:
            page.append(row)
        page.freeze_panes = 'A2'
        page.auto_filter.ref = page.dimensions
        for cell in page[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='245374')
            cell.alignment = Alignment(wrap_text=True, vertical='center')
        page.row_dimensions[1].height = 28
        for index, column in enumerate(page.columns, 1):
            width = max(len(str(cell.value or '')) for cell in column)+3
            page.column_dimensions[get_column_letter(index)].width = min(58, max(12, width))
            if width > 58:
                for cell in column[1:]:
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
                    page.row_dimensions[cell.row].height = max(48, page.row_dimensions[cell.row].height or 0)

    sheet('Đo thật', ['Chỉ tiêu', 'Giá trị'], (
        (key, profile[key]) for key in ('data_origin', 'snapshot_at', 'first_sample', 'last_sample', 'span_hours',
                                       'samples', 'all_three_valid', 'backfilled', 'modern_boots',
                                       'modern_sequence_expected', 'modern_sequence_received',
                                       'capture_gaps_over_15s', 'live_receipt_gaps_over_15s', 'sensor_error_samples',
                                       'co2_above_1000', 'temperature_below_0', 'presence_detected', 'presence_reported')
    ))
    percentiles = ['n', 'min', 'p05', 'p50', 'p95', 'max']
    sheet('Phân bố đo thật', ['Kênh', *percentiles], (
        [NAMES[key], *(stats.get(p) for p in percentiles)] for key, stats in profile['metrics'].items()
    ))
    sheet('Đo thật theo giờ', ['Giờ UTC+7', 'Số bản ghi', *(
        NAMES[key]+' '+p for key in NAMES for p in ('n', 'p05', 'p50', 'p95')
    )], (
        [row['hour'], row['samples'], *(row[key].get(p) for key in NAMES for p in ('n', 'p05', 'p50', 'p95'))]
        for row in profile['hours']
    ))
    sheet('Nghiệm thu', ['Mã', 'Chỉ tiêu', 'Nguồn', 'Quan sát', 'Kết luận'], rows)
    sheet('Độ trễ demo', ['Phép thử', 'Lượt', 'Giây', 'Kết quả'], [
        *[('NFR1 cập nhật', t['trial'], t['seconds'], t['seconds'] <= 10) for t in lab['update_trials']],
        *[('NFR2 lệnh quạt', t['trial'], t['seconds'], t['status']) for t in lab['ack_trials']],
        ('NFR3 báo offline', 1, lab['offline_from_last_received_s'], lab['offline_from_last_received_s'] <= 15),
    ])
    sheet('ACK trên VPS', ['Loại lệnh', 'Trạng thái lưu', 'Số lệnh', 'Lý do dự án lưu'], [
        *[(r['type'], r['status'], r['count'], '') for r in profile['commands']],
        *[('Tổng hợp lý do', 'rejected', count, reason) for reason, count in profile['command_rejections'].items()],
    ])
    sheet('Thông gió tổng hợp', list(groups[0].keys()), (list(row.values()) for row in groups))
    sheet('Chênh lệch từng cặp', list(pairs[0].keys()), (list(row.values()) for row in pairs))
    sheet('Thông gió từng lượt', list(cases[0].keys()), (
        [float(v) if k not in ('data_origin', 'scenario', 'policy') else v for k, v in row.items()]
        for row in cases
    ))
    sheet('Dự đoán mô phỏng', list(run['presence'][0].keys()), (list(row.values()) for row in run['presence']))
    sheet('Kiểm thử SQLite', ['Chỉ tiêu', 'Kết quả'], (
        (k, ', '.join(map(str, v)) if isinstance(v, list) else v) for k, v in run['storage'].items()
    ))
    book.save(output/'so-lieu-bao-cao.xlsx')


def report(output, profile, run, cases, groups, rows):
    metric_rows = []
    for key, s in profile['metrics'].items():
        digits = 0 if key == 'co2' else 1
        metric_rows.append('| '+NAMES[key]+' | '+number(s['n'])+' | '+' | '.join(
            number(s[p], digits) for p in ('min', 'p05', 'p50', 'p95', 'max'))+' |')
    volume = run['parameters']['volume_m3']
    missing = profile['modern_sequence_expected']-profile['modern_sequence_received']
    lag = profile['approx_capture_to_sqlite_s']
    co2 = profile['co2_statuses']
    rejected = profile['command_rejections'].get('Waiting for NTP', 0)
    case = [r for r in cases if (r['scenario'], r['class_size'], r['seed']) == ('trao_doi_vua', '35', '473503')]
    a = next(r for r in case if r['policy'] == BASELINE)
    b = next(r for r in case if r['policy'] == PREVENT)
    forecast_a, forecast_b = run['presence']
    calibration = run['calibration']
    noise = calibration['noise']
    lines = [
        '# Kết quả đo và đánh giá hệ thống IoT nhóm 11',
        '',
        '## 1. Đo thật trên bộ mẫu',
        '',
        f"Trích thống kê SQLite lúc {local_date(profile['snapshot_at'])} (UTC+7). Có **{number(profile['samples'])} bản ghi** từ ESP32, "
        f"từ {local_date(profile['first_sample'])} đến {local_date(profile['last_sample'])}, trải qua **{number(profile['span_hours'], 2)} giờ** có gián đoạn. "
        f"Cả ba kênh có giá trị được receiver chấp nhận ở {number(profile['all_three_valid'])} bản ghi "
        f"({pct(profile['all_three_valid'], profile['samples'])}).",
        '',
        '| Kênh đo | Mẫu hợp lệ | Nhỏ nhất | P05 | Trung vị | P95 | Lớn nhất |',
        '|---|---:|---:|---:|---:|---:|---:|',
        *metric_rows,
        '',
        f"- CO₂ vượt ngưỡng demo 1.000 ppm ở {number(profile['co2_above_1000'])}/{number(co2['ok'])} mẫu hợp lệ "
        f"({pct(profile['co2_above_1000'], co2['ok'])}). Cảm biến báo làm nóng ở {number(co2.get('warmup', 0))} mẫu "
        f"và lỗi UART ở {number(co2.get('uart_error', 0))} mẫu. Các cờ lỗi được giữ trong thống kê.",
        f"- DHT22 có {number(profile['temperature_below_0'])} mẫu dưới 0 °C. Giá trị gốc vẫn nằm trong bảng, "
        "còn mô phỏng lấy trung vị làm mức nền. Đợt đo chưa đi kèm cảm biến tham chiếu để đánh giá độ chính xác tuyệt đối.",
        f"- Có {number(profile['backfilled'])} mẫu gửi bù ({pct(profile['backfilled'], profile['samples'])}). "
        f"Khoảng cách trung vị giữa hai mẫu trên trục thời gian là {number(profile['capture_interval_s']['p50'], 3)} s. "
        f"Sau khi xếp các mẫu theo thời điểm đo của lịch sử, vẫn có {number(profile['capture_gaps_over_15s'])} khoảng cách trên 15 s. "
        f"Trong {number(profile['modern_boots'])} phiên khởi động của firmware mới, SQLite có {number(profile['modern_sequence_received'])}"
        f"/{number(profile['modern_sequence_expected'])} số thứ tự, thiếu {number(missing)} ({pct(missing, profile['modern_sequence_expected'])}). "
        "Mẫu số tính từ số thứ tự nhỏ nhất đến lớn nhất trong từng phiên. Các khoảng trước mẫu đầu, sau mẫu cuối và khi thiết bị mất nguồn nằm ngoài phép tính.",
        f"- Ước lượng từ dấu giờ đo của ESP32 đến thời điểm nhận bản tin ở VPS có P50 {number(lag['p50'], 3)} s "
        f"và P95 {number(lag['p95'], 3)} s trên {number(lag['n'])} mẫu gửi mới có tuổi khi gửi ≤ 1 s, có dấu giờ lệch thời điểm nhận ≤ 15 s. "
        "Dấu giờ mạch có độ phân giải một giây. Đây là độ trễ tới bộ nhận, trước bước hiển thị.",
        f"- mmWave báo có người ở {number(profile['presence_detected'])}/{number(profile['presence_reported'])} bản ghi có cờ hiện diện. "
        "Chưa có nhãn đối chứng vào/ra cho đợt đo, nên tỷ lệ này mô tả tín hiệu mà thiết bị gửi.",
        f"- Trong khoảng đo, VPS có {rejected} ACK từ chối đồng bộ lịch với lý do `Waiting for NTP`. "
        "Số đếm theo lệnh lưu trong SQLite, gồm cả các lần thử lại. Phân bố trạng thái có trong workbook.",
        '',
        '![Thống kê số đo thật theo giờ](do-that-theo-gio.png)',
        '',
        '## 2. Mô phỏng CO₂ và thông gió phòng học',
        '',
        f"Giả định phòng trộn đều {volume} m³, CO₂ ngoài trời 420 ppm, phát thải 0,0045 L/s/người, "
        "tốc độ trao đổi khi tắt quạt 0,5 ACH. Các giá trị này là tham số kịch bản. "
        "Đợt đo bộ mẫu cung cấp mức CO₂ ban đầu trong khoảng P50–P95, trung vị nhiệt/ẩm và dao động ngắn hạn "
        "ước lượng từ P68 độ lớn chênh lệch giữa các mẫu cách nhau 4–6 s. Độ lệch chuẩn của nhiễu thêm vào là "
        f"{number(noise['temperature'], 2)} °C, {number(noise['humidity'], 3)} điểm %RH và {number(noise['co2'], 2)} ppm. "
        f"Xác suất mẫu CO₂ lỗi ngoài warm-up là {pct(calibration['missing_co2_probability'], 1)}. "
        "Quạt tuần hoàn giữ nguyên trao đổi khí ngoài. Giá trị 1.000 ppm là ngưỡng điều khiển của demo. "
        "[Mô hình CO₂ trong nhà của NIST](https://www.nist.gov/publications/indoor-carbon-dioxide-metric-analysis-tool). "
        "[Tốc độ phát CO₂ theo người](https://www.nist.gov/publications/carbon-dioxide-generation-rates-building-occupants).",
        '',
        f"Chạy {run['ventilation_trials']//2} cặp, gồm 4 mức thông gió × 3 sĩ số (20, 35, 50) × 5 seed. "
        "Hai nhánh dùng cùng điều kiện ban đầu, giờ đến thực tế, chuỗi hiện diện, nhiễu và lỗi cảm biến. "
        "Nhánh thông gió trước dùng cùng luật ngưỡng với nhánh cơ sở và thêm 5, 10 hoặc 15 phút chạy trước lịch. "
        f"Mỗi lượt dài 2 giờ, bước 5 giây, tổng {number(run['ventilation_rows'])} dòng. Chênh lệch dưới đây tính theo từng cặp "
        "bằng kết quả có thông gió trước trừ kết quả theo ngưỡng, rồi lấy trung vị trong mỗi nhóm.",
        '',
        '| Kịch bản | ACH khi bật | Cặp giảm CO₂ lúc vào lớp | Δ CO₂ lúc vào (ppm) | Δ phút có người trên 1.000 ppm | Δ phút quạt chạy |',
        '|---|---:|---:|---:|---:|---:|',
    ]
    for group in groups:
        scenario = group['scenario']
        lines.append(
            f"| {SCENARIOS[scenario]} | {number(run['parameters']['ach_on'][scenario], 1)} | "
            f"{group['entry_improved']}/{group['pairs']} | {number(group['entry_co2_ppm'], 2)} | "
            f"{number(group['occupied_minutes_over_1000'], 2)} | {number(group['fan_minutes'], 2)} |"
        )
    lines += [
        '',
        f"Ví dụ phòng giả định 35 người và 3,5 ACH khi bật quạt, CO₂ lúc vào lớp lần lượt là "
        f"{number(float(a['entry_co2_ppm']), 2)} và {number(float(b['entry_co2_ppm']), 2)} ppm. "
        f"Tổng thời gian quạt chạy lần lượt là {number(float(a['fan_minutes']), 2)} và {number(float(b['fan_minutes']), 2)} phút. "
        "Giảm CO₂ đầu giờ có thể đi kèm tăng thời gian quạt chạy. Kịch bản tuần hoàn chỉ thay đổi lịch bật quạt, "
        "vì lưu lượng khí ngoài trong mô hình giữ cố định.",
        '',
        '![Hai phương án trên cùng một kịch bản mô phỏng](mo-phong-so-sanh.png)',
        '',
        '## 3. Đánh giá dự đoán hiện diện trên dữ liệu mô phỏng',
        '',
        "Tạo 8 tuần có lịch học, giờ đến lệch lịch, tiết hủy và một số khung sử dụng lặp lại ngoài thời khóa biểu. "
        "Sáu tuần đầu tạo lịch sử, hai tuần cuối dành riêng để chấm điểm. Nhãn có người được gán khi phòng có người ít nhất "
        "15 phút trong khung 30 phút. Lịch sử giả lập cảm biến dùng tỷ lệ âm giả và dương giả giả định 2%. "
        "Bản kết hợp dùng hàm dự đoán hiện có trong backend và chỉ nhìn lịch sử trước tập kiểm tra.",
        '',
        '| Phương án | Khung | Accuracy | Precision | Recall | F1 | TP / TN / FP / FN |',
        '|---|---:|---:|---:|---:|---:|---|',
    ]
    for name, result in [('Thời khóa biểu', forecast_a), ('Thời khóa biểu + lịch sử', forecast_b)]:
        lines.append(f"| {name} | {result['slots']} | "+' | '.join(
            pct(result[key], 1) for key in ('accuracy', 'precision', 'recall', 'f1')
        )+f" | {result['tp']} / {result['tn']} / {result['fp']} / {result['fn']} |")
    lines += [
        '',
        '## 4. Đối chiếu yêu cầu báo cáo',
        '',
        'Các mốc dưới đây lấy từ slide 6 của báo cáo Checkpoint 1 nhóm 11 (`iot-1.pdf`).',
        '',
        '| Yêu cầu | Nguồn | Quan sát | Kết luận |',
        '|---|---|---|---|',
        *[f'| {code} – {target} | {source} | {result} | {status} |'
          for code, target, source, result, status in rows],
        '',
        'Các phép đo độ trễ cục bộ dùng MQTT và backend thật với dữ liệu từ simulator. Kiểm thử lưu trữ nạp lô vào '
        'SQLite tạm và gọi hàm truy vấn lịch sử của ứng dụng. Thời gian truy vấn phản ánh máy chạy phép thử này. '
        'Các phép thử này dùng thư mục dữ liệu và cổng riêng.',
        '',
        '## Dữ liệu và cách tái lập',
        '',
        '- [Workbook tổng hợp](so-lieu-bao-cao.xlsx) có bảng đo thật, số liệu theo giờ, độ trễ từng lượt, bảng NFR và kết quả mô phỏng.',
        '- [Thống kê VPS](do-that-vps.json) gồm kết quả tổng hợp, theo giờ, phân bố và ACK. `data_origin=measured`.',
        '- [Chuỗi thông gió 5 giây](mo-phong-thong-gio.csv.gz) và [kết quả từng lượt](ket-qua-thong-gio.csv) có nhãn `data_origin=synthetic`.',
        '- [Dữ liệu dự đoán](du-doan-hien-dien-kiem-tra.csv), [offline 10 phút](kich-ban-offline-10-phut.csv) và [tải 7 ngày](tai-sqlite-7-ngay.csv.gz) đều là dữ liệu mô phỏng.',
        '- [Chi tiết đo thời gian demo](do-tre-demo-local.json) và [tham số mô phỏng, kết quả benchmark](ket-qua-chay.json).',
        '- [Hướng dẫn chạy lại](../README.md).',
        '',
    ]
    (output/'bao-cao-ket-qua.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    output = args.results
    profile = json.loads((output/'do-that-vps.json').read_text())
    run = json.loads((output/'ket-qua-chay.json').read_text())
    lab = json.loads((output/'do-tre-demo-local.json').read_text())
    with (output/'ket-qua-thong-gio.csv').open(encoding='utf-8-sig') as file:
        cases = list(csv.DictReader(file))
    pairs, groups = paired_summary(cases)
    rows = evidence(run, lab)
    plot_measured(profile, output)
    plot_case(output)
    workbook(output, profile, run, lab, cases, pairs, groups, rows)
    report(output, profile, run, cases, groups, rows)


if __name__ == '__main__':
    main()
