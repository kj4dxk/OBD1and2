"""Private, offline-first summaries and AI prompts for OBD-II JSONL logs."""
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
import webbrowser

from .log_reader import read_obd2


def analyze(path):
    latest={};counts=defaultdict(int);codes=set();times=[]
    for row in read_obd2(path):
        if row.get('type')=='pid':
            latest[(row.get('ecu','ECU'),row['pid'])]=row;counts[row['pid']]+=1
            if row.get('time'):times.append(row['time'])
        elif row.get('type')=='dtc':codes.update(row.get('codes',[]))
    if not latest:raise ValueError('No decoded OBD-II readings were found in this log.')
    def get(pid):
        rows=[r for (ecu,p),r in latest.items() if p==pid]
        return ', '.join(f"{r['ecu']} {r.get('value')} {r.get('unit','')}".strip() for r in rows) or 'not recorded'
    report=(f"Offline OBD-II log review: {Path(path).name}\n"
        f"Decoded readings: {sum(counts.values())}; parameters: {len(counts)}; ECUs: {len({e for e,p in latest})}.\n"
        f"Latest RPM: {get(12)}; speed: {get(13)}; coolant: {get(5)}; MAP: {get(11)}; throttle: {get(17)}; control voltage: {get(66)}.\n"
        f"Recorded trouble codes: {', '.join(sorted(codes)) if codes else 'none in the captured records'}.\n"
        "This is a summary of recorded data only. Missing values are not zero; sequential PID readings are not simultaneous. Confirm any finding with live data and service information.")
    prompt=("Analyze the attached OBD-II JSONL log. Explain the recorded trends, distinguish evidence from possible causes, "
        "prioritize safe diagnostic checks, and identify missing or stale data. Do not treat sequential PID readings as simultaneous, "
        "do not infer a fault from a missing value, and do not recommend clearing codes or changing ECU settings.\n\n"
        +report+f"\n\nThe selected local file is {Path(path).name}. If the AI page does not receive it automatically, attach that file using the page's upload control.")
    return report,prompt


def google_ai(prompt):
    """Open AI Mode with the prompt; Google requires a separate file upload step."""
    webbrowser.open('https://www.google.com/search?udm=50&q='+quote(prompt))
