"""Application uptime: one monotonic epoch per process, independent of USB/MQTT."""
import time

_STARTED=time.monotonic()

def uptime_seconds():
    return max(0,int(time.monotonic()-_STARTED))

def uptime_text():
    seconds=uptime_seconds()
    days,seconds=divmod(seconds,86400)
    hours,seconds=divmod(seconds,3600)
    minutes,seconds=divmod(seconds,60)
    return (f'{days}d ' if days else '')+f'{hours:02}:{minutes:02}:{seconds:02}'
