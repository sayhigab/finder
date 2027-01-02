"""Bounded, development-only frame redundancy screen on a single video source.

Exact decoded picture bytes and perceptual scene hashes answer different
questions. Neither certifies independent capture events or fish identities.
No audio is decoded and no frames, paths or per-frame hashes are emitted.
"""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from PIL import Image
from .near_duplicates import difference_hash, perceptual_hash

MAX_BYTES = 10 * 1024 * 1024
MAX_FRAMES = 2000
SIZE = (320, 180)
THRESHOLD = 6
TIMES = (2, 7, 12, 17, 22, 27)
SHA = re.compile(r"[0-9a-f]{64}")


def parse_framehash(raw):
    timebase = None
    records = []
    for line in raw.splitlines():
        if line.startswith('#tb 0: '):
            if timebase is not None:
                raise ValueError('Repeated timebase')
            timebase = Fraction(line.removeprefix('#tb 0: '))
        elif not line.startswith('#'):
            fields = [p.strip() for p in line.split(',')]
            if len(fields) != 6 or fields[0] != '0' or SHA.fullmatch(fields[-1]) is None:
                raise ValueError('Invalid decoded frame record')
            pts = int(fields[2])
            if len(records) >= MAX_FRAMES or (records and pts <= records[-1][0]):
                raise ValueError('Invalid or unbounded frame timestamps')
            records.append((pts, fields[-1]))
    if not records or timebase is None or timebase <= 0 or records[0][0] < 0:
        raise ValueError('Missing frame metadata')
    return timebase, records


def sample_at(records, timebase, seconds):
    indices = []
    for second in seconds:
        idx = next((i for i,(pts,_) in enumerate(records) if pts * timebase >= second), None)
        if idx is not None and (not indices or indices[-1] != idx):
            indices.append(idx)
    return indices


def event_review_indices(pts, timebase, fps, start, end, offsets, document):
    """Map explicit SS:FF codes to exact presentation indices, not timestamps.

    This is a review plan, not a species annotation. End is inclusive as
    declared by the caller. Integral, zero-based, constant frame rate only;
    missing frames or a timecode that would need snapping fail closed.
    The documentary frame is returned separately and must never be treated as
    an event sample (for example, a title card containing the species name).
    """
    if type(fps) is not int or not 1 <= fps <= 100:
        raise ValueError("Integral frame rate required")
    if not isinstance(timebase, Fraction) or timebase <= 0:
        raise ValueError("Positive rational timebase required")
    if not isinstance(pts, (tuple, list)) or not 1 <= len(pts) <= MAX_FRAMES:
        raise ValueError("Bounded presentation timeline required")
    if any(type(p) is not int or p * timebase != Fraction(i, fps)
           for i, p in enumerate(pts)):
        raise ValueError("Exact zero-origin constant-rate timeline required")

    def parse(code):
        if not isinstance(code, str) or re.fullmatch(r"[0-9]{2}:[0-9]{2}", code) is None:
            raise ValueError("Explicit SS:FF timecode required")
        seconds, frame = (int(x) for x in code.split(":"))
        if frame >= fps:
            raise ValueError("Frame number outside this frame rate")
        return seconds * fps + frame

    a, b, title = parse(start), parse(end), parse(document)
    if not 0 <= a <= b < len(pts) or not 0 <= title < len(pts):
        raise ValueError("Event or document time outside timeline")
    if (not isinstance(offsets, (tuple, list)) or not 1 <= len(offsets) <= 32
            or any(type(o) is not int for o in offsets)
            or sorted(set(offsets)) != list(offsets) or 0 not in offsets):
        raise ValueError("Sorted unique integral offsets including zero required")
    samples = [a + o for o in offsets]
    if samples[0] < 0 or samples[-1] >= len(pts):
        raise ValueError("Review sample outside timeline")
    if title in samples or a <= title <= b:
        raise ValueError("Document frame must stay separate from event")
    return {"document_index": title, "event_start_index": a,
            "event_end_index_inclusive": b, "review_indices": samples,
            "samples_within_event": sum(a <= i <= b for i in samples)}


def summarize(records, timebase, hashes):
    if len(hashes) != len(records) or not records or len(records)>MAX_FRAMES:
        raise ValueError('Decoded frame streams differ')
    def report(indices):
        candidates = Counter()
        for i,j in combinations(indices, 2):
            a,b = hashes[i],hashes[j]
            d = (a[0]^b[0]).bit_count() <= THRESHOLD
            p = (a[1]^b[1]).bit_count() <= THRESHOLD
            candidates['dhash'] += int(d)
            candidates['phash'] += int(p)
            candidates['either'] += int(d or p)
            candidates['both'] += int(d and p)
        decoded = [records[i][1] for i in indices]
        n = len(indices)
        return {'rows':n, 'decoded_exact_distinct':len(set(decoded)),
                'pairs':n*(n-1)//2, 'perceptual_candidate_pairs':dict(sorted(candidates.items())),
                'source_clip_groups':int(n>0)}
    all_indices = list(range(len(records)))
    one_hz = sample_at(records, timebase, range(int(records[-1][0]*timebase)+1))
    sparse = sample_at(records, timebase, TIMES)
    adjacent = Counter()
    for a,b in zip(hashes, hashes[1:]):
        d = (a[0]^b[0]).bit_count() <= THRESHOLD
        p = (a[1]^b[1]).bit_count() <= THRESHOLD
        adjacent['dhash'] += int(d)
        adjacent['phash'] += int(p)
        adjacent['either'] += int(d or p)
        adjacent['both'] += int(d and p)
    return {'all_decoded':report(all_indices), 'first_at_or_after_each_second':report(one_hz),
            'fixed_sparse_seconds':report(sparse), 'adjacent_pairs':len(records)-1,
            'adjacent_candidate_pairs':dict(sorted(adjacent.items())),
            'pts_gap_ticks':{str(k):v for k,v in sorted(Counter(b[0]-a[0] for a,b in zip(records,records[1:])).items())}}


def run(path, expected_sha):
    with path.open('rb') as f:
        data = f.read(MAX_BYTES+1)
    if not 0<len(data)<=MAX_BYTES or hashlib.sha256(data).hexdigest()!=expected_sha:
        raise ValueError('Source pin mismatch')
    # A pipe has no random access: MP4 with its metadata after the media
    # payload can fail or decode only a fragment. Give FFmpeg a seekable
    # descriptor to an owner-only, anonymous/auto-deleted snapshot of the
    # exact pinned bytes, not the mutable caller path. No file or network
    # URL is permitted to the decoder. Only video is decoded, never audio.
    # FFmpeg must support its fd protocol (verified with modern FFmpeg).
    common=['ffmpeg','-v','error','-xerror','-protocol_whitelist','fd,pipe',
            '-i','fd:','-map','0:v:0','-an','-frames:v',str(MAX_FRAMES+1),'-threads','1']
    with tempfile.TemporaryFile(mode='w+b') as snapshot:
        if snapshot.write(data) != len(data):
            raise ValueError('Incomplete video snapshot')
        snapshot.flush()
        snapshot.seek(0)
        raw=subprocess.run(common+['-fps_mode','passthrough','-f','framehash','-hash','sha256','pipe:1'],stdin=snapshot,capture_output=True,check=True,timeout=90).stdout.decode('ascii')
        timebase,records=parse_framehash(raw)
        snapshot.seek(0)
        output=subprocess.run(common+['-vf',f'scale={SIZE[0]}:{SIZE[1]}','-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdin=snapshot,capture_output=True,check=True,timeout=90).stdout
    stride=SIZE[0]*SIZE[1]*3
    if len(output)!=len(records)*stride:
        raise ValueError('Frame count differs between decoders')
    hashes=[]
    for i in range(0,len(output),stride):
        im=Image.frombytes('RGB',SIZE,output[i:i+stride])
        hashes.append((difference_hash(im),perceptual_hash(im)))
    return {'schema':'finder-video-redundancy-preflight-v1','source_sha256':expected_sha,
            'perceptual_size':list(SIZE),'threshold':THRESHOLD,'timebase':str(timebase),
            'fixed_sparse_seconds':list(TIMES),'decoded_content_only':True,'audio_used':False,
            'analysis':summarize(records,timebase,hashes),'identity_verified':False,
            'independence_certified':False,'model_eligible':False,'training_performed':False,
            'scientific_validation':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--video',type=Path,required=True);p.add_argument('--sha256',required=True)
    a=p.parse_args(argv)
    try: result=run(a.video,a.sha256)
    except (ValueError,OSError,UnicodeError,subprocess.SubprocessError):
        print('Video preflight blocked: invalid input or decoder.',file=sys.stderr);return 2
    print(json.dumps(result,sort_keys=True,indent=2));return 0


if __name__=='__main__': raise SystemExit(main())
