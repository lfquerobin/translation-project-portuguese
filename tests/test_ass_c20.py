import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None

AV = runpy.run_path(str(Path(__file__).resolve().parents[1] / "src/translation_project/audiovisual.py"))
ASS = """[Script Info]
PlayResX: 64
PlayResY: 40
[V4+ Styles]
Format: Name, Fontname, Fontsize, Alignment
Style: Mask,Arial,12,7
Style: Label,Arial,12,5
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 5,0:00:00.00,0:00:00.12,Label,,0,0,0,,{\\pos(20,20)}ABC
"""


class C20(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.safe = ASS.replace('20,20', '20,35')
        self.plan = dict(pts_ms=[0, 40, 80], end_ms=120, first_frame=0, fps=[25, 1],
                         mask_style='Mask', origin=[2, 2], moving=True,
                         licenses=[dict(kind=k, name=k, source='test', license='test',
                                        terms='Synthetic data for testing', commercial=True,
                                        delivery='external') for k in ('font', 'code')])
        self.output = self.base/'out.ass'

    def invoke(self):
        args = ['interface-c20', str(self.base/'labels.ass'), str(self.output),
                '--plan', str(self.base/'plan.json'), '--fallback', str(self.base/'safe.ass'),
                '--layout', str(self.base/'layout.json')]
        for name, data in [('labels.ass', ASS), ('safe.ass', self.safe),
                           ('plan.json', json.dumps(self.plan)),
                           ('layout.json', json.dumps(AV['layout_profile']('advanced')))]:
            (self.base/name).write_text(data, encoding='utf8')
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(AV['main'](args), 0)
        return out.getvalue().strip()

    def test_no_tracking(self):
        self.assertEqual(self.invoke(), 'C20:fallback:no-tracking')
        self.assertEqual(self.output.read_text('utf-8-sig'), self.safe)
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_contract(self):
        for field, bad in [('licenses', []), ('pts_ms', [0, 30, 80]), ('end_ms', 200)]:
            before = self.plan[field]
            self.plan[field] = bad
            with self.assertRaises(SystemExit):
                self.invoke()
            self.plan[field] = before
        self.safe = self.safe.replace('ABC', 'XYZ')
        with self.assertRaises(SystemExit):
            self.invoke()
        self.assertFalse(self.output.exists())

    def images(self, conflict=False):
        img = np.full((20, 32, 3), 120, 'uint8')
        mask = np.zeros(img.shape[:2], 'uint8')
        mask[7:10, 12:15] = 255
        for key, arr in [('frames', img), ('masks', mask), ('protect', mask if conflict else mask*0)]:
            (self.base/key).mkdir()
            for n in range(1, 4):
                (self.base/key/f'{n:03}.png').write_bytes(cv2.imencode('.png', arr)[1].tobytes())

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_hold_and_holes(self):
        self.images()
        self.plan['moving'] = False
        self.assertEqual(self.invoke(), 'C20:spatial')
        text = self.output.read_text('utf-8-sig')
        self.assertEqual(text.count('Dialogue: 0,'), 1)
        self.assertIn('m12 7l15 7 15 10 12 10', text)
        self.assertIn('0:00:00.12,Mask', text)
        paths = AV['c20_rectangles'](np.array([[1, 0, 1], [1, 0, 1]]))
        self.assertEqual(paths[1].count('m'), 2)

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_guard(self):
        self.images(True)
        self.plan['moving'] = False
        self.assertEqual(self.invoke(), 'C20:fallback:protected')

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_motion(self):
        self.images()
        self.plan['references'] = [[dict(index=j, map=[[1, 0, (j-i)*5], [0, 1, 0]])
                                    for j in range(3) if j != i] for i in range(3)]
        self.assertEqual(self.invoke(), 'C20:temporal')

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_missing_detail(self):
        self.images()
        self.plan['references'] = [[dict(index=j, map=[[1, 0, 0], [0, 1, 0]])
                                    for j in range(3) if j != i] for i in range(3)]
        self.assertEqual(self.invoke(), 'C20:fallback:coverage')

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_invalid_alignment(self):
        for ref in [dict(index=0, map=[[1, 0, 2], [0, 1, 0]]),
                    dict(index=1, map=[[1, 0, 2], [0, 0, 0]])]:
            with self.assertRaises(ValueError):
                AV['c20_references']({'references': [[ref], []]}, 2)

    @unittest.skipUnless(cv2, 'OpenCV')
    def test_cut_and_unrelated_frames(self):
        self.images()
        for i in (2, 3):
            (self.base/'frames'/f'{i:03}.png').write_bytes(
                cv2.imencode('.png', np.zeros((20, 32, 3), 'uint8'))[1].tobytes())
        self.plan['references'] = [[dict(index=j, map=[[1, 0, (j-i)*5], [0, 1, 0]])
                                    for j in range(3) if j != i] for i in range(3)]
        self.assertEqual(self.invoke(), 'C20:fallback:registration')
        self.assertEqual(self.output.read_text('utf-8-sig'), self.safe)
