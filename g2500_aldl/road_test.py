"""A058 road-test tools based on Michael Donini's ALDL 0.4 diagnostic concepts."""
from collections import deque
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .c1500_tuning import blm_cell_index
from .decoder import DecoderConfig
from .logs import read_winaldl_log

EVENTS = ('Cold Start', '3.73 Cruise', 'TCC Lock', 'Stumble', 'WOT', 'Other')


def mark(path, label, seconds):
    path = Path(path)
    if not path.is_file() or label not in EVENTS or not 0 <= seconds < 1e9:
        raise ValueError('Select a live A058 recording')
    event = dict(label=label, elapsed_seconds=round(seconds, 3),
                 timestamp_utc=datetime.now(timezone.utc).isoformat())
    with path.with_suffix('.marks.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps(event) + '\n')
    return f'{label} saved at {seconds:.1f} s'


def summarize(path):
    path = Path(path)
    with path.open(encoding='utf-8-sig') as f:
        raw_count = sum(k.startswith('RAW:') for k in f.readline().split('\t'))
    if raw_count != 20:
        raise ValueError('Choose a 20-byte A058 recording')
    config = DecoderConfig(data_standard='a058')
    if path.with_suffix('.meta.toml').exists():
        from .configuration import read_toml
        config = DecoderConfig(**read_toml(path.with_suffix('.meta.toml'))['decoder'])
        if config.data_standard != 'a058':
            raise ValueError('Select an A058 log')
    cells = [[0, 0] for _ in range(16)]
    history, stops = deque(maxlen=5), deque(maxlen=5)
    prom = prev = None
    running = rpm = closed = lean = rich = switches = duration = modes = stop_count = 0
    for row in read_winaldl_log(path, config):
        s, t = row.snapshot, row.time_seconds
        if prom is not None and s.prom_id != prom:
            raise ValueError('Multiple PROM IDs in this recording')
        prom = s.prom_id
        if prev is not None and not 0 < t - last <= 4:
            prev = None
            history.clear()
        if prev and prev.rpm > 0 and s.rpm == 0 and history:
            stop_count += 1
            stops.append(f'{t:.1f}s to zero RPM\n' + '\n'.join(history))
        if s.rpm:
            running += 1
            rpm += s.rpm
            history.append(f'  {t:.1f}s  {s.rpm} rpm  MAP {s.map_kpa:.1f} kPa  '
                           f'TPS {s.tps_percent:.1f}%  O2 {s.oxygen_voltage:.2f} V  BLM {s.block_learn}')
            if prev and prev.rpm and prev.closed_loop != s.closed_loop:
                modes += 1
        else:
            history.clear()
        if s.closed_loop and s.rpm >= 400:
            closed += 1
            lean += s.oxygen_voltage < .20
            rich += s.oxygen_voltage > .80
            if prev and prev.closed_loop and prev.rpm >= 400:
                duration += t - last
                switches += (s.oxygen_cross_count - prev.oxygen_cross_count) % 256
            if s.rpm >= 450:
                cell = cells[blm_cell_index(s.rpm, s.map_kpa)[2]]
                cell[0] += s.block_learn
                cell[1] += 1
        prev, last = s, t
    if prom is None:
        raise ValueError('No A058 frames')
    return dict(log=path.name, prom=f'{prom:04X}', cells=[a/n if n else None for a,n in cells],
                rpm=rpm/running if running else None, crosses=10*switches/duration if duration else None,
                lean=100*lean/closed if closed else None, rich=100*rich/closed if closed else None,
                samples=closed, stops=list(stops), stop_count=stop_count, modes=modes)


def comparison(before, after):
    lines = [f"Reference {before['log']}  PROM {before['prom']}"]
    if before['prom'] != after['prom']:
        return lines + ['PROM changed. Fuel cells are not compared.']
    for key, unit in [('rpm', 'mean rpm'), ('crosses', 'O2 crosses/10s'), ('lean', 'lean pp'), ('rich', 'rich pp'),
                      ('stop_count', 'stops'), ('modes', 'loop changes')]:
        if before[key] is not None and after[key] is not None:
            lines.append(f'{unit}  {after[key]-before[key]:+.1f}')
    drift = [f'{i}: {b-a:+.1f}' + (' *' if abs(b-a)>=6 else '')
             for i,(a,b) in enumerate(zip(before['cells'],after['cells'])) if None not in (a,b)]
    lines.append('BLM changes by estimated cell (* >=6 counts)\n' + (', '.join(drift) or 'No common cells'))
    return lines


def report(path, other=None, save=False):
    path = Path(path)
    data = summarize(path)
    baseline = path.parent / 'A058-baseline.json'
    if save:
        if not any(x is not None for x in data['cells']):
            raise ValueError('No closed-loop BLM samples at 450 rpm or above')
        with NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False) as tmp:
            json.dump(data, tmp)
        Path(tmp.name).replace(baseline)
        return 'Baseline saved for ' + data['log'] + '  PROM ' + data['prom']
    lines = [f"{path.name}  PROM {data['prom']}", f"Closed-loop O2 samples {data['samples']}"]
    for key, label in [('crosses','Crosses/10s'),('lean','Below 0.20 V (%)'),('rich','Above 0.80 V (%)'),('rpm','Mean running rpm')]:
        lines.append(label+'  '+('n/a' if data[key] is None else f'{data[key]:.1f}'))
    lines.append(f"Loop changes {data['modes']}   Running to zero {data['stop_count']} (includes key-off)")
    lines.append('Estimated BLM  /  MAP rows, RPM columns')
    for i in range(0,16,4):
        lines.append('  '.join('  -- ' if x is None else f'{x:5.1f}' for x in data['cells'][i:i+4]))
    if other:
        lines += comparison(summarize(other), data)
    if baseline.exists():
        lines += ['\nSaved baseline'] + comparison(json.loads(baseline.read_text('utf8')), data)
    marks = path.with_suffix('.marks.jsonl')
    if marks.exists():
        lines.append('\nRoad-test events')
        for row in marks.read_text('utf8').splitlines():
            try:
                event = json.loads(row)
                lines.append(f"{event['elapsed_seconds']:.1f}s  {event['label']}")
            except (ValueError, KeyError, TypeError):
                lines.append('Unreadable marker')
    if data['stops']:
        lines += ['\nPre-stop snapshots (last five stops)'] + data['stops']
    return '\n'.join(lines)
