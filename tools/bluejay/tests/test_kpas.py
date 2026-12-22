import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "device/testing/bluejay-modem"))
from bluejay_kpas import decode_pages, parse_page


def page(text, identifier=4371, number=1, total=1, dcs=0x48, serial=0x1234):
    data = text.encode("utf-16-be")
    if len(data) > 82:
        raise ValueError("test payload too long")
    return (serial.to_bytes(2, "big") + identifier.to_bytes(2, "big")
            + bytes([dcs, number << 4 | total]) + data
            + b"\x00\x0d" * ((82 - len(data)) // 2))


class KpasTests(unittest.TestCase):
    def test_korean(self):
        self.assertEqual(decode_pages([page("지진 대피")])["text"], "지진 대피")

    def test_reassembly(self):
        a, b = page("첫째", number=1, total=2), page("둘째", number=2, total=2)
        self.assertEqual(decode_pages([b, a, a])["text"], "첫째둘째")
        with self.assertRaises(ValueError):
            decode_pages([a])
        with self.assertRaises(ValueError):
            decode_pages([a, page("다름", number=2, total=2, serial=1)])
        with self.assertRaises(ValueError):
            decode_pages([a, page("충돌", number=1, total=2), b])

    def test_identifiers_and_invalid_input(self):
        self.assertEqual(decode_pages([page("경보", 4383)])["category"], "extreme")
        for raw in (page("일반", 100), page("오류", number=0), b"short"):
            with self.assertRaises(ValueError):
                parse_page(raw)
        with self.assertRaises(ValueError):
            decode_pages([page("미지원", dcs=0x00)])


class ReceiverTests(unittest.TestCase):
    def test_runtime_delivery(self):
        import tempfile
        import struct
        import json
        from bluejay_kpas import Receiver
        def frame(raw):
            return struct.pack("<BBHHH", 2, 0, 0x1234, 96, 0) + raw
        with tempfile.TemporaryDirectory() as d:
            directory = pathlib.Path(d) / "alerts"
            receiver = Receiver(str(directory))
            self.assertFalse(receiver.accept(b"bad"))
            self.assertTrue(receiver.accept(frame(page("둘째", number=2, total=2))))
            self.assertFalse(directory.exists())
            self.assertTrue(receiver.accept(frame(page("첫째", number=1, total=2))))
            files = list(directory.glob("*.json"))
            self.assertEqual(len(files), 1)
            self.assertEqual(json.loads(files[0].read_text())["text"], "첫째둘째")
            receiver.accept(frame(page("첫째", number=1, total=2)))
            receiver.accept(frame(page("둘째", number=2, total=2)))
            self.assertEqual(len(list(directory.glob("*.json"))), 1)


class NotificationTests(unittest.TestCase):
    def test_poll_once_and_escape(self):
        import json
        import runpy
        import tempfile
        root = pathlib.Path(__file__).resolve().parents[3]
        poll = runpy.run_path(str(root / "device/testing/bluejay-modem/bluejay-kpas-notify"))["poll"]
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "test.json").write_text(json.dumps({"text": "대피 <안내>"}))
            seen, sent = set(), []
            import time
            poll(d, seen, time.time(), sent.append)
            poll(d, seen, time.time(), sent.append)
            self.assertEqual(sent, ["대피 &lt;안내&gt;"])


if __name__ == "__main__":
    unittest.main()
