"""Port inventory and conservative USB identity matching; enumeration never opens ports."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Port:
    device: str
    description: str = ''
    serial: str = ''
    vid: int = 0
    pid: int = 0
    interface: str = ''
    hwid: str = ''

    def settings(self):
        return dict(com_port=self.device,com_serial=self.serial,com_vid=self.vid,
                    com_pid=self.pid,com_interface=self.interface,com_hwid=self.hwid)

def available_ports():
    from serial.tools.list_ports import comports
    return tuple(Port(p.device,p.description or '',p.serial_number or '',p.vid or 0,p.pid or 0,
                      p.interface or '',p.hwid or '') for p in sorted(comports()))

def resolve_port(settings,ports):
    if settings.com_serial:
        matches=[p for p in ports if p.serial==settings.com_serial and p.vid==settings.com_vid and
                 p.pid==settings.com_pid and (not settings.com_interface or p.interface==settings.com_interface)]
    else:
        matches=[p for p in ports if p.device.casefold()==settings.com_port.casefold() and
                 (not settings.com_hwid or p.hwid==settings.com_hwid)]
    if len(matches)!=1:
        raise OSError(f'Selected COM adapter unavailable or ambiguous ({len(matches)} matches); waiting for {settings.com_port}')
    return matches[0]
