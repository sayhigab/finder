import unittest
from fractions import Fraction
from finder_audit.video_frame_preflight import event_review_indices, parse_framehash, sample_at, summarize

class VideoFramePreflightTests(unittest.TestCase):
    def test_source_counts_and_no_frame_independence(self):
        records=[(0,'a'*64),(1,'b'*64),(3,'b'*64),(5,'c'*64)]
        hashes=[(0,0),(0,1),(2,0),((1<<64)-1,(1<<64)-1)]
        got=summarize(records,Fraction(1,2),hashes)
        self.assertEqual(got['all_decoded']['decoded_exact_distinct'],3)
        self.assertEqual(got['all_decoded']['perceptual_candidate_pairs']['either'],3)
        self.assertEqual(got['all_decoded']['source_clip_groups'],1)
        self.assertEqual(got['adjacent_candidate_pairs']['both'],2)
        self.assertEqual(sample_at(records,Fraction(1,2),[0,1,2,3]),[0,2,3])
        with self.assertRaises(ValueError): summarize(records,Fraction(1,2),hashes[:-1])

    def test_pts_validation(self):
        raw='#tb 0: 1/30\n0,0,0,1,100,'+'a'*64+'\n0,2,2,1,100,'+'b'*64
        self.assertEqual(parse_framehash(raw)[0],Fraction(1,30))
        with self.assertRaises(ValueError):parse_framehash(raw+'\n0,1,1,1,100,'+'c'*64)

    def test_event_codes_are_frames_not_decimal_seconds(self):
        pts = list(range(480))
        got = event_review_indices(pts, Fraction(1,30), 30,
                                   "08:00", "08:04", [-60,-15,0,15,60], "01:00")
        self.assertEqual(got, {"document_index":30, "event_start_index":240,
                              "event_end_index_inclusive":244,
                              "review_indices":[180,225,240,255,300],
                              "samples_within_event":1})
        other = event_review_indices([512*i for i in pts], Fraction(1,15360), 30,
                                     "08:00", "08:08", [0,8,9], "01:00")
        self.assertEqual(other["samples_within_event"],2)
        self.assertEqual(other["event_end_index_inclusive"],248)

    def test_event_review_does_not_snap_or_mix_document_frame(self):
        pts = list(range(480))
        def call(**changes):
            args=dict(pts=pts,timebase=Fraction(1,30),fps=30,start="08:00",
                      end="08:04",offsets=[-60,0,60],document="01:00")
            return event_review_indices(**(args|changes))
        for changes in ({"end":"08.04"},{"end":"08:30"},{"end":"07:29"},
                        {"end":"16:00"},{"document":"08:04"},{"document":"06:00"},
                        {"offsets":[0,0]},{"offsets":[0,-1]},{"offsets":[-1,1]},
                        {"offsets":[-241,0]},{"offsets":[0,240]},
                        {"offsets":[False,0]},{"fps":29.97},{"fps":True},
                        {"pts":pts[1:]},{"pts":pts[:240]+pts[241:]},
                        {"pts":pts[:240]+[239]+pts[241:]},
                        {"timebase":Fraction(1,29)}):
            with self.subTest(changes=str(changes)[:100]), self.assertRaises(ValueError):
                call(**changes)

    def test_seekable_snapshot_for_trailing_mp4_metadata(self):
        import hashlib
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from finder_audit.video_frame_preflight import run
        if shutil.which('ffmpeg') is None:
            self.skipTest('FFmpeg not available')
        protocols = subprocess.run(['ffmpeg','-hide_banner','-protocols'],
                                   capture_output=True, check=True, text=True).stdout
        if '  fd\n' not in protocols:
            self.skipTest('FFmpeg fd protocol not available')
        with tempfile.TemporaryDirectory() as td:
            slow, fast = Path(td)/'trailing.mp4', Path(td)/'fast.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                            'testsrc2=size=48x32:rate=10','-t','1','-an',
                            '-c:v','mpeg4','-threads','1',str(slow)],check=True,capture_output=True)
            subprocess.run(['ffmpeg','-v','error','-i',str(slow),'-map','0:v:0',
                            '-c','copy','-movflags','faststart',str(fast)],check=True,capture_output=True)
            a,b=slow.read_bytes(),fast.read_bytes()
            # Validate the actual test fixture has the two opposite layouts.
            self.assertLess(a.index(b'mdat'),a.index(b'moov'))
            self.assertLess(b.index(b'moov'),b.index(b'mdat'))
            left=run(slow,hashlib.sha256(a).hexdigest())
            right=run(fast,hashlib.sha256(b).hexdigest())
            self.assertEqual(left['analysis'],right['analysis'])
            self.assertEqual(left['analysis']['all_decoded']['rows'],10)
            self.assertFalse(left['audio_used'])
            self.assertFalse(left['independence_certified'])
            with self.assertRaises(ValueError): run(slow, '0'*64)

    def test_decoder_gets_only_pinned_seekable_snapshot_and_local_protocols(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from finder_audit.video_frame_preflight import run, SIZE
        class Result:
            def __init__(self,stdout): self.stdout=stdout
        raw=b'fixture bytes'
        records=b'#tb 0: 1/30\n0,0,0,1,100,'+b'a'*64+b'\n'
        calls=[]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'external.mp4';path.write_bytes(raw)
            def decoder(args,**kwargs):
                stream=kwargs['stdin'];self.assertTrue(stream.seekable())
                self.assertEqual(stream.tell(),0);self.assertEqual(stream.read(),raw)
                self.assertEqual(args[args.index('-protocol_whitelist')+1],'fd,pipe')
                self.assertEqual(args[args.index('-i')+1],'fd:')
                self.assertIn('-an',args);self.assertIn('-xerror',args)
                self.assertNotIn(str(path),args)
                calls.append(stream)
                # Even if the caller file changes after the pin is verified,
                # the next decode sees the same seekable verified snapshot.
                path.write_bytes(b'replaced input')
                return Result(records if 'framehash' in args else bytes(SIZE[0]*SIZE[1]*3))
            with patch('finder_audit.video_frame_preflight.subprocess.run',side_effect=decoder):
                result=run(path,hashlib.sha256(raw).hexdigest())
            self.assertEqual(len(calls),2);self.assertIs(calls[0],calls[1])
            self.assertTrue(calls[0].closed)
            self.assertEqual(result['analysis']['all_decoded']['rows'],1)
