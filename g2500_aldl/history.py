"""Read-only startup history; never replay historical data to logging or MQTT."""
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from .configuration import read_toml
from .decoder import DecoderConfig
from .logs import read_winaldl_log

@dataclass(frozen=True)
class RecordedHistory:
    path: Path
    rows: tuple
    started: datetime
    warning: str = ''

    def timestamp(self, row):
        return (self.started+timedelta(seconds=row.time_seconds)).strftime('%Y-%m-%d %H:%M:%S')


def newest_history_in(directories,config,limit=60):
    """Read both current and previous storage locations without moving logs."""
    histories=[saved for directory in dict.fromkeys(map(Path,directories))
               if (saved:=newest_history(directory,config,limit)) is not None]
    return max(histories,key=lambda saved:saved.started,default=None)


def newest_history(directory, config, limit=60):
    """Newest timestamp-named compatible log containing a complete decoded row.

    Empty, inaccessible and incompatible files are skipped. A damaged trailing
    row preserves earlier complete rows. Files are opened read-only. Legacy logs
    without metadata are interpreted with the selected vehicle decoder.
    """
    for path in sorted(Path(directory).glob('*_LOG.txt'),key=lambda p:p.name,reverse=True):
        try:
            started=datetime.strptime(path.name,'%Y%m%d_%H%M%S_LOG.txt')
            metadata=path.with_suffix('.meta.toml')
            selected=DecoderConfig(**read_toml(metadata)['decoder']) if metadata.exists() else config
            if selected.profile!=config.profile:continue
            rows=deque(maxlen=limit);warning=''
            try:
                for row in read_winaldl_log(path,selected):
                    if rows and row.time_seconds<rows[-1].time_seconds:continue
                    rows.append(row)
            except (ValueError,OSError,UnicodeError) as exc:
                warning='Incomplete or unreadable tail; showing last complete samples'
            if rows:return RecordedHistory(path,tuple(rows),started,warning)
        except (ValueError,OSError,UnicodeError,KeyError,TypeError):
            continue
    return None
