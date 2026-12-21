#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Receive Android logd datagrams and forward GNSS NMEA without logging positions.
Based on the Oriole GNSS logdw receiver.
"""
import os
import re
import socket
import struct
import sys
import time

# Keep only non-location diagnostic events from the vendor engine.
_seen_events = set()
_signals = {}
_last_signal_report = 0.0


def record_signal(message, fifo):
    global _last_signal_report
    match = re.search(rb"CNoResults\[SvId (\d+) SatId (\d+) SignalType ([A-Za-z0-9_-]+)\]: CNoInDbHz (-?\d+(?:\.\d+)?)", message)
    if not match:
        return
    cn0 = float(match[4])
    if not 0 <= cn0 <= 80:
        return
    key = (int(match[1]), int(match[2]), match[3].decode("ascii"))
    now = time.monotonic()
    _signals[key] = (cn0, now)
    if now - _last_signal_report < 5:
        return
    _last_signal_report = now
    path = os.path.join(os.path.dirname(fifo), "signal-status")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as out:
        for (sv, sat, signal), (value, seen) in sorted(_signals.items()):
            if now - seen > 15:
                continue
            print(f"sv={sv} sat={sat} signal={signal} cn0_dbhz={value:.1f}", file=out)


def record_engine_event(message, fifo):
    events = []
    for marker, event in (
            (b"INIT_STAGE A: DONE", "RF init stage A complete"),
            (b"INIT_STAGE B: Programming RF type", "RF programming started"),
            (b"INIT_STAGE B: ACK", "RF programming acknowledged"),
            (b"INIT_STAGE B1: ACK", "RF stage B1 acknowledged"),
            (b"INIT_STAGE C: Received NvRAM", "GNSS NV received"),
            (b"INIT_STAGE C: ACK", "GNSS stage C acknowledged"),
            (b"INIT_STAGE: COMPLETE!", "GNSS initialization complete"),
            (b"Patch loaded and verified", "sensor hub patch verified"),
            (b"ESW:READY", "sensor hub ready"),
            (b"PatchEngine error", "sensor hub patch failed"),
            (b"Asic Type Not Supported", "RF ASIC type unsupported"),
            (b"Set Radio Performance failed configuration", "RF performance configuration failed")):
        if marker in message:
            events.append(event)
    for name in (b"SetRfType", b"SetRfMode", b"SetLnaMask"):
        match = re.search(rb"GlDineCtrl::" + name + rb"\((-?\d+)\)", message)
        if match:
            events.append(name.decode() + "=" + match[1].decode())
    if b"IRMSetRefTime" in message:
        match = re.search(rb"ulUtcOffsetMs\s*=\s*(\d+)", message)
        if match:
            delta = abs(int(match.group(1)) - time.time_ns() // 1_000_000)
            events.append("reference time close" if delta < 30000 else "reference time differs")
    if b"LTO file [" in message:
        if b"opened for reading" in message:
            events.append("LTO file opened for reading")
        elif b"was not found" in message:
            events.append("LTO file not found")
    for marker, event in (
            (b"LTO file is ignored", "LTO file ignored"),
            (b"IRM: Reload LTO", "LTO reload requested"),
            (b"IRM: IRM_CMD_LTO", "LTO control command received"),
            (b"ForceReadLTOFile Failed", "LTO forced read failed"),
            (b"LTO age", "LTO age reported"),
            (b"OnChipReset", "chip reset"),
            (b"Starting Patch loading", "chip patch loading"),
            (b"req_pos", "position request received")):
        if marker.lower() in message.lower():
            events.append(event)
    if b"readLtoFile::" in message:
        result = re.search(rb"reading complete\s+Pass:([TF])", message)
        if result:
            events.append("LTO read pass=" + result[1].decode("ascii"))
    if b"GLL_Startup Type" in message:
        flags = re.findall(rb"(?:Tim|Osc|Pos|Eph|Cbee|Lto|AEph)\[[TF]\]", message)
        if flags:
            events.append("startup " + b" ".join(flags).decode("ascii"))
    for event in events:
        if event not in _seen_events:
            _seen_events.add(event)
            path = os.path.join(os.path.dirname(fifo), "engine-status")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a") as out:
                print(event, file=out)

NMEA = re.compile(rb'GL_NMEA\[\d\]\[(\$G[A-Z]{4},[^\]\s]*)')

def process(data, ready, fifo):
    if len(data) < 13:
        return
    lid, _, _, _ = struct.unpack_from('<BHII', data)
    if lid == 2:
        return
    fields = data[12:].split(b'\0', 2)
    if len(fields) < 2:
        return
    tag, message = fields[:2]
    if b"CNoResults[" in message:
        record_signal(message, fifo)
    if tag in (b"gpsd", b"lhd") and b"GL_NMEA" not in message:
        record_engine_event(message, fifo)
    elif b"INIT_STAGE " in message or b"INIT_STAGE:" in message or b"GlDineCtrl::Set" in message:
        record_engine_event(message, fifo)
    if os.environ.get("BLUEJAY_GNSS_DEBUG") == "1" and tag in (
            b"libc", b"DEBUG", b"vndservicemanager", b"ProcessState", b"ServiceManager", b"lhd"):
        safe_tag = re.sub(rb"[^a-zA-Z0-9_.-]", b"?", tag)[:48].decode()
        detail = re.sub(rb"[0-9]+", b"#", message[:300]).decode(errors="replace")
        print("gnss-logdw:", safe_tag, detail, file=sys.stderr, flush=True)
    if tag == b'lhd' and b'OnLhReady' in message:
        fd = os.open(ready, os.O_WRONLY | os.O_CREAT, 0o600)
        os.close(fd)
    if (os.environ.get("BLUEJAY_GNSS_DEBUG") == "1" and tag == b"gpsd"
            and b"GL_NMEA" not in message
            and re.search(rb"error|fail|reset|ready|chip|start|abort|exception", message, re.I)):
        detail = re.sub(rb"[-+]?\d+(?:\.\d+)?", b"#", message[:300])
        print("gnss-logdw: gpsd", detail.decode(errors="replace"), file=sys.stderr, flush=True)
    if tag != b'gpsd':
        return
    match = NMEA.search(message)
    if not match:
        return
    try:
        fd = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
        try:
            os.write(fd, match.group(1) + b'\r\n')
        finally:
            os.close(fd)
    except (FileNotFoundError, BlockingIOError, BrokenPipeError):
        pass

def main():
    if len(sys.argv) != 4:
        raise SystemExit('usage: bluejay-gnss-logdw SOCKET READY FIFO')
    path, ready, fifo = sys.argv[1:]
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
        sock.bind(path)
        os.chmod(path, 0o600)
        try:
            while True:
                process(sock.recv(65536), ready, fifo)
        finally:
            os.unlink(path)

if __name__ == '__main__':
    main()
