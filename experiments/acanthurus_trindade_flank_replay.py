"""New reader crop of an already exposed, exact documentary photo; no taxon rule."""
import io
import json
from pathlib import Path
import sys

from experiments import acanthurus_flank_band_replay as base
from experiments import acanthurus_flank_orientation_replay as orient
from experiments.acanthurus_trindade_documentary_replay import ITEMS, read_pin
from finder_audit import naso_field_views as v

PLAN = "735dd5be09985968d9566e73b2616421c634ea66003f5081514a33ba1fc105dc"
READINGS = "0351580f8dce47897ad7eed046ac9a8228bb28c956d7761c51837932b2d5bc11"
CONFIRM = "eec8178dec0f5c64f48ec49abdbf03508ec2b313d06d2d24715b72519e9e8f87"


def run(source):
    read_pin(source/"flank-plan.txt", PLAN)
    readers = json.loads(read_pin(source/"flank-readings.json",READINGS))["readers"]
    confirms = json.loads(read_pin(source/"flank-confirmations.json", CONFIRM))
    if [r["id"] for r in readers] != ["A","B"] or [r["id"] for r in confirms["readers"]] != ["A","B"]:
        raise ValueError("Unexpected reader roster")
    result = []
    for token,_,_,_,size,sha,_ in ITEMS:
        states = [r[token]["state"] for r in readers]
        if any(state not in (base.PRESENT,base.NOT_VISIBLE,base.UNKNOWN) for state in states):
            raise ValueError("Invalid appearance state")
        row = {"token":token,"appearance_state":None,"geometry_pass":False,
               "native_dimensions":None,"original_method_flags":None,"orientation_stress_flags":None}
        if states[0] == states[1] and states[0] != base.UNKNOWN:
            region = base.overlap(*[base.bounded(r[token]["rect"],(0,0,*size)) for r in readers])
            if region is not None and [r["state"] for r in confirms["readers"]] == states and token == "T":
                im = v._image(read_pin(source/"blind"/(token+".jpg"),sha)).crop(region)
                buf = io.BytesIO()
                im.save(buf,format="PNG")
                expected = read_pin(source/"blind/R.png", confirms["intersection_sha256"])
                if expected != buf.getvalue():
                    raise ValueError("Exact crop confirmation differs")
                flags = {str(s):orient.compare(orient.normalize(im),s) for s in orient.SLOPES}
                row.update(appearance_state=states[0],geometry_pass=True,native_dimensions=list(im.size),
                           original_method_flags=base.measure(im),orientation_stress_flags=flags)
        result.append(row)
    return {"schema":"finder-trindade-flank-replay-v1","plan_sha256":PLAN,"readings_sha256":READINGS,
            "confirmations_sha256":CONFIRM,"results":result,"original_photos":2,
            "technical_variants":sum(len(x["orientation_stress_flags"] or {}) for x in result),
            "independence_certified":False,"training_performed":False,"inference_eligible":False,
            "biological_absence_inferred":False,"identified_taxon":None,"scientific_validation":False}


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2,allow_nan=False))
