"""Private review of every unresolved candidate from the locked Karoo cohort."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw

from finder_audit.near_duplicates import difference_hash
from finder_audit.provenance import stable_digest
from karoo_event_materialize import locked, local_path, MAX_FILE, MAX_TOTAL
from karoo_temporal import THRESHOLDS

CATEGORIES = ("distinct_visible_content", "shared_background_limited_subject", "ambiguous")
LOCKED_CLOCK_SHA = "5f0baa82cd8edb581ae19300e327ef39bfe33149c858df36a08ce1488dbe8229"
REFERENCE = Path(__file__).with_name("KAROO_EVENT_METRICS.json")


def candidates(hashes):
    return sorted(((a_hash ^ b_hash).bit_count(), a, b)
                  for a, a_hash in enumerate(hashes)
                  for b, b_hash in enumerate(hashes[a+1:], a+1)
                  if a // 3 != b // 3 and (a_hash ^ b_hash).bit_count() <= 6)


def verified_candidates(directory, make_thumbs=False):
    reference = json.loads(REFERENCE.read_text())["preflight"]
    if json.loads((directory/"preflight.json").read_text()) != reference:
        raise ValueError("Original preflight differs")
    selected = locked(directory)
    hashes, pixels, dhashes, thumbs = [], [], [], []
    size = 0
    for i, event in enumerate(selected):
        for j, frame in enumerate(event["frames"]):
            path = local_path(directory, i, j)
            n = path.stat().st_size
            size += n
            if not 0 < n <= MAX_FILE or size > MAX_TOTAL:
                raise ValueError("Source size budget exceeded")
            raw = path.read_bytes()
            if len(raw) != n:
                raise ValueError("Source changed while reading")
            hashes.append(hashlib.sha256(raw).hexdigest())
            with Image.open(BytesIO(raw)) as source:
                if (source.format != "JPEG" or source.size != (frame["width"], frame["height"])
                        or source.width * source.height > 40_000_000
                        or getattr(source, "n_frames", 1) != 1 or source.getexif().get(274, 1) != 1):
                    raise ValueError("Unexpected source geometry")
                rgb = source.convert("RGB")
                pixels.append(hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest())
                dhashes.append(difference_hash(rgb))
                if make_thumbs:
                    thumb = rgb.crop((0, 0, rgb.width, rgb.height * 9 // 10))
                    thumb.thumbnail((650, 400))
                    thumbs.append(thumb)
    pairs = candidates(dhashes)
    if (size != reference["total_bytes"] or len(pixels) != reference["frames"]
            or len(set(pixels)) != reference["unique_decoded_pixels"]
            or stable_digest(hashes) != reference["ordered_byte_hash_digest"]
            or stable_digest(pixels) != reference["ordered_pixel_hash_digest"]
            or len(pairs) != reference["candidate_count"]
            or any(selected[a//3]["location"] != selected[b//3]["location"] for _,a,b in pairs)
            or sum(selected[a//3]["split"] != selected[b//3]["split"] for _,a,b in pairs)
            != reference["cross_partition_candidates"]):
        raise ValueError("Locked source or candidate fingerprint differs")
    return selected, pairs, thumbs


def prepare(directory):
    _, pairs, thumbs = verified_candidates(directory, make_thumbs=True)
    output = directory/"private-candidate-review"
    output.mkdir(exist_ok=False)
    for start in range(0, len(pairs), 3):
        page = Image.new("RGB", (1320, 3*438), "white")
        draw = ImageDraw.Draw(page)
        for offset, (_, a, b) in enumerate(pairs[start:start+3]):
            y = offset*438
            draw.text((12,y+5), f"Candidate {start+offset+1}", fill="black")
            for side, item in enumerate((a,b)):
                thumb = thumbs[item]
                page.paste(thumb, (side*660+(660-thumb.width)//2, y+30))
        page.save(output/f"sheet-{start//3+1:02d}.jpg", quality=92)
    (output/"queue.json").write_text(json.dumps({"candidate_digest":stable_digest(pairs),
        "decisions":[{"candidate":i+1,"observation":None} for i in range(len(pairs))]}, indent=2)+"\n")


def checked_decisions(document, pairs):
    if document.get("candidate_digest") != stable_digest(pairs):
        raise ValueError("Decision queue differs")
    decisions = document.get("decisions")
    if not isinstance(decisions,list) or len(decisions) != len(pairs):
        raise ValueError("All candidates must be reviewed")
    for index, row in enumerate(decisions,1):
        if (not isinstance(row,dict) or set(row) != {"candidate","observation"}
                or type(row["candidate"]) is not int or row["candidate"] != index
                or row["observation"] not in CATEGORIES):
            raise ValueError("Incomplete or invalid ordered decision list")
    return [row["observation"] for row in decisions]


def gap(a,b):
    if a["group"] != b["group"] or not a["clock_id"] or a["clock_id"] != b["clock_id"]:
        return None
    x,y = int(a["start_seconds"]),int(a["end_seconds"])
    p,q = int(b["start_seconds"]),int(b["end_seconds"])
    if min(x,p)<0 or x>y or p>q:
        raise ValueError("Invalid clock interval")
    return max(0,x-q,p-y)


def summarize(selected,pairs,observations,clock):
    frames = Counter()
    events = defaultdict(set)
    memberships = {}
    for (_,a,b), observation in zip(pairs,observations,strict=True):
        i,j = a//3,b//3
        x,y = selected[i],selected[j]
        c,d = clock[x["event"]],clock[y["event"]]
        crossing = x["split"] != y["split"]
        for e,r in ((x,c),(y,d)):
            if (e["location"] != r["group"] or
                    r["split"] != ("train" if e["split"]=="train" else "test")):
                raise ValueError("Clock membership differs")
        seconds = gap(c,d)
        scope = "cross_partition" if crossing else "same_partition"
        frames[scope,observation,seconds] += 1
        events[i,j].add(observation)
        memberships[i,j] = (scope,seconds)
    def breakdown(rows):
        return {"total":sum(n for _,_,n in rows),
                "observations":{o:sum(n for s,k,n in rows if k==o)
                    for o in sorted({k for s,k,n in rows})},
                "unknown_clock_pairs":sum(n for s,_,n in rows if s is None),
                "within_threshold":[{"seconds":t,"pairs":sum(n for s,_,n in rows if s is not None and s<=t)}
                    for t in THRESHOLDS]}
    output = {}
    for scope in ("all","cross_partition","same_partition"):
        f = [(s,o,n) for (p,o,s),n in frames.items() if scope=="all" or p==scope]
        e = [(memberships[key][1],next(iter(obs)) if len(obs)==1 else "mixed_observations",1)
             for key,obs in events.items() if scope=="all" or memberships[key][0]==scope]
        output[scope] = {"frame_pairs":breakdown(f),"event_pairs":breakdown(e)}
    return output


def aggregate(directory, decisions_path, clock_path, output):
    selected,pairs,_ = verified_candidates(directory)
    raw = decisions_path.read_bytes()
    if len(raw)>65536:
        raise ValueError("Decision file exceeds size budget")
    document = json.loads(raw)
    observations = checked_decisions(document,pairs)
    clock_raw = clock_path.read_bytes()
    if hashlib.sha256(clock_raw).hexdigest() != LOCKED_CLOCK_SHA:
        raise ValueError("Locked clock metadata differs")
    with clock_path.open(newline="",encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    clock = {row["event_id"]:row for row in rows}
    if len(rows)!=80 or len(clock)!=80:
        raise ValueError("Clock event support differs")
    result = {"schema_version":1,"scope":"locked_candidate_review",
        "candidate_digest":stable_digest(pairs),
        "decisions_sha256":hashlib.sha256(raw).hexdigest(),
        "clock_sha256":LOCKED_CLOCK_SHA,
        "reviewer":"single_assistant_visual_review",
        "display":"paired_thumbnails_bottom_ten_percent_masked",
        "counts":summarize(selected,pairs,observations,clock)}
    with output.open("x",encoding="utf-8") as f:
        f.write(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("prepare","aggregate"))
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--decisions",type=Path)
    p.add_argument("--clock",type=Path)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.stage=="prepare":
        prepare(args.directory)
    else:
        if not all((args.decisions,args.clock,args.output)):
            p.error("aggregate requires --decisions, --clock and --output")
        aggregate(args.directory,args.decisions,args.clock,args.output)
