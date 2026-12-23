"""Fixed Copydays strong-copy evaluation; no raw images or IDs are emitted."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import re
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, __version__ as pillow_version
from finder_audit.core import Sample
from finder_audit.near_duplicates import difference_hash, perceptual_hash, perceptual_candidates
from finder_audit.provenance import file_sha256

THRESHOLD = 6
ARCHIVES = {
    "original": (157,217895397,"8b85b7914fd0145bc258bde3440f6a622243ca91ee085fe2025ce7bdeb0bfb8e"),
    "strong": (229,62884651,"7852c64aa4a37e8329ce08159fc947c16f09c66737db0a2479a90fc9ae40760c"),
}
MAX_FILE_BYTES = 32*1024*1024
MAX_PIXELS = 40_000_000


def read_archive(archive, dest, expected_count, split):
    """Read only expected regular JPEGs, using private generated filenames."""
    dest.mkdir()
    rows = []
    names = set()
    with tarfile.open(archive, "r|gz") as tar:
        for member in tar:
            if member.isdir():
                continue
            if (not member.isfile() or not re.fullmatch(r"[0-9]{6}\.jpg",member.name)
                    or member.name in names or len(rows)>=expected_count
                    or not 0<member.size<=MAX_FILE_BYTES):
                raise ValueError("Unexpected, duplicate, oversized or unsafe archive member")
            names.add(member.name)
            with tar.extractfile(member) as f:
                data=f.read(MAX_FILE_BYTES+1)
            if len(data)!=member.size:
                raise ValueError("Archive member size mismatch")
            path=dest/f"image-{len(rows)+1:04d}.jpg"
            path.write_bytes(data)
            with Image.open(path) as im:
                if (im.format!="JPEG" or im.width*im.height>MAX_PIXELS
                        or getattr(im,"n_frames",1)!=1):
                    raise ValueError("Unexpected JPEG raster")
                im.load()
                width,height=im.size
            rows.append((member.name,Sample(path,"copydays",split,member.name[:4],
                                              member.name[:4],(0,0,width,height))))
    if len(rows)!=expected_count:
        raise ValueError("Unexpected number of archive images")
    return [s for _,s in sorted(rows)]


def labelled_pairs(originals, queries):
    target = {s.group:i for i,s in enumerate(originals,1)}
    if len(target)!=len(originals):
        raise ValueError("Ambiguous original prefix")
    if any(s.group not in target for s in queries):
        raise ValueError("Query prefix lacks original")
    return {(target[s.group],j) for j,s in enumerate(queries,len(originals)+1)}


def brute_force(originals, queries, hash_fn):
    def fingerprints(samples):
        out=[]
        for sample in samples:
            with Image.open(sample.path) as im:
                out.append(hash_fn(im))
        return out
    reference, test = fingerprints(originals), fingerprints(queries)
    return {(i,j) for i,a in enumerate(reference,1)
                  for j,b in enumerate(test,len(reference)+1)
                  if (a^b).bit_count()<=THRESHOLD}


def measure(edges, positives, pair_count):
    tp=len(edges & positives)
    fp=len(edges - positives)
    npos=len(positives)
    groups=Counter(i for i,j in positives)
    hits=Counter(i for i,j in edges & positives)
    return {"pairs":pair_count,"labelled_positive_pairs":npos,
            "other_reference_pairs":pair_count-npos,"candidates":len(edges),
            "labelled_match_candidates":tp,"other_reference_candidates":fp,
            "missed_labelled_matches":npos-tp,"precision_on_benchmark":tp/len(edges) if edges else None,
            "recall_on_benchmark":tp/npos,
            "query_source_returned_fraction":tp/npos,
            "represented_source_groups":len(groups),
            "equal_source_recall":sum(hits[i]/n for i,n in groups.items())/len(groups)}


def evaluate(originals, queries):
    positives=labelled_pairs(originals,queries)
    pair_count=len(originals)*len(queries)
    methods={}
    edge_sets={}
    for method,fn in (("dhash",difference_hash),("phash",perceptual_hash)):
        run=perceptual_candidates(originals+queries,threshold=THRESHOLD,
                max_comparisons=100_000,max_matches=100_000,method=method,rank_secondary=True)
        if not run["search_complete"] or run["processed_samples"]!=len(originals)+len(queries):
            raise ValueError("Finder candidate search incomplete")
        edges={(p["first_sample"],p["second_sample"]) for p in run["candidates"]}
        if len(edges)!=run["candidate_count"] or edges!=brute_force(originals,queries,fn):
            raise ValueError("Finder index differs from exhaustive search")
        edge_sets[method]=edges
        methods[method]={**measure(edges,positives,pair_count),
                         "index_comparisons":run["comparisons"],"index_exact_set_verified":True}
    for name,edges in (("intersection",edge_sets["dhash"]&edge_sets["phash"]),
                       ("union",edge_sets["dhash"]|edge_sets["phash"])):
        methods[name]=measure(edges,positives,pair_count)
    return methods


def experiment(original, strong):
    paths={"original":Path(original),"strong":Path(strong)}
    sources={}
    for name,path in paths.items():
        count,size,digest=ARCHIVES[name]
        if path.stat().st_size!=size or file_sha256(path)!=digest:
            raise ValueError("Archive does not match fixed input size and SHA-256")
        sources[name]={"sha256":digest,"size_bytes":size,"images":count}
    with TemporaryDirectory(prefix="finder-copydays-") as root:
        root=Path(root)
        refs=read_archive(paths["original"],root/"original",ARCHIVES["original"][0],"train")
        queries=read_archive(paths["strong"],root/"strong",ARCHIVES["strong"][0],"test")
        methods=evaluate(refs,queries)
    return {"scope":"copydays_strong_only_no_distractors","threshold":THRESHOLD,
            "archives":sources,"versions":{"python":platform.python_version(),
            "numpy":np.__version__,"Pillow":pillow_version},"methods":methods,
            "limitations":["Filename prefix defines benchmark correspondence, not independently reviewed negatives.",
                "No crop/JPEG blocks or external distractors; not the standard retrieval mAP.",
                "Correlated strong variants are not independent samples. No threshold tuning or automatic deletion."]}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--original",type=Path,required=True)
    p.add_argument("--strong",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=experiment(args.original,args.strong)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
