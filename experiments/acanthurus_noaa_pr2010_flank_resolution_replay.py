"""Resolution sensitivity on one new historical documentary photo, not accuracy."""
import io
import json
from pathlib import Path
import sys

from PIL import Image
from experiments.acanthurus_flank_band_replay import (
    PRESENT, NOT_VISIBLE, UNKNOWN, bounded, overlap, measure, ROUTES,
)
from experiments.acanthurus_historical_satellite_compare import digest

SOURCE = "2e4c954ba3aab3e909f703e82f4894a363cb9b3fc06e2f03588dcf01b6593731"
PLAN = "fa7be17e84505d7feca7493dff7867f73624764b6085a6c00e9e4197a92a68b2"
READINGS = "c3dc187b502706d5a7c8fa66eb7f0ad5d19aa8b69b63146aff094a8043c6d9f4"
CONFIRMATIONS = "563ca9c88b3bab4f3032885444513418742904e1fd145bfafe54022967e3e7fb"
SCALES = (("M",100),("N",75),("P",50))


def read_pin(folder,name,sha):
    raw=(folder/name).read_bytes()
    if digest(raw)!=sha:
        raise ValueError("Frozen documentary data changed")
    return raw


def eligible_size(size, percent):
    w,h=size
    result=(w*percent//100,h*percent//100)
    return result, result[0]>=64 and result[1]>=32


def run(folder):
    read_pin(folder,"flank-plan.txt",PLAN)
    readings=json.loads(read_pin(folder,"flank-readings.json",READINGS))
    confirms=json.loads(read_pin(folder,"flank-confirmations.json",CONFIRMATIONS))
    if readings["source_rgb_sha256"]!=SOURCE or len(readings["readers"])!=2 or len(confirms["readers"])!=2:
        raise ValueError("Frozen dual-reader scope changed")
    src=Image.open(io.BytesIO(read_pin(folder,"blind/Y.png",SOURCE)))
    if src.mode!="RGB" or src.size!=(402,267):
        raise ValueError("Unexpected documentary source")
    states=[x["state"] for x in readings["readers"]]
    if states!=[PRESENT,PRESENT]:
        raise ValueError("Definite appearance consensus missing")
    a,b=[bounded(x["rect"],(0,0,*src.size)) for x in readings["readers"]]
    rect=overlap(a,b)
    if rect is None:
        raise ValueError("Native ROI support insufficient")
    crop=src.crop(rect)
    scope={token for token,percent in SCALES if eligible_size(crop.size,percent)[1]}
    if set(confirms["image_sha256"])!=scope or any(set(r)!=scope for r in confirms["readers"]):
        raise ValueError("Confirmation roster changed")
    results=[]
    for token,percent in SCALES:
        dims,eligible=eligible_size(crop.size,percent)
        row={"scale_percent":percent,"dimensions":list(dims),"geometry_floor_pass":eligible,
             "two_reader_appearance":None,"fixed_method_flags":None}
        if eligible:
            im=crop if percent==100 else crop.resize(dims,Image.Resampling.LANCZOS)
            buf=io.BytesIO();im.save(buf,"PNG");raw=buf.getvalue()
            if (digest(raw)!=confirms["image_sha256"][token] or
                read_pin(folder,"flank-blind/"+token+".png",confirms["image_sha256"][token])!=raw):
                raise ValueError("Confirmed exact crop differs")
            state=[r[token] for r in confirms["readers"]]
            if any(s not in (PRESENT,NOT_VISIBLE,UNKNOWN) for s in state):
                raise ValueError("Invalid appearance confirmation")
            if state[0]==state[1] and state[0]!=UNKNOWN:
                row["two_reader_appearance"]=state[0]
                row["fixed_method_flags"]=measure(im)
                if set(row["fixed_method_flags"])!=set(ROUTES):
                    raise ValueError("Frozen methods changed")
        results.append(row)
    return {"schema":"finder-flank-resolution-documentary-replay-v1","source_rgb_sha256":SOURCE,
            "plan_sha256":PLAN,"readings_sha256":READINGS,"confirmations_sha256":CONFIRMATIONS,
            "original_photos":1,"derivatives_not_independent":True,"scale_results":results,
            "identified_taxon":None,"scientific_validation":False,"training_performed":False,
            "biological_absence_inferred":False,"independence_certified":False,"model_eligible":False}


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2,allow_nan=False))
