"""Read-only serial acquisition using the WinALDL cable settings.

pyserial is optional; imported only when a real port is opened. No ECM commands
or diagnostic-mode resistor controls are sent. RTS/DTR enabled as in WinALDL.
"""
from dataclasses import dataclass
from math import isfinite
from .transport import UARTFrameDecoder

@dataclass(frozen=True)
class SerialConfig:
    port: str
    baudrate: int = 4800
    timeout: float = 0.25
    dtr: bool = True
    rts: bool = True
    frame_length: int | None = 23

    def __post_init__(self):
        if not isinstance(self.port, str) or not self.port.strip() or '\0' in self.port:
            raise ValueError('An explicit serial port is required')
        if type(self.baudrate) is not int or self.baudrate not in (2400, 4800):
            raise ValueError('WinALDL adapter baud must be 2400 or 4800')
        if type(self.timeout) not in (int,float) or not isfinite(self.timeout) or not 0<self.timeout<=1:
            raise ValueError('timeout must be finite and in (0, 1] seconds')
        if self.frame_length not in (20,23,25,None):raise ValueError('Invalid frame length')

class SerialReader:
    def __init__(self, config: SerialConfig, serial_factory=None):
        if not isinstance(config,SerialConfig):
            raise TypeError('config must be SerialConfig')
        self.config = config
        self._factory = serial_factory
        self._port = None
        self.decoder = UARTFrameDecoder(frame_length=config.frame_length)

    def open(self):
        if self._port is not None:
            raise RuntimeError('Port is already open')
        factory = self._factory
        if factory is None:
            try:
                import serial
            except ImportError as exc:
                raise RuntimeError('Install optional cable support: pip install "g2500-aldl-core[serial]"') from exc
            factory = serial.Serial
        port = factory(port=None, baudrate=self.config.baudrate, bytesize=8,
                       parity='N', stopbits=1, timeout=self.config.timeout,
                       write_timeout=1, xonxoff=False, rtscts=False, dsrdtr=False)
        try:
            port.dtr = self.config.dtr
            port.rts = self.config.rts
            port.port = self.config.port
            port.open()
            # WinALDL sets receive/transmit queues to 1024 and clears both queues.
            if hasattr(port,'set_buffer_size'):
                port.set_buffer_size(rx_size=1024,tx_size=1024)
            port.reset_input_buffer()
            port.reset_output_buffer()
        except BaseException:
            port.close()
            raise
        self.decoder.reset()
        self._port = port
        return self

    def close(self):
        if self._port is not None:
            try:
                self._port.close()
            finally:
                self._port = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

    def read_events(self, raw_output=None):
        """One bounded read; optionally preserve the exact received UART bytes."""
        if self._port is None:
            raise RuntimeError('Port is not open')
        count = min(1024, max(1, self._port.in_waiting))
        data = self._port.read(count)
        if raw_output is not None:
            raw_output.write(data)
        return self.decoder.feed(data)
