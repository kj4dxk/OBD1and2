"""Dependency-free G2500 ALDL payload decoder extracted from WinALDL 1.10a."""
from .decoder import (DecoderConfig, Flag, Snapshot, TroubleCode, decode_frame,
                      coolant_temperature, PROFILE, EXPECTED_ECM, EXPECTED_MASK,
                      FRAME_LENGTH, VEHICLE_VIN)
from importlib.resources import files as _resource_files
__version__ = _resource_files(__package__).joinpath('version.txt').read_text(encoding='utf-8').strip()
from .transport import UARTFrameDecoder, FrameEvent, KnownProfileDetector
from .serial_io import SerialConfig, SerialReader
from .logs import LogRow, LogValidation, read_winaldl_log, validate_winaldl_log


from .ftdi import D2XXAPI, D2XXConfig, D2XXReader, D2XXError, FTDIDevice, select_ftdi_device
