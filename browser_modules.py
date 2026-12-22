"""Cache by source and generated includes. Relocate only explicit address literals."""
import hashlib
import re
import struct
from pathlib import Path

ADDRESS = {
    'bpm.s': 'tap.inc', 'tap_command.s': 'tap.inc',
    'breathing_line.s': 'gr.inc', 'preset_keys.s': 'preset_keys.inc',
    'tuner.s': 'tuner_label.inc',
}

def inputs(src, include):
    name = Path(src).name
    data = {p.name:p.read_text() for p in Path(include[0]).glob('*.inc')}
    values = []
    def literal(match):
        values.append(int(match[0],16))
        return hex(0x28abc001 + 4*(len(values)-1))
    if name in ADDRESS:
        k = ADDRESS[name]
        data[k] = re.sub(r'0x[0-9a-fA-F]{8}\b',literal,data[k])
    h = hashlib.sha256(Path(src).read_bytes())
    for key in sorted(data):
        h.update((key+'\0'+data[key]+'\0').encode())
    return name+':'+h.hexdigest(),data,values

def restore(entry,values):
    code,symbols,offsets = entry
    buf = bytearray.fromhex(code)
    if len(offsets)!=len(values):
        raise ValueError('Module literal count mismatch')
    for pos,value in zip(offsets,values):
        struct.pack_into('<I',buf,pos,value)
    return bytes(buf),symbols

def lookup(cache,src,include=()):
    key,_,values = inputs(src,include)
    if key not in cache:
        raise ValueError('No verified browser module for '+key)
    return restore(cache[key],values)
