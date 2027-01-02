"""Metadata-only preflight for pinned NOAA Puget Sound Nearshore Fish.
Never emits source IDs, anonymous location labels or accesses media pixels.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path
import math
import posixpath
import stat
import struct
import zipfile

SIZE=7694934801
GENERATION="1661894553819126"
A=("annotations.zip",4437189,"d80d082c4b59a544392fe313d13b1e8855ad4c586a7a6c1e0a1e62bb7d6fbb65")
INNER=(48201058,"62dcf2bc8b3d7bd6cf7ce20e34072f530f96e8ee69067b20dd0d2541f9025d5e")
C=("central-directory.bin",10027751,"b44abb392d3df5534d4c1f6a5a04ad4446db041bcd30cf7b6c534db7ef06c88d")
T=("zip-tail.bin",65557,"a96e1e22424efbae7e41b7dec9ae234ef97d9e66e9a600492fc51f6265de9327")
OFFSET=7684906952
CATEGORY={0:"empty",1:"fish",2:"crab",3:"fish_or_crab",4:"unknown"}

def check(raw,size,sha):
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("Incorrect pinned metadata bytes")
    return raw

def read(root,pin):
    name,size,sha=pin
    p=root/name
    if p.is_symlink() or not p.is_file() or p.stat().st_size!=size:
        raise ValueError("Unexpected metadata path or length")
    return check(p.read_bytes(),size,sha)

class MetadataFile:
    """Virtual ZIP file with only central and tail byte ranges."""
    def __init__(self,size,central,offset,tail):
        self.size,self.central,self.offset,self.tail=size,central,offset,tail
        self.pos=0
    def tell(self):return self.pos
    def seek(self,off,whence=0):
        if whence not in (0,1,2):raise ValueError("Invalid whence")
        self.pos=(0 if whence==0 else self.pos if whence==1 else self.size)+off
        if self.pos<0:raise ValueError("Negative seek")
        return self.pos
    def read(self,n=-1):
        if n<0:n=max(0,self.size-self.pos)
        start,stop=self.pos,min(self.size,self.pos+n);self.pos=stop
        tail_start=self.size-len(self.tail)
        if start>=tail_start:return self.tail[start-tail_start:stop-tail_start]
        if start>=self.offset and stop<=self.offset+len(self.central):
            return self.central[start-self.offset:stop-self.offset]
        raise ValueError("Read outside metadata-only ranges")
    def seekable(self):return True

def archive_index(root):
    tail,central=read(root,T),read(root,C)
    i=tail.rfind(b"PK\x06\x06")
    if i<0:raise ValueError("ZIP64 end missing")
    fields=struct.unpack_from("<4sQHHIIQQQQ",tail,i)
    if fields[4:6]!=(0,0) or fields[6]!=fields[7] or fields[-3:]!=(77740,C[1],OFFSET):
        raise ValueError("Unexpected ZIP64 directory")
    with zipfile.ZipFile(MetadataFile(SIZE,central,OFFSET,tail)) as archive:
        entries=archive.infolist()
    if len(entries)!=77740:raise ValueError("Unexpected entry count")
    indexed={};directories=0;seen_offsets=set()
    for e in entries:
        name=e.filename
        if name.startswith("/") or ".." in name.split("/") or "\\" in name:
            raise ValueError("Unsafe ZIP path")
        if e.is_dir():
            directories+=1
            continue
        if (e.flag_bits&1 or e.compress_type!=zipfile.ZIP_STORED or
            stat.S_IFMT(e.external_attr>>16) not in (0,stat.S_IFREG)):
            raise ValueError("Unsafe image entry")
        if not 0<e.file_size==e.compress_size<=321436:
            raise ValueError("Invalid image size")
        if not 0<=e.header_offset<OFFSET or e.header_offset in seen_offsets or e.header_offset+e.compress_size>=OFFSET:
            raise ValueError("Invalid member offset")
        seen_offsets.add(e.header_offset)
        b=posixpath.basename(name)
        if b in indexed:raise ValueError("Duplicate basename")
        indexed[b]=e
    return indexed,{"entries":len(entries),"directories":directories,"files":len(indexed),
                    "max_image_bytes":max(e.file_size for e in indexed.values()),
                    "central_offset":OFFSET,"central_bytes":C[1]}

def annotations(root):
    with zipfile.ZipFile(io.BytesIO(read(root,A))) as z:
        entries=z.infolist()
        if len(entries)!=1 or entries[0].file_size!=INNER[0] or entries[0].is_dir():
            raise ValueError("Unexpected annotation archive")
        obj=json.loads(check(z.read(entries[0]),*INNER))
    if {r["id"]:r["name"] for r in obj["categories"]}!=CATEGORY or len(obj["categories"])!=5:
        raise ValueError("Unexpected categories")
    images={r["id"]:r for r in obj["images"]}
    if len(images)!=len(obj["images"]):raise ValueError("Duplicate images")
    labels=defaultdict(set);ids=set();boxes=Counter();outside=0
    for row in obj["annotations"]:
        if row["id"] in ids or row["image_id"] not in images or row["category_id"] not in CATEGORY:
            raise ValueError("Inconsistent annotation")
        ids.add(row["id"]);label=row["category_id"]
        if row["sequence_level_annotation"] is not False:raise ValueError("Sequence label")
        if label==0:
            if "bbox" in row:raise ValueError("Empty annotation with box")
        else:
            box=row["bbox"]
            if len(box)!=4 or not all(type(x) in (int,float) and math.isfinite(x) for x in box):
                raise ValueError("Invalid box")
            x,y,w,h=box;im=images[row["image_id"]]
            if w<=0 or h<=0:raise ValueError("Nonpositive box")
            outside+=x<0 or y<0 or x+w>im["width"]+1e-6 or y+h>im["height"]+1e-6
            boxes[CATEGORY[label]]+=1
        labels[row["image_id"]].add(label)
    if set(labels)!=set(images) or any(len(x)!=1 for x in labels.values()):
        raise ValueError("Mixed or missing image labels")
    return images,{k:next(iter(v)) for k,v in labels.items()},len(ids),boxes,outside

def group(im):
    prefix=im["file_name"].rsplit("_",2)[0]
    return (im["location"],prefix,im["habitat_type"],im["filter"],im["visibility"])

def audit(root):
    images,labels,n,boxes,outside=annotations(root)
    idx,index_stats=archive_index(root)
    names=[posixpath.basename(im["file_name"]) for im in images.values()]
    if len(set(names))!=len(names) or any(name not in idx for name in names):
        raise ValueError("Missing or duplicate annotation link")
    index_stats.update(linked_annotated_images=len(names),unannotated_files=len(set(idx)-set(names)),
                       unmatched_or_duplicate_annotated=0)
    counters=Counter();matches=defaultdict(set);prefixes=defaultdict(set)
    locs=defaultdict(set);strata=defaultdict(set);prefix_location=defaultdict(set)
    for i,im in images.items():
        key=group(im);loc,prefix,*attrs=key;label=labels[i]
        counters[CATEGORY[label]]+=1
        matches[key].add(label);prefixes[prefix].add(label);locs[loc].add(label)
        strata[(loc,*attrs)].add(label);prefix_location[prefix].add(loc)
    if any(len(x)!=1 for x in prefix_location.values()):raise ValueError("Prefix crosses locations")
    overlaps={}
    for name,required in (("fish_empty",{0,1}),("fish_crab",{1,2}),("fish_empty_crab",{0,1,2})):
        overlaps[name]={k:sum(required<=v for v in g.values()) for k,g in
            (("locations",locs),("prefixes",prefixes),("location_strata",strata),("location_prefix_strata",matches))}
    support=Counter(key[0] for key,val in matches.items() if {0,1}<=val)
    return {"schema":"finder-noaa-presence-metadata-preflight-v1","annotation_images":len(images),
            "annotations":n,"image_label_counts":dict(counters),"box_counts":dict(boxes),
            "boxes_outside_bounds":outside,"anonymous_locations":len(locs),
            "filename_prefix_proxies":len(prefixes),"location_strata":len(strata),
            "overlap_counts":overlaps,"matched_fish_empty_group_counts_sorted":sorted(support[k] for k in locs),
            "archive_index":index_stats,"snapshot_pins":{"annotations_zip_sha256":A[2],
            "annotations_json_sha256":INNER[1],"media_zip_object_bytes":SIZE,"media_zip_generation":GENERATION,
            "central_directory_sha256":C[2],"zip_tail_sha256":T[2]},
            "photo_pixels_accessed":False,"training_performed":False,
            "presence_validation":False,"species_validation":False,"brazilian_independent_validation":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);a=p.parse_args()
    print(json.dumps(audit(a.root),sort_keys=True,indent=2,allow_nan=False))
