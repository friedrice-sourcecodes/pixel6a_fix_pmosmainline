#!/usr/bin/env python3
"""Decode GSM-format 3GPP CBS pages for Korean public alerts.

Input is a raw 88-octet CBS page, without modem framing. This does not
configure the modem or infer CBS from ordinary SMS.
"""
import argparse
import json
import sys

# 3GPP TS 23.041, message identifier table. Additional-language IDs
# correspond to the Korean-language IDs with an offset of 13.
KPAS = {
    **{i: "extreme" if i == 4370 else "emergency" if i == 4371
       else "public-safety" if i == 4372 else "amber" if i == 4379 else "alert" for i in range(4370, 4380)},
    **{i: "extreme" if i == 4383 else "emergency" if i == 4384
       else "public-safety" if i == 4385 else "amber" if i == 4392 else "alert" for i in range(4383, 4393)},
}


def parse_page(raw):
    if len(raw) != 88:
        raise ValueError("expected one 88-octet GSM CBS page")
    serial = int.from_bytes(raw[:2], "big")
    identifier = int.from_bytes(raw[2:4], "big")
    if identifier not in KPAS:
        raise ValueError("not a supported KPAS identifier")
    page, total = raw[5] >> 4, raw[5] & 15
    if not 1 <= page <= total <= 15:
        raise ValueError("invalid CBS page numbering")
    return serial, identifier, raw[4], page, total, raw[6:]


def decode_pages(pages):
    parsed = [parse_page(p) for p in pages]
    if not parsed:
        raise ValueError("no pages")
    serial, identifier, dcs, _, total, _ = parsed[0]
    chunks = {}
    for s, i, d, page, n, payload in parsed:
        if (s, i, d, n) != (serial, identifier, dcs, total):
            raise ValueError("pages belong to different broadcasts")
        if page in chunks and chunks[page] != payload:
            raise ValueError("conflicting duplicate page")
        chunks[page] = payload
    if len(chunks) != total:
        raise ValueError("missing CBS pages")
    # Support the uncompressed UCS-2 general coding group only. Other
    # encodings require their own language and padding handling.
    if dcs not in (0x48, 0x58):
        raise ValueError("unsupported CBS data coding scheme 0x%02x" % dcs)
    text = "".join(chunks[p].decode("utf-16-be", errors="strict").rstrip("\r")
                   for p in range(1, total + 1))
    return {"serial": serial, "identifier": identifier,
            "category": KPAS[identifier], "text": text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="*", help="raw CBS pages in hexadecimal; default stdin, one page per line")
    args = parser.parse_args()
    try:
        pages = args.pages or [line.strip() for line in sys.stdin if line.strip()]
        result = decode_pages([bytes.fromhex(p) for p in pages])
    except ValueError as exc:
        parser.exit(1, "CBS: %s\n" % exc)
    print(json.dumps(result, ensure_ascii=False))




class Receiver:
    """Assemble complete, validated raw GSM pages from an unhandled indication.

    The Samsung indication framing is not yet verified on hardware. Only an
    exact 8-byte SIT header followed by one standard page is accepted.
    """
    def __init__(self, directory="/run/bluejay-kpas", clock=None):
        import time
        self.directory = directory
        self.clock = clock or time.monotonic
        self.pending = {}

    def accept(self, frame):
        if len(frame) != 96 or frame[0] != 2 or int.from_bytes(frame[4:6], "little") != len(frame):
            return False
        raw = frame[8:]
        try:
            serial, identifier, dcs, page, total, _ = parse_page(raw)
            if dcs not in (0x48, 0x58):
                return False
        except ValueError:
            return False
        now = self.clock()
        self.pending = {k: v for k, v in self.pending.items() if now - v[0] < 300}
        key = (serial, identifier, dcs, total)
        if key not in self.pending and len(self.pending) >= 32:
            oldest = min(self.pending, key=lambda k: self.pending[k][0])
            del self.pending[oldest]
        _, parts = self.pending.setdefault(key, (now, {}))
        if page in parts and parts[page] != raw:
            del self.pending[key]
            return True
        parts[page] = raw
        if len(parts) == total:
            del self.pending[key]
            try:
                result = decode_pages(list(parts.values()))
                self.publish(result)
            except (ValueError, OSError, UnicodeError):
                # Never interrupt the modem event loop on malformed input or
                # an unavailable runtime directory.
                import logging
                logging.getLogger(__name__).warning("Unable to publish KPAS alert")
        return True

    def publish(self, result):
        import hashlib
        import os
        import tempfile
        try:
            os.mkdir(self.directory, mode=0o755)
            os.chmod(self.directory, 0o755)
        except FileExistsError:
            if not os.path.isdir(self.directory) or os.path.islink(self.directory):
                raise OSError("invalid KPAS runtime directory")
        data = json.dumps(result, ensure_ascii=False).encode("utf-8")
        name = hashlib.sha256(data).hexdigest() + ".json"
        dest = os.path.join(self.directory, name)
        if os.path.exists(dest):
            return
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as f:
                tmp = f.name
                f.write(data)
            os.chmod(tmp, 0o644)
            os.replace(tmp, dest)
            tmp = None
        finally:
            if tmp is not None:
                os.unlink(tmp)
        files = sorted((os.path.join(self.directory, n) for n in os.listdir(self.directory)
                        if n.endswith(".json")), key=os.path.getmtime)
        for old in files[:-32]:
            os.unlink(old)


if __name__ == "__main__":
    main()
