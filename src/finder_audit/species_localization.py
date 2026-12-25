"""Train-only single-animal proposal and crop ranking. Not an identification decision."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .species_engine import (BACKBONE_NAME, BACKBONE_SHA256, FEATURES, LABELS,
                             _array, load_backbone, load_head, open_rgb, pooled_encoder)

SCHEMA = "finder-spatial-head-v1"
GRID = 7
MAX_BYTES = 512_000


def normalized_box(bbox, width, height):
    """Convert a source COCO box to normalized edges (not center coordinates)."""
    if (type(width) is not int or type(height) is not int or width < 1 or height < 1):
        raise ValueError("Invalid image dimensions")
    x, y, w, h = _array(bbox, (4,))
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > width+1e-8 or y+h > height+1e-8:
        raise ValueError("Invalid source box")
    return checked_edges([x/width, y/height, min(1., (x+w)/width), min(1., (y+h)/height)])


def checked_edges(box):
    box = _array(box, (4,))
    if not (0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1):
        raise ValueError("Invalid normalized box")
    return box


def pixel_crop(rgb, box):
    a, b, c, d = checked_edges(box)
    x0, y0 = math.floor(a*rgb.width), math.floor(b*rgb.height)
    x1, y1 = min(rgb.width, math.ceil(c*rgb.width)), min(rgb.height, math.ceil(d*rgb.height))
    if x0 >= x1 or y0 >= y1:
        raise ValueError("Empty pixel crop")
    return rgb.crop((x0, y0, x1, y1))


def center_target(box):
    a,b,c,d = checked_edges(box)
    x,y = (a+c)/2, (b+d)/2
    col,row = min(GRID-1,int(x*GRID)), min(GRID-1,int(y*GRID))
    target = np.array([x*GRID-col-.5, y*GRID-row-.5, math.log(c-a), math.log(d-b)])
    return row*GRID+col,target


def decode_box(index, offsets):
    """Decode one bounded proposal; do not use a probability threshold."""
    if type(index) is not int or not 0 <= index < GRID*GRID:
        raise ValueError("Invalid grid cell")
    dx,dy,lw,lh = _array(offsets,(4,))
    row,col = divmod(index,GRID)
    # Ridge extrapolation is unbounded. Restrict center within its indicated
    # cell and log size to a finite representable range, then clip edges.
    x=(col+.5+float(np.clip(dx,-.5,.5)))/GRID
    y=(row+.5+float(np.clip(dy,-.5,.5)))/GRID
    w,h = np.exp(np.clip([lw,lh],-16.,0.))
    return checked_edges([max(0.,x-w/2),max(0.,y-h/2),min(1.,x+w/2),min(1.,y+h/2)])


def iou(a,b):
    a,b=checked_edges(a),checked_edges(b)
    intersection = max(0.,min(a[2],b[2])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[1],b[1]))
    return float(intersection/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection))


class SpatialHead:
    def __init__(self,payload):
        if (payload.get("schema")!=SCHEMA or payload.get("backbone")!=BACKBONE_NAME or
                payload.get("backbone_sha256")!=BACKBONE_SHA256 or payload.get("grid")!=GRID or
                payload.get("status")!="unvalidated_training_only" or payload.get("threshold") is not None):
            raise ValueError("Unsupported spatial head or threshold")
        self.mean=_array(payload["mean"],(FEATURES,))
        self.scale=_array(payload["scale"],(FEATURES,))
        self.coef=_array(payload["coef"],(FEATURES,))
        self.intercept=float(_array(payload["intercept"],()))
        self.box_mean=_array(payload["box_mean"],(FEATURES,))
        self.box_scale=_array(payload["box_scale"],(FEATURES,))
        self.box_coef=_array(payload["box_coef"],(4,FEATURES))
        self.box_intercept=_array(payload["box_intercept"],(4,))
        if np.any(self.scale<=0) or np.any(self.box_scale<=0):
            raise ValueError("Invalid feature scale")

    def propose(self,features):
        features=_array(features,(GRID*GRID,FEATURES))
        with np.errstate(over="raise",invalid="raise",divide="raise"):
            logits=(features-self.mean)/self.scale@self.coef+self.intercept
            cell=int(np.argmax(logits))
            box=self.box_coef@((features[cell]-self.box_mean)/self.box_scale)+self.box_intercept
        if not np.isfinite(logits).all():
            raise ValueError("Invalid scores")
        score=float(1/(1+math.exp(-float(np.clip(logits[cell],-700,700)))))
        return {"box_xyxy_normalized":decode_box(cell,box).tolist(),"cell":cell,
                "score":score,"score_note":"Unvalidated cell proposal score; not a presence probability."}


def load_spatial(path):
    if not 0<path.stat().st_size<=MAX_BYTES:
        raise ValueError("Invalid spatial head file size")
    return SpatialHead(json.loads(path.read_text(encoding="utf-8")))


def spatial_encoder(model):
    import torch
    from torchvision.transforms.functional import pil_to_tensor, normalize
    def encode(rgb):
        with torch.inference_mode():
            resized=rgb.resize((224,224),Image.Resampling.BILINEAR)
            x=normalize(pil_to_tensor(resized).float()/255,
                        [0.485,0.456,0.406],[0.229,0.224,0.225]).unsqueeze(0)
            grid=model.features(x).squeeze(0).permute(1,2,0)
            if tuple(grid.shape)!=(GRID,GRID,FEATURES):
                raise ValueError("Unexpected spatial features")
            return grid.reshape(GRID*GRID,FEATURES).cpu().numpy()
    return encode


def predict(rgb, spatial, crop_head, encode_spatial, encode_pool, top_k=3):
    # Do not allow a calibrated or user-supplied decision threshold in this
    # unvalidated pipeline, even if a file is swapped.
    if not crop_head.unvalidated or crop_head.threshold is not None:
        raise ValueError("Crop head must be training-only")
    proposal=spatial.propose(encode_spatial(rgb))
    rank=crop_head.classify(encode_pool(pixel_crop(rgb,proposal["box_xyxy_normalized"])),top_k)
    rank.update(status="abstain",scientific_name=None,proposal=proposal,
                score_note="Experimental crop ranking from learned proposal; not an identification.")
    return rank


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("localizer","crop-head","backbone","image"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--top-k",type=int,default=3)
    a=p.parse_args()
    model=load_backbone(a.backbone)
    print(json.dumps(predict(open_rgb(a.image),load_spatial(a.localizer),load_head(a.crop_head),
                             spatial_encoder(model),pooled_encoder(model),a.top_k),
                     ensure_ascii=False,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
