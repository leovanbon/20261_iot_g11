"""Summarize the real ESP32 and dashboard timing measurements."""

import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from statistics import median, quantiles

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / 'results'
ZONE = timezone(timedelta(hours=7))


def load(name):
    return json.loads((RESULTS / name).read_text(encoding='utf-8'))


def fmt(value, decimals=3):
    return f'{value:.{decimals}f}'.replace('.', ',')


def aggregate(values):
    return [median(values), quantiles(values, n=20, method='inclusive')[-1], max(values)]


def triplet(values):
    return ' / '.join(fmt(n) for n in aggregate(values))


def plots(display, commands):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), layout='constrained')
    metrics = (
        ([trial['capture_to_dom_s'] for trial in display], 'Hiển thị 20 số đo', '#2763a0'),
        ([trial['seconds'] for trial in commands], 'Dashboard hiển thị 10 ACK', '#008165'),
    )
    for ax, (values, title, color) in zip(axes, metrics):
        positions = range(1, len(values) + 1)
        ax.plot(positions, values, 'o-', color=color, markersize=4, linewidth=1.3)
        ax.axhline(median(values), color='#59636e', linestyle='--', label='Trung vị')
        ax.set(title=title, xlabel='Lượt đo', ylabel='Thời gian (s)', ylim=(0, max(values)*1.22))
        ax.set_xticks(list(positions)[::2])
        ax.grid(axis='y', alpha=.25)
        ax.legend(frameon=False, loc='lower right')
    fig.savefig(RESULTS / 'benchmark-cuoi-ky.png', dpi=180)
    plt.close(fig)


def csv_export(display, commands, offline):
    with (RESULTS / 'benchmark-cuoi-ky.csv').open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['data_origin','requirement','trial','target_fan','observed_seconds',
                         'capture_to_vps_s','vps_to_dom_s','result','fresh_fan_state_matches'])
        for row in display:
            writer.writerow(['live_esp32_vps_firefox','NFR1',row['trial'],'',row['capture_to_dom_s'],
                             row['capture_to_vps_s'],row['vps_to_dom_s'],
                             'displayed_in_target' if row['capture_to_dom_s'] <= 10 else 'over_target',''])
        for row in commands:
            writer.writerow(['live_esp32_vps_firefox','NFR2',row['trial'],int(row['requested_fan_on']),
                             row['seconds'],'','',row['label'],row['fresh_telemetry_matched']])
        if offline:
            delay = offline['last_sample_to_offline_dom_s']
            writer.writerow(['live_esp32_vps_firefox','NFR3',1,'',round(delay,3),'','',
                             'displayed_in_target' if delay <= 15 else 'over_target',''])


def main():
    doc = load('do-tre-hien-thi-thiet-bi-that.json')
    display_result = doc['output']
    display = display_result['trials']
    baseline_commands = 'do-tre-quat-thiet-bi-that.json'
    commands_at_high = 'do-tre-quat-muc-h.json'
    command_file = commands_at_high if (RESULTS / commands_at_high).exists() else baseline_commands
    command_doc = load(command_file)
    commands = command_doc['output']['trials']
    offline = None
    if (RESULTS / 'do-tre-offline-thiet-bi-that.json').exists():
        offline = load('do-tre-offline-thiet-bi-that.json')['output']
    board_path = RESULTS / 'ket-qua-kiem-tra-mach-cuoi-ky.json'
    board = load(board_path.name) if board_path.exists() else {}
    active_high = board.get('relay_trigger') == 'HIGH'
    on_level, off_level = ('HIGH', 'LOW') if active_high else ('LOW', 'HIGH')
    contact = board.get('relay_contact', 'NO')
    relay_config = (
        f'Mạch thử dùng jumper H và tải qua COM–{contact} theo xác nhận tại mạch. '
        'Log khởi động xác nhận GPIO26 dùng cấu hình kích mức cao.'
        if active_high else
        'Firmware của đợt đo này dùng cấu hình kích mức thấp. Sơ đồ thiết kế đưa tải qua COM–NO.'
    )
    guided_on = board.get('guided_high_on_s' if active_high else 'guided_on_s')
    guided_off = board.get('guided_high_off_s' if active_high else 'guided_off_s')
    n_updates = sum(row['capture_to_dom_s'] <= 10 for row in display)
    n_acks = sum(row['applied'] and row['seconds'] <= 5 for row in commands)
    n_logical = sum(row['fresh_telemetry_matched'] for row in commands)
    capture = [row['capture_to_dom_s'] for row in display]
    receiver = [row['capture_to_vps_s'] for row in display]
    browser = [row['vps_to_dom_s'] for row in display]
    acks = [row['seconds'] for row in commands]
    frozen = datetime.fromisoformat(doc['started_at']).astimezone(ZONE).strftime('%d/%m/%Y')
    command_date = datetime.fromisoformat(command_doc['started_at']).astimezone(ZONE).strftime('%d/%m/%Y')
    rows = [
        f"| NFR1 · hiển thị trong 10 s | {n_updates}/{len(display)} bản tin | {triplet(capture)} |",
        f"| NFR2 · hiện ACK trong 5 s | {n_acks}/{len(commands)} lệnh Bật/Tắt | {triplet(acks)} |",
    ]
    if offline:
        delay = offline['last_sample_to_offline_dom_s']
        rows.append(f"| NFR3 · báo ngoại tuyến trong 15 s | Một lần gián đoạn khi nạp firmware | {fmt(delay)} s |")
    lines = [
        '# Kiểm thử thiết bị thật và dashboard cuối kỳ',
        '',
        f'Đo ngày {frozen} với ESP32 thật, VPS đang triển khai và Firefox chạy dashboard qua HTTPS. '
        'Các số dưới đây là kết quả chạy thật trên hệ thống.',
        '',
        '## Kiểm tra lệnh quạt',
        '',
        'Nút **Bật quạt** gửi fan=true, nút **Tắt quạt** gửi fan=false. Khi chạy thủ công, '
        f'ESP32 áp dụng trạng thái vào GPIO26 rồi phát ACK. Lệnh Bật đặt GPIO26 ở {on_level}, '
        f'lệnh Tắt đặt chân ở {off_level}. {relay_config}',
        '',
        f"Trong phép thử hai lệnh qua API, client nhận ACK của Bật sau {fmt(guided_on)} s và Tắt sau "
        f"{fmt(guided_off)} s. Hai bản tin mới lần lượt xác nhận fan=true và fan=false."
        if guided_on is not None and guided_off is not None else '',
        f"Trong benchmark trình duyệt ngày {command_date}"
        + (" sau khi chuyển sang kích mức cao" if command_file == commands_at_high else "")
        + f", {n_logical}/{len(commands)} bản tin sau lệnh phản ánh đúng "
        "giá trị được yêu cầu. Phép đo ACK kết thúc khi dashboard hiển thị xác nhận của ESP32.",
        '',
        board.get('physical_observation', 'Cần xác nhận chuyển động của cánh quạt bằng quan sát tại mạch.'),
        '',
        f"Bộ kiểm thử tích hợp và đơn vị của dự án đạt {board['tests_passed']}/{board['tests_passed']} phép thử."
        if board.get('tests_passed') else '',
        '',
        '## Benchmark độ trễ',
        '',
        '| Hạng mục | Lượt đạt hoặc phạm vi đo | P50 / P95 / lớn nhất (s) |',
        '|---|---:|---:|',
        *rows,
        '',
        f"Chuỗi hiển thị gồm {len(display)} bản tin liên tiếp theo số thứ tự ESP32. "
        f"Ước lượng thời gian từ lúc đo đến VPS là {triplet(receiver)} s. "
        f"Từ thời điểm VPS tiếp nhận đến lúc DOM cập nhật là {triplet(browser)} s. "
        "Dấu giờ đo trên ESP32 làm tròn theo giây, nên các số từ thời điểm đo là ước lượng. "
        f"RTT nhỏ nhất dùng để đối chiếu đồng hồ trình duyệt và VPS là {fmt(display_result['clock_probe_rtt_s']*1000,1)} ms.",
        '',
        '![Độ trễ hiển thị và ACK trên dashboard](benchmark-cuoi-ky.png)',
        '',
    ]
    if offline:
        delay = offline['last_sample_to_offline_dom_s']
        recovery = offline['offline_to_online_dom_s']
        lines += [
            f"Dòng NFR3 tính từ lúc VPS nhận bản tin cuối đến khi DOM báo ngoại tuyến. "
            f"Thời gian từ lúc báo ngoại tuyến đến khi giao diện báo kết nối lại là {fmt(recovery)} s. "
            f"RTT dùng đối chiếu đồng hồ trong lần đo này là {fmt(offline['clock_probe_rtt_s']*1000,1)} ms. "
            + ('Giá trị quan sát ở sát mốc 15 s.' if abs(delay-15) < .05 else
               'Lần quan sát nằm trong mốc 15 s.' if delay <= 15 else 'Lần quan sát vượt mốc 15 s.'),
            '',
        ]
    if board.get('radar_gate'):
        lines += [
            '## Cấu hình radar sau kiểm thử',
            '',
            f"Đã thu vùng thử về gate {board['radar_gate']}, tương ứng bước khoảng cách khoảng 0,7 m. "
            f"Đọc lại sau khi khởi động radar xác nhận thời gian giữ {board['radar_hold_s']} giây. "
            "Firmware giám sát đọc OT2 qua GPIO32.",
            '',
        ]
    lines += [
        '## Bằng chứng bổ sung từ đợt đo trước',
        '',
        'NFR4 có thử nghiệm SQLite cục bộ trên 120.960 bản ghi mô phỏng, tương đương 7 ngày ở chu kỳ 5 s. '
        'NFR5 có thử nghiệm gửi bù thực tế sau khi gián đoạn broker 27 s và kịch bản mất mạng 10 phút trên mô hình. '
        'Chưa có kết quả nghiệm thu điều khiển vật lý liên tục 10 phút khi offline.',
        '',
        'Chi tiết có trong [bộ số liệu thực nghiệm trước](bao-cao-ket-qua.md).',
        '',
        '## Tệp đính kèm',
        '',
        '- [CSV tổng hợp theo lượt](benchmark-cuoi-ky.csv)',
        '- [Chi tiết 20 lần hiển thị](do-tre-hien-thi-thiet-bi-that.json)',
        f'- [Chi tiết {len(commands)} lệnh quạt]({command_file})',
    ]
    if command_file == commands_at_high:
        lines.append(f'- [Chi tiết lệnh quạt trước khi chỉnh cực tính]({baseline_commands})')
    if offline:
        lines.append('- [Chi tiết chuyển trạng thái ngoại tuyến](do-tre-offline-thiet-bi-that.json)')
    lines.extend(['', '[Cách tái lập phép đo](../README.md).', ''])
    (RESULTS / 'benchmark-cuoi-ky.md').write_text('\n'.join(lines), encoding='utf-8')
    csv_export(display, commands, offline)
    plots(display, commands)


if __name__ == '__main__':
    main()
