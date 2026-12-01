"""Live transport/engine status, independent of recorded dashboard values."""

def missing_ftdi_status(devices=(),selected_serial=None):
    # D2XX does not need a COM port; inventory is informational, never a fallback.
    from .connections import available_ports
    try:
        ports=available_ports()
        detail='NO COM PORTS' if not ports else 'COM ports: '+', '.join(p.device for p in ports)
    except Exception:
        detail='COM inventory unavailable'
    present=[d for d in devices if d.device_type==5]
    if present:
        identities=', '.join(d.serial_number or 'busy / identity unavailable' for d in present)
        return f'SELECTED FT232R {selected_serial or "adapter"} UNAVAILABLE | FT232R USB present: {identities} | choose the cable in Config | '+detail
    if any(d.opened and not d.serial_number for d in devices):
        return 'FTDI USB BUSY / IDENTITY HIDDEN | close other cable applications | '+detail
    return 'FT232R USB MISSING | '+detail

def live_status(connection, connected, last_frame, now, rpm=None, recorded=False, backend='ft232r_d2xx'):
    if not connected:
        text=connection
    elif last_frame is None or recorded:
        adapter='USB FTDI connected' if backend=='ft232r_d2xx' else 'COM adapter open'
        text=f'NO ECU DATA — {adapter}; waiting for valid ECU frames'
    elif now-last_frame>4:
        text=f'NO DATA FLOW — last frame {now-last_frame:.1f}s ago; engine state unknown'
    elif rpm is None:
        text='ECU DATA LIVE — engine state unavailable'
    elif rpm>0:
        text=f'ENGINE RUNNING — ECU data live | {rpm} RPM'
    else:
        text='ENGINE STOPPED — ECU still reporting data'
    if recorded:
        text+=' | showing recorded values'
    return text
