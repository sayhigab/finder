"""Pinned external original-frame challenge; select labels before decoding photos."""
import argparse
from collections import Counter, defaultdict
import hashlib
from io import BytesIO
import json
from pathlib import Path
import time
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from finder_audit.near_duplicates import difference_hash
from finder_audit.species_engine import LABELS, load_head, load_backbone, pooled_encoder, open_rgb
from finder_audit.species_localization import load_spatial, spatial_encoder, pixel_crop
from species_gate_media import screen
from species_pilot_media import inspect_image
from species_pilot_selection import digest
from species_localization_train import load_training

REV="38f975bbf735a56e3f00b9e8d22a6a2f450d564d"
SHARDS=(
    (351558654,"c758d9546cbb8e5f513433feb5b3571108bbfe5a3eb6a92bf976e03e42f8d7cb"),
    (325788798,"35f39af09879cc2022c8e74d9836f6a7bd0985a10776ec110fd395e200c803a5"),
    (316707565,"afca41588ef0f02dffa1b3dc86bae43e8a3668f08209869b5a4893166afc8c69"),
)
TARGETS={"Tepezcuintle":("cuniculus paca",30),"Pizote":("nasua narica",30),
         "ZorroPelon":("didelphis marsupialis",15)}
EXPECTED={"Tepezcuintle":148,"Pizote":149,"ZorroPelon":141}
SEED="finder-localization-costa-v1"
PINS={"localizer":"c653ea202840ad2d12ee3b03076a013000caba4152aaf0baddceffdb6d570b89",
      "full_head":"039e0a72ab3632f3399ef16c977981246ea66d0aed7de7f3100fa21e136b1cc6",
      "crop_head":"dd9d1f192ffba1ea625c6ec589d5bd1c203722955d21f874ad449371b0bbd3dc"}
# This constant is pinned in a separate pre-media selection commit.
PIN="3ef9d7ed9c2000a700737901c93e2eebabf54acdd3b46874e332107b12e99190"
MAX_BYTES=20*1024*1024
MAX_PIXELS=40_000_000


def json_write(path,data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n")


def rank(label,shard,row):
    return hashlib.sha256(json.dumps([SEED,label,shard,row],separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def shards(root):
    import pyarrow.parquet as pq
    for no,(size,sha) in enumerate(SHARDS):
        path=root/f"test-{no:05d}-of-00003.parquet"
        if path.stat().st_size!=size or digest(path)!=sha:
            raise ValueError("Source shard size or digest mismatch")
        yield no,pq.ParquetFile(path)


def metadata_labels(p):
    if tuple(p.schema_arrow.names)!=("image","label"):
        raise ValueError("Unexpected parquet columns")
    meta=json.loads(p.schema_arrow.metadata[b"huggingface"])
    return meta["info"]["features"]["label"]["names"]


def choose(source):
    candidates=defaultdict(list)
    n=0
    for shard,p in shards(source):
        names=metadata_labels(p)
        labels=p.read(columns=["label"])["label"].to_pylist()
        n+=len(labels)
        for row,num in enumerate(labels):
            if type(num) is not int or not 0<=num<len(names):
                raise ValueError("Invalid source class number")
            label=names[num]
            if label in TARGETS:
                candidates[label].append({"source_label":label,"label":TARGETS[label][0],"shard":shard,"row":row})
    if n!=1785 or {k:len(v) for k,v in candidates.items()}!=EXPECTED:
        raise ValueError("Source support differs from provider test counts")
    selected=[]
    for label,(_,quota) in TARGETS.items():
        selected.extend(sorted(candidates[label],key=lambda r:rank(label,r["shard"],r["row"]))[:quota])
    return selected


def select(source,output):
    rows=choose(source)
    output.mkdir()
    f=output/"selection.json";json_write(f,rows)
    summary={"revision":REV,"selection_sha256":digest(f),"source_test_rows":1785,
             "source_label_counts":EXPECTED,"selected":dict(Counter(r["label"] for r in rows))}
    json_write(output/"summary.json",summary)
    print(json.dumps(summary,indent=2))


def load_selection(path):
    if PIN is None or digest(path)!=PIN:
        raise ValueError("Selection not locked or changed")
    return json.loads(path.read_text())


def hash_image(path):
    if not 0<path.stat().st_size<=MAX_BYTES:
        raise ValueError("Image size outside limits")
    with Image.open(path) as im:
        if im.format not in {"JPEG","PNG","MPO"} or im.width*im.height>MAX_PIXELS:
            raise ValueError("Image format/dimensions outside limits")
        rgb=im.convert("RGB")
        px=hashlib.sha256(f"{im.width}x{im.height}:".encode()+rgb.tobytes()).hexdigest()
    return {"file_sha256":digest(path),"pixel_sha256":px}


def materialize(source,selection,output):
    rows=load_selection(selection)
    output.mkdir();photos=output/"photos";photos.mkdir()
    evidence=[{"status":"unavailable"} for _ in rows]
    for shard,p in shards(source):
        names=metadata_labels(p);start=0
        for group in range(p.num_row_groups):
            n=p.metadata.row_group(group).num_rows
            chosen=[(i,r) for i,r in enumerate(rows) if r["shard"]==shard and start<=r["row"]<start+n]
            if chosen:
                table=p.read_row_group(group,columns=["image","label"])
                for i,r in chosen:
                    local=r["row"]-start
                    if names[table["label"][local].as_py()]!=r["source_label"]:
                        raise ValueError("Selected row label changed")
                    raw=table["image"][local].as_py()["bytes"]
                    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES:
                        continue
                    path=photos/f"{i+1:04d}.jpg"
                    path.write_bytes(raw)
                    try:
                        evidence[i]={"hashes":hash_image(path)}
                    except (ValueError,OSError):
                        path.unlink()
                del table
            start+=n
    json_write(output/"hashes.json",{"selection_sha256":PIN,"evidence":evidence})
    # Private contact sheets: no scores, filenames, or source locations.
    target=output/"contact";target.mkdir()
    for start in range(0,len(rows),12):
        sheet=Image.new("RGB",(1440,1080),"#202020");draw=ImageDraw.Draw(sheet)
        for j,r in enumerate(rows[start:start+12]):
            i=start+j
            x,y=(j%3)*480,(j//3)*270
            draw.text((x+4,y+3),f"{i+1} {r['label']}",fill="white")
            if "hashes" in evidence[i]:
                rgb=open_rgb(photos/f"{i+1:04d}.jpg")
                rgb.thumbnail((472,242))
                sheet.paste(rgb,(x,y+25))
            else:
                draw.text((x+4,y+25),"Unavailable",fill="white")
        sheet.save(target/f"{start+1:04d}.jpg",quality=85)


def within_exclusions(hashes,ordinals,paths):
    exact=set()
    for key in ("file_sha256","pixel_sha256"):
        groups=defaultdict(list)
        for h,i in zip(hashes,ordinals):
            groups[h[key]].append(i)
        exact.update(i for g in groups.values() if len(g)>1 for i in g)
    dh=[]
    for path in paths:
        with Image.open(path) as im:
            dh.append(difference_hash(im))
    pairs=[(i,j) for i in range(len(dh)) for j in range(i) if (dh[i]^dh[j]).bit_count()<=6]
    return exact,{ordinals[k] for pair in pairs for k in pair},len(pairs)


def score_metrics(rows,full,crop):
    out={}
    for key,probs in (("full",full),("crop",crop)):
        stats={}
        for name in TARGETS:
            label=TARGETS[name][0]
            selected=[p for r,p in zip(rows,probs) if r["label"]==label]
            if not selected:
                stats[label]={"n":0};continue
            p=np.stack(selected)
            rank_idx=np.argsort(-p,axis=1,kind="stable")
            s={"n":len(p),"ranked_first":dict(Counter(LABELS[i] for i in rank_idx[:,0])),
               "top_score_median":float(np.median(p.max(axis=1))),
               "top_score_max":float(p.max()),
               "score_at_least":{str(t):int((p.max(axis=1)>=t).sum()) for t in (.5,.8,.9,.95)}}
            if label in LABELS:
                s.update(top1=int((rank_idx[:,0]==LABELS.index(label)).sum()),
                         top3=int((rank_idx[:,:3]==LABELS.index(label)).any(axis=1).sum()))
            stats[label]=s
        out[key]=stats
    known=[i for i,r in enumerate(rows) if r["label"] in LABELS]
    counts=Counter()
    for i in known:
        a=LABELS[int(np.argmax(full[i]))]==rows[i]["label"]
        b=LABELS[int(np.argmax(crop[i]))]==rows[i]["label"]
        counts[("full_correct" if a else "full_wrong")+"/"+("crop_correct" if b else "crop_wrong")]+=1
    out["paired_known_top1"]=dict(counts)
    return out


def evaluate(a):
    rows=load_selection(a.selection)
    hashes_file=a.media/"hashes.json"
    h=json.loads(hashes_file.read_text())
    review=json.loads(a.review.read_text())
    if (h["selection_sha256"]!=PIN or review["selection_sha256"]!=PIN or
            review["hashes_sha256"]!=digest(hashes_file) or review["completed_before_predictions"] is not True):
        raise ValueError("Review unbound")
    decisions=review["photo_decisions"];evidence=h["evidence"]
    if len(decisions)!=len(rows) or len(evidence)!=len(rows):
        raise ValueError("Incomplete review")
    avail=[i for i,e in enumerate(evidence) if "hashes" in e]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in avail]
    ext=[hash_image(p) for p in paths]
    if ext!=[evidence[i]["hashes"] for i in avail]:
        raise ValueError("Changed media")
    allowed={"visible_annotated_animal_no_person","unclear_or_obscured",
             "possible_label_mismatch","multiple_animals","person_or_privacy_concern","unavailable"}
    if any(d not in allowed or (d=="unavailable")!=(i not in avail) for i,d in enumerate(decisions)):
        raise ValueError("Unresolved decision or availability mismatch")
    tr,tp,keep,_=load_training(a.train_selection,a.train_media,a.train_review)
    trainrows=[tr[i] for i in keep];trainpaths=[tp[i] for i in keep]
    trainhashes=[inspect_image(p,r) for p,r in zip(trainpaths,trainrows)]
    if len(trainrows)!=136:
        raise ValueError("Training support mismatch")
    cross=screen(trainrows+[{"split":"external"} for _ in avail],trainpaths+paths,trainhashes+ext)
    if not cross["complete"] or cross["cross_pairs"]!=len(trainrows)*len(avail):
        raise ValueError("Incomplete cross-source screen")
    cross_ex={avail[j-len(trainrows)-1] for pair in cross["pairs"] for j in pair if j>len(trainrows)}
    exact,near,npairs=within_exclusions(ext,avail,paths)
    excluded=cross_ex|exact|near
    retained=[i for i in avail if decisions[i]=="visible_annotated_animal_no_person" and i not in excluded]
    a.output.mkdir()
    sf=a.output/"private-screen.json"
    json_write(sf,{"selection_sha256":PIN,"review_sha256":digest(a.review),"screen":cross,
                   "cross_excluded":sorted(cross_ex),"within_exact":sorted(exact),"within_dhash":sorted(near)})
    for name,sha in PINS.items():
        if digest(getattr(a,name))!=sha:
            raise ValueError("Frozen model hash mismatch")
    model=load_backbone(a.backbone)
    pool=pooled_encoder(model);spatial=spatial_encoder(model)
    loc=load_spatial(a.localizer);full=load_head(a.full_head);crop=load_head(a.crop_head)
    full_scores=[];crop_scores=[]
    start=time.perf_counter()
    for i in retained:
        rgb=open_rgb(a.media/"photos"/f"{i+1:04d}.jpg")
        proposal=loc.propose(spatial(rgb))
        full_scores.append(full.scores(pool(rgb)))
        crop_scores.append(crop.scores(pool(pixel_crop(rgb,proposal["box_xyxy_normalized"]))))
    result={"selection_sha256":PIN,"review_sha256":digest(a.review),"screen_sha256":digest(sf),
            "source_revision":REV,"model_pins":PINS,"selected":len(rows),"available":len(avail),
            "review_counts":dict(Counter(decisions)),"reviewed_by_label":dict(Counter(rows[i]["label"] for i,d in enumerate(decisions) if d=="visible_annotated_animal_no_person")),
            "retained_by_label":dict(Counter(rows[i]["label"] for i in retained)),
            "cross_pairs":cross["cross_pairs"],"cross_exact_groups":cross["exact_cross_groups"],
            "cross_dhash_pairs":cross["dhash_candidates"],"cross_sift_pairs":cross["geometry_candidates"],
            "cross_union":len(cross["pairs"]),"cross_excluded_endpoints":len(cross_ex),
            "within_exact_excluded":len(exact),"within_dhash_pairs":npairs,"within_dhash_excluded":len(near),
            "elapsed_seconds":time.perf_counter()-start,"metrics":score_metrics([rows[i] for i in retained],full_scores,crop_scores),
            "threshold":None,"automatic_identifications":0,"source_event_ids_available":False,"source_boxes_available":False}
    json_write(a.output/"metrics.json",result)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sp=p.add_subparsers(dest="action",required=True)
    for action,fields in (("select",("source","output")),("materialize",("source","selection","output")),
                          ("evaluate",("selection","media","review","train-selection","train-media","train-review","localizer","full-head","crop-head","backbone","output"))):
        sub=sp.add_parser(action)
        for name in fields:
            sub.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if a.action=="select":
        select(a.source,a.output)
    elif a.action=="materialize":
        materialize(a.source,a.selection,a.output)
    else:
        evaluate(a)
