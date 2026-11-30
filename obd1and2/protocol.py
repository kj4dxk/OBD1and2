"""ELM/STN prompt transactions and per-ECU CAN/ISO response assembly."""
import re
import time
import threading
from dataclasses import dataclass


class AdapterError(OSError):pass
class Cancelled(AdapterError):pass


class PromptTransport:
    def __init__(self,port,stop=None,timeout=4):
        self.port=port;self.stop=stop or threading.Event();self.timeout=timeout
        self.pending=b''

    def command(self,command,timeout=None):
        if not re.fullmatch(r'[A-Z0-9 @]+',command.upper()):raise ValueError('Invalid adapter command')
        if self.stop.is_set():raise Cancelled('Connection stopped')
        self.port.write((command+'\r').encode('ascii'))
        data=bytearray(self.pending);self.pending=b''
        deadline=time.monotonic()+(self.timeout if timeout is None else timeout)
        while True:
            if b'>' in data:
                reply,_,self.pending=bytes(data).partition(b'>')
                return reply.decode('ascii',errors='replace')
            if self.stop.is_set():raise Cancelled('Connection stopped')
            if len(data)>131072:raise AdapterError('Adapter response exceeded size limit')
            if time.monotonic()>=deadline:raise AdapterError('Adapter prompt timed out; reopening connection')
            data.extend(self.port.read(max(1,min(getattr(self.port,'in_waiting',0),4096))))


@dataclass(frozen=True)
class Message:
    ecu: str
    payload: bytes


def parse_messages(reply):
    """Headers enabled; keeps interleaved ISO-TP conversations separate.

    Handles 11/29-bit CAN headers, ISO/J1850 three-byte headers, and headerless
    short replies for replay/testing. CAN PCI is removed and length enforced.
    No guessing at incomplete multi-frame payloads.
    """
    messages=[];pending={}
    for line in re.split(r'[\r\n]+',reply):
        line=line.strip()
        if not line or line in ('OK','?') or line.startswith(('SEARCHING','NO DATA')):continue
        if any(s in line.upper() for s in ('CAN ERROR','BUS ERROR','UNABLE TO CONNECT','BUFFER FULL','STOPPED')):
            raise AdapterError(line)
        parts=line.split()
        if len(parts)>=5 and all(re.fullmatch(r'[0-9A-Fa-f]{2}',p) for p in parts[:4]) and int(parts[0],16)<=0x1F:
            parts=[''.join(parts[:4]),*parts[4:]] # Spaced 29-bit CAN header.
        if parts and re.fullmatch(r'[0-9A-Fa-f]{3}|[0-9A-Fa-f]{8}',parts[0]):
            ecu=parts.pop(0).upper()
            if parts and len(parts[0])==1:parts.pop(0) # Optional displayed CAN DLC.
            if not parts or not all(re.fullmatch(r'[0-9A-Fa-f]{2}',p) for p in parts):continue
            data=bytes.fromhex(''.join(parts));kind=data[0]>>4
            if kind==0:
                size=data[0]&15
                if size>len(data)-1:raise AdapterError('Truncated CAN single frame')
                messages.append(Message(ecu,data[1:1+size]))
            elif kind==1:
                if len(data)<2:raise AdapterError('Truncated CAN first frame')
                size=((data[0]&15)<<8)|data[1]
                pending[ecu]=[size,bytearray(data[2:]),1]
            elif kind==2:
                if ecu not in pending:raise AdapterError('CAN continuation without first frame')
                state=pending[ecu]
                if data[0]&15!=state[2]:raise AdapterError('CAN continuation sequence mismatch')
                state[1].extend(data[1:]);state[2]=(state[2]+1)&15
                if len(state[1])>=state[0]:
                    messages.append(Message(ecu,bytes(state[1][:state[0]])));del pending[ecu]
            elif data[0] in (0x41,0x43,0x47,0x49,0x4A,0x7F):
                # Some auto-format firmware prints payload without PCI.
                messages.append(Message(ecu,data))
            continue
        if not parts or not all(re.fullmatch(r'[0-9A-Fa-f]{2}',p) for p in parts):continue
        data=bytes.fromhex(''.join(parts))
        if data[0] in (0x41,0x43,0x47,0x49,0x4A,0x7F):messages.append(Message('ECU',data))
        elif len(data)>=4 and data[3] in (0x41,0x43,0x47,0x49,0x4A,0x7F):
            # The last byte is the ISO/J1850 check byte with headers enabled.
            messages.append(Message(data[:3].hex().upper(),data[3:-1]))
    if pending:raise AdapterError('Incomplete CAN multi-frame response')
    return messages


class OBDLink:
    def __init__(self,transport,on_exchange=None):self.transport=transport;self.info={};self.on_exchange=on_exchange

    def initialize(self):
        self.info['ATI']=self.transport.command('ATI').strip()
        if not any(x in self.info['ATI'].upper() for x in ('ELM','OBDLINK','STN')):
            raise AdapterError('Selected port did not identify as an ELM/STN adapter')
        for command in ('ATE0','ATL0','ATS1','ATH1','ATSP0'):
            reply=self.transport.command(command)
            if 'OK' not in reply:raise AdapterError(f'{command} rejected: {reply.strip()}')
        for command in ('STI','STDI','STSN'):
            self.info[command]=self.transport.command(command).strip()
        return self.info

    def request(self,mode,pid=None,timeout=None):
        if mode not in (1,3,7,9,10):raise ValueError('Only read-only diagnostic services are implemented')
        command=f'{mode:02X}'+('' if pid is None else f'{pid:02X}')
        reply=self.transport.command(command,timeout)
        if self.on_exchange:self.on_exchange(command,reply)
        response=[]
        for message in parse_messages(reply):
            data=message.payload
            if not data or data[0]!=mode+0x40:continue
            if pid is not None:
                if len(data)<2 or data[1]!=pid:continue
                data=data[2:]
            else:data=data[1:]
            response.append(Message(message.ecu,data))
        return reply,response
