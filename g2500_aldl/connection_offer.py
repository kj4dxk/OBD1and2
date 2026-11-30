"""An explicit reconnect offer when exactly one replacement cable is clear."""
from dataclasses import dataclass,replace
from .connections import resolve_port


@dataclass(frozen=True)
class ConnectionOffer:
    label: str
    transport: dict


def offer_available(settings,offer,ports,devices):
    """Validate an explicitly chosen, previously offered adapter by identity.

    A later ambiguous inventory must not silently choose a different adapter.
    Additional adapters do not invalidate the user's click on this named one.
    """
    if offer.transport['backend']=='ft232r_d2xx':
        return any(d.device_type==5 and not d.opened and
                   d.serial_number==offer.transport['serial_number'] for d in devices)
    try:
        resolve_port(replace(settings,**offer.transport),ports)
        return True
    except (OSError,ValueError):return False


def replacement_offer(settings,ports,devices):
    # Open-device enumeration can hide identity: absence is then unproven.
    if any(d.opened and not d.serial_number for d in devices):return None
    usb=[d for d in devices if d.device_type==5 and d.serial_number]
    if settings.backend=='ft232r_d2xx':
        if settings.serial_number=='auto' and usb:return None
        if any(d.serial_number==settings.serial_number for d in usb):return None
    else:
        try:resolve_port(settings,ports);return None
        except OSError:pass
        if settings.com_serial and any(p.serial==settings.com_serial and p.vid==settings.com_vid and p.pid==settings.com_pid for p in ports):return None
    groups={}
    for d in usb:
        if not d.opened:
            groups.setdefault(('usb',d.serial_number),[]).append(ConnectionOffer(
                'USB · '+d.serial_number,dict(backend='ft232r_d2xx',serial_number=d.serial_number)))
    for p in ports:
        # FT232R's VCP interface can append A to the USB serial. Only associate
        # it when VID/PID and exactly one enumerated FT232R identify that cable.
        matches=[d for d in usb if p.vid==0x0403 and p.pid==0x6001 and
                 p.serial in (d.serial_number,d.serial_number+'A')]
        if len(matches)>1:return None
        if matches and matches[0].opened:continue
        identity=('usb',matches[0].serial_number) if matches else ('com',p.device)
        groups.setdefault(identity,[]).append(ConnectionOffer(
            p.device+' · '+(p.serial or p.description or 'Windows COM'),dict(backend='com',**p.settings())))
    if len(groups)!=1:return None
    routes=next(iter(groups.values()))
    preferred=[r for r in routes if r.transport['backend']==settings.backend]
    return preferred[0] if len(preferred)==1 else routes[0] if len(routes)==1 else None
