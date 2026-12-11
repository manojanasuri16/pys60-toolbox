# Tests for py25/rjson.py and py25/adts.py (no network).
# python3 py25/tests/test_py25.py   or   python2.7 py25/tests/test_py25.py
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import adts
import rjson


def data(name):
    f = open(os.path.join(HERE, 'data', name), 'rb')
    try:
        return f.read()
    finally:
        f.close()


class TestJson(unittest.TestCase):
    def test_roundtrip(self):
        obj = {u'a': [1, -2, 3.5, True, False, None], u'b': {u'c': u'x\u00e9"\\\n/'},
               u'e': [], u'f': {}}
        self.assertEqual(rjson.loads(rjson.dumps(obj)), obj)

    def test_escapes(self):
        self.assertEqual(rjson.loads('"a\\u00e9\\/\\n\\t\\"\\\\"'), u'a\u00e9/\n\t"\\')
        self.assertEqual(rjson.loads('[1e3, -0.5, 10]'), [1000.0, -0.5, 10])
        s = rjson.loads('"\\ud83d\\ude00"')
        self.assertTrue(len(s) in (1, 2))

    def test_bytes_utf8(self):
        self.assertEqual(rjson.loads(u'{"t": "caf\u00e9"}'.encode('utf-8')), {u't': u'caf\u00e9'})

    def test_bad(self):
        for bad in ('{', '[1,', '"x', '{"a" 1}x', 'nul'):
            self.assertRaises(ValueError, rjson.loads, bad)

    def test_dumps_ascii(self):
        s = rjson.dumps({u'q': u'\u00e9\u2022'})
        self.assertEqual(s, '{"q":"\\u00e9\\u2022"}')


class TestAdts(unittest.TestCase):
    def test_matches_ffmpeg(self):
        src = data('sine_frag.m4a')
        ref = data('sine_ref.aac')
        for step in (7, 1000, 65536, len(src)):
            c = adts.Converter()
            out = []
            for i in range(0, len(src), step):
                out.append(c.feed(src[i:i + step]))
            self.assertEqual(adts.EMPTY.join(out), ref)
            self.assertEqual(c.rate, 44100)
            self.assertEqual(c.channels, 2)
            self.assertTrue(5.5 < c.seconds() < 6.5)

    def test_not_aac(self):
        c = adts.Converter()
        moov = adts.B('\x00\x00\x00\x10moov\x00\x00\x00\x08free')
        self.assertRaises(adts.AdtsError, c.feed, moov)


def id3_segment(payload):
    # ID3v2.3 with one 20-byte PRIV frame, then the ADTS payload
    body = adts.B('PRIV') + adts.B('\x00\x00\x00\x0a\x00\x00') + adts.B('\x00' * 10)
    n = len(body)
    size = adts.B(''.join([chr((n >> s) & 0x7f) for s in (21, 14, 7, 0)]))
    return adts.B('ID3\x03\x00\x00') + size + body + payload


class TestHls(unittest.TestCase):
    def test_segment(self):
        ref = data('sine_ref.aac')
        seg = id3_segment(ref)
        self.assertEqual(adts.strip_id3(seg), ref)
        frames, rate = adts.count_frames(ref)
        self.assertEqual(rate, 44100)
        self.assertTrue(frames > 10)
        self.assertRaises(adts.AdtsError, adts.count_frames, adts.B('ID3xxxxxxxxx'))


if __name__ == '__main__':
    unittest.main()
