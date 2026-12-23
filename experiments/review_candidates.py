"""Generate private contact sheets for the locked pre-prediction review."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw
from finder_audit.core import load_manifest
from finder_audit.near_duplicates import perceptual_candidates

def choose_pairs(candidates,samples):
    def is_cross(pair):
        return samples[pair["first_sample"]-1].group!=samples[pair["second_sample"]-1].group
    ranked=sorted(candidates,key=lambda p:(p["hamming_distance"],p["first_sample"],p["second_sample"]))
    cross_zero=[x for x in ranked if is_cross(x) and x["hamming_distance"]==0][:20]
    other_cross=[x for x in ranked if is_cross(x) and x not in cross_zero][:10]
    same=[x for x in ranked if not is_cross(x)][:10]
    return cross_zero+other_cross+same

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    samples=load_manifest(args.manifest)
    r=perceptual_candidates(samples,threshold=6,max_matches=80_000)
    if not r["search_complete"]:
        p.error("Scan is incomplete; record reason before changing budgets")
    selected=choose_pairs(r["candidates"],samples)
    args.output.mkdir(parents=True,exist_ok=False)
    for start in range(0,len(selected),8):
        chunk=selected[start:start+8]
        contact=Image.new("RGB",(720,len(chunk)*178),"#eeeeee")
        draw=ImageDraw.Draw(contact)
        for i,pair in enumerate(chunk):
            for j,key in enumerate(("first_sample","second_sample")):
                sample=samples[pair[key]-1]
                with Image.open(sample.path) as original:
                    im=original.convert("RGB")
                    im.thumbnail((356,152))
                    contact.paste(im,(j*360,i*178))
                draw.text((j*360+2,i*178+154),f"Pair {start+i+1}   {sample.group}  d={pair['hamming_distance']}",fill="#182d29")
        contact.save(args.output/f"sheet-{start//8+1}.png")
    summary={"manifest_sha256":hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        "candidate_count":r["candidate_count"],"comparisons":r["comparisons"],
        "search_complete":r["search_complete"],"same_camera_candidates":sum(
         samples[x["first_sample"]-1].group==samples[x["second_sample"]-1].group for x in r["candidates"]),
        "selected_review_pairs":selected,"review_completed_before_predictions":False}
    (args.output/"review.json").write_text(json.dumps(summary,indent=2))
    print({k:v for k,v in summary.items() if k!="selected_review_pairs"})
    print("Selected",len(selected),"pairs for private review, no predictions generated.")

if __name__=="__main__": main()
