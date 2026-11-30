"""Shared presentation conversion; decoded snapshots and WinALDL logs keep counts."""

def correction_percent(counts):
    return None if counts is None else (counts/128.0-1.0)*100.0


def correction_text(counts):
    value=correction_percent(counts)
    return '—' if value is None else f'{value:+.1f} %' if value else '0.0 %'
