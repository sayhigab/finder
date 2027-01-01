"""Replay source-level NOAA nominal field records; no species inference."""
import argparse
import base64
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re

from PIL import Image, ImageOps, ImageChops

TARGET = "ACANTHURUSCOERULEUS-159581"
GENUS = "ACANTHURUS-125908"
PINS = {
    "Annotation Library Tracking 2026-07-16.xlsx": "3b5033e09b91bd35663565807ac4cf7ed4a963b1368ec53cec83b205420ccc97",
    "Annotation Group Library Tracking 2026-07-17.xlsx": "a0f8114987a111b48f65f63c232cb130d3e179ef1c542be4c0a5078e62a8b31f",
    "labels_object_classifier.txt": "065c6fd100fda35a441e2152f7e1747a3b369f0c10ebca84895f959493e7c3b4",
    "labels_groupings.txt": "e02c85174432c5df5853c8e4e5fb73f9e1cbf4e2050f4936bbeae9fa5a3dbc22",
    "seamap-coeruleus-inventory-private.json": "44be5d4f87e966c0a355ff289a258c8f2b89e60fffe2e712a0eeb9e2f3d74790",
    "seamap-selection-private.json": "71c4aded3fec9ff32b8df9908eb6970ad5b8e878cf6b2fd7e3535506e8c9370c",
    "seamap-plan.json": "212f4e311ff368e199a232b99d227a9c9f46d5cfe8b1f6cd7b37c3d67f9c798d",
    "seamap-acquisition-private.json": "1a22ca5a24189ecc346217c89b0960f7e044c65e2d667632cd96a785a032be91",
    "seamap-readings-private.json": "9410bf68cec0e85b8dabf3d787291a8137095e57aac82bf0d48ed25886e71454",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(folder, name, digest):
    if Path(name).name != name or not name:
        raise ValueError("Not a flat archive filename")
    p=folder/name
    if p.stat().st_size>8*1024*1024:
        raise ValueError("Unexpected object size")
    raw=p.read_bytes()
    if sha(raw)!=digest:
        raise ValueError("Hash mismatch")
    return raw


def extract_rows(raw):
    """Strict target, singleton scored class, valid box, no genus promotion."""
    parsed=[r for r in csv.reader(raw.decode("utf-8-sig").splitlines())
            if r and not r[0].startswith("#")]
    hits=[]
    for row in parsed:
        if TARGET not in row[9:]:
            continue
        if (len(row)<11 or row[9]!=TARGET or float(row[10])!=1 or float(row[7])!=1
                or any(not t.startswith("(") for t in row[11:])):
            raise ValueError("Target row does not carry unique exact nominal class")
        b=[float(v) for v in row[3:7]]
        if not all(v.is_integer() for v in b):
            raise ValueError("Unexpected noninteger box")
        x,y,X,Y=map(int,b)
        if not 0<=x<X or not 0<=y<Y or Path(row[1]).name!=row[1] or not row[1].endswith(".png"):
            raise ValueError("Invalid box or image locator")
        hits.append({"name":row[1],"frame":int(row[2]),"rect":[x,y,X,Y],
                     "area":(X-x)*(Y-y),"track":row[0]})
    return len(parsed),hits


def select_tracks(hits):
    tracks={}
    for row in hits:
        tracks.setdefault(row["track"],[]).append(row)
    return [dict(min(rs,key=lambda r:(-r["area"],r["frame"],r["name"])),
                 track_rows=len(rs)) for _,rs in sorted(tracks.items())]


def workbook_stats(raw, *, grouped=False):
    import openpyxl
    with io.BytesIO(raw) as f:
        wb=openpyxl.load_workbook(f,read_only=True,data_only=True)
        rows=[r for r in wb["Counts by File"].values if len(r)>3 and r[1] in (
            ("ACANTHURUS",) if grouped else (GENUS,TARGET))]
        totals={}
        for label in (("ACANTHURUS",) if grouped else (GENUS,TARGET)):
            hits=[r for r in rows if r[1]==label]
            totals[label]={"rows":len(hits),"annotations":int(sum(r[3] for r in hits)),
                           "station_fields":len({r[2] for r in hits})}
        wb.close()
    return totals, rows


def review_counts(readings, keys):
    if len(readings)!=2 or any(set(m)!=set(keys) for m in readings):
        raise ValueError("Missing independent reading")
    fields={"single_focal_fish":{"yes","no","uncertain"},"box_whole":{"yes","no","uncertain"},
            "pose":{"lateral","oblique","frontal","uncertain"},"flank":{"yes","no","uncertain"},
            "margin_color":{"yes","no","uncertain"},"clarity":{"adequate","marginal","unusable"}}
    agreement=Counter()
    for k in keys:
        rows=[m[k] for m in readings]
        for f,allowed in fields.items():
            state=[r[f] for r in rows]
            if any(s not in allowed for s in state):
                raise ValueError("Invalid reader state")
            agreement[f+"_both_"+state[0] if state[0]==state[1] else f+"_disagreement"]+=1
    return {f:{k:agreement[f+"_both_"+k] for k in sorted(states)} |
              {"disagreement":agreement[f+"_disagreement"]} for f,states in fields.items()}


def audit(folder):
    data={name:pinned(folder,name,digest) for name,digest in PINS.items()}
    j=lambda n:json.loads(data[n])
    labels=data["labels_object_classifier.txt"].decode("utf-8-sig").splitlines()
    relevant=[v for v in labels if v.startswith("ACANTHURUS")]
    if sorted(relevant)!=sorted([GENUS,TARGET]):
        raise ValueError("Vocabulary changed")
    totals,rows=workbook_stats(data["Annotation Library Tracking 2026-07-16.xlsx"])
    grouped,_=workbook_stats(data["Annotation Group Library Tracking 2026-07-17.xlsx"],grouped=True)
    inventory=j("seamap-coeruleus-inventory-private.json")
    expected={r[0]:(r[2],r[3]) for r in rows if r[1]==TARGET}
    if len(expected)!=4 or set(expected)!={r["file"] for r in inventory}:
        raise ValueError("Worksheet file scope changed")
    selected=[]
    n=0
    for row in inventory:
        f=row["file"]; record=row["csv"]
        raw=pinned(folder,f,record["sha256"])
        if (len(raw)!=int(record["size"]) or
            base64.b64encode(hashlib.md5(raw).digest()).decode()!=record["md5Hash"]):
            raise ValueError("Source annotation identity mismatch")
        _,hits=extract_rows(raw)
        tracks=select_tracks(hits)
        if (len(hits)!=row["target_rows"] or len(tracks)!=row["track_ids"] or
                expected[f]!=(row["station"],len(hits))):
            raise ValueError("Worksheet vs raw counts differ")
        n+=len(hits)
        for r in tracks:
            selected.append(dict(r,station=row["station"],file=f,anonymous=f"S{len(selected)+1:02d}"))
    if selected!=j("seamap-selection-private.json") or n!=61 or len(selected)!=5:
        raise ValueError("Frozen selection changed")
    acquired=j("seamap-acquisition-private.json")
    if len(acquired)!=len(selected):
        raise ValueError("Incomplete acquisition manifest")
    unique=set();gray=0;size=[];dates=set();clips=set()
    for row,meta in zip(selected,acquired):
        token=row["anonymous"]
        if (meta["anonymous"]!=token or meta["rect"]!=row["rect"] or
            meta["object"]!="PEMD/Gulf of Mexico Reef Fish Annotated Library/For_Training/"+row["file"][:-4]+"/"+row["name"]):
            raise ValueError("Object binding changed")
        raw=pinned(folder/"originals",token+".png",meta["sha256"])
        if (len(raw)!=meta["bytes"] or
            base64.b64encode(hashlib.md5(raw).digest()).decode()!=meta["md5_base64"]):
            raise ValueError("Source media mismatch")
        unique.add(sha(raw))
        with Image.open(io.BytesIO(raw)) as src:
            im=ImageOps.exif_transpose(src).convert("RGB")
        w,h=im.size;a,b,c,d=row["rect"]
        if (w,h)!=(meta["width"],meta["height"]) or not 0<=a<c<=w or not 0<=b<d<=h:
            raise ValueError("Media dimensions or box changed")
        dx=max(4,(c-a+6)//7);dy=max(4,(d-b+6)//7)
        crop=im.crop((max(0,a-dx),max(0,b-dy),min(w,c+dx),min(h,d+dy)))
        buf=io.BytesIO();crop.save(buf,format="PNG")
        if sha(buf.getvalue())!=meta["crop_sha256"] or crop.size!=(meta["crop_width"],meta["crop_height"]):
            raise ValueError("Reader crop changed")
        channels=crop.split()
        equal=ImageChops.difference(channels[0],channels[1]).getbbox() is None and ImageChops.difference(channels[1],channels[2]).getbbox() is None
        if equal!=meta["equal_rgb_channels"]:
            raise ValueError("Channel equality differs")
        gray+=int(equal)
        size.append((c-a,d-b))
        dt=re.search(r"(\d\d-\d\d-\d\d)_",row["name"])
        if dt is None:
            raise ValueError("Source date proxy absent")
        dates.add(dt.group(1));clips.add(row["name"].split(".avi")[0])
    if len(unique)!=5:
        raise ValueError("Duplicate exact selected pixels")
    read=review_counts(j("seamap-readings-private.json"),[r["anonymous"] for r in selected])
    return {"schema":"finder-noaa-seamap-acanthurus-source-dev-v1",
            "usage":"development_only_not_independent","source_scope":"Gulf of Mexico, not Brazilian coast",
            "species_nominal":"Acanthurus coeruleus","species_source_taxon_identifier":159581,
            "workbook_counts":totals,"grouped_workbook_counts":grouped,
            "actual_species_rows":n,"selected_track_count":len(selected),
            "selected_unique_originals":len(unique),"selected_station_field_count":len(expected),
            "camera_clip_name_proxies":len(clips),"date_name_proxies":len(dates),
            "median_native_box_area_px":sorted(w*h for w,h in size)[2],
            "box_size_range_px":{"width":[min(w for w,h in size),max(w for w,h in size)],
                                 "height":[min(h for w,h in size),max(h for w,h in size)]},
            "exact_equal_rgb_crops":gray,"reader_agreement":read,
            "species_gallery_eligible":0,"training_performed":False,"scientific_validation":False,
            "independence_certified":False,"inference_eligible":False,"status":"abstain",
            "identified_taxon":None,"confidence":None,"supported_taxonomic_rank":None,
            "input_manifest_sha256":PINS["seamap-acquisition-private.json"],
            "selection_sha256":PINS["seamap-selection-private.json"],"readings_sha256":PINS["seamap-readings-private.json"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",type=Path,required=True)
    print(json.dumps(audit(p.parse_args().private_folder),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
