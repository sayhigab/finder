"""Bounded, experimental 14x14 animal proposals, with mandatory abstention."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .species_engine import (
    BACKBONE_NAME, BACKBONE_SHA256, _array, load_backbone,
    load_head, open_rgb, pooled_encoder,
)
from .species_localization import checked_edges, pixel_crop

SCHEMA = "finder-bounded-detector-v2"
GRID = 14
CHANNELS = 48
MIN_SIZE = 1/224
MAX_BYTES = 512_000


def features14(model):
    import torch
    from torchvision.transforms.functional import pil_to_tensor, normalize
    def encode(rgb):
        with torch.inference_mode():
            x = normalize(pil_to_tensor(rgb.resize((224,224),Image.Resampling.BILINEAR)).float()/255,
                          [0.485,0.456,0.406],[0.229,0.224,0.225]).unsqueeze(0)
            z = model.features[:9](x)[0]
            if tuple(z.shape) != (CHANNELS,GRID,GRID):
                raise ValueError("Unexpected detector feature shape")
            return z.cpu().numpy()
    return encode


def flip_box(box):
    a,b,c,d = checked_edges(box)
    return np.array([1-c,b,1-a,d])


def training_target(box):
    a,b,c,d = checked_edges(box)
    x,y = (a+c)/2,(b+d)/2
    col,row = min(GRID-1,int(x*GRID)),min(GRID-1,int(y*GRID))
    # Width/height supervision is the bounded representable interval.
    return row*GRID+col, np.array([x*GRID-col,y*GRID-row,
                                  max(MIN_SIZE,c-a),max(MIN_SIZE,d-b)],np.float32)


def decode_box(cell, values):
    if type(cell) is not int or not 0 <= cell < GRID*GRID:
        raise ValueError("Invalid detector cell")
    dx,dy,w,h = _array(values,(4,))
    if not (0<=dx<=1 and 0<=dy<=1 and MIN_SIZE-1e-9<=w<=1 and MIN_SIZE-1e-9<=h<=1):
        raise ValueError("Unbounded detector output")
    row,col = divmod(cell,GRID)
    x,y=(col+dx)/GRID,(row+dy)/GRID
    return checked_edges([max(0,x-w/2),max(0,y-h/2),min(1,x+w/2),min(1,y+h/2)])


def network():
    import torch.nn as nn
    return nn.Sequential(nn.Conv2d(CHANNELS,16,3,padding=1),nn.ReLU(),nn.Conv2d(16,5,1))


def bounded(logits):
    import torch
    values=torch.sigmoid(logits)
    return torch.cat((values[:, :2], MIN_SIZE+(1-MIN_SIZE)*values[:, 2:]),dim=1)


class Detector:
    def __init__(self,payload):
        import torch
        if (payload.get("schema")!=SCHEMA or payload.get("backbone")!=BACKBONE_NAME or
            payload.get("backbone_sha256")!=BACKBONE_SHA256 or payload.get("grid")!=GRID or
            payload.get("status")!="unvalidated_training_only" or payload.get("threshold") is not None):
            raise ValueError("Unsupported detector or threshold")
        self.mean=_array(payload["mean"],(CHANNELS,)).astype(np.float32)
        self.scale=_array(payload["scale"],(CHANNELS,)).astype(np.float32)
        if not np.isfinite(self.mean).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0):
            raise ValueError("Invalid normalization values")
        self.model=network().eval()
        state=self.model.state_dict()
        if set(state)!=set(payload["weights"]):
            raise ValueError("Invalid detector weights")
        for k,v in state.items():
            arr=_array(payload["weights"][k],tuple(v.shape)).astype(np.float32)
            if not np.isfinite(arr).all():
                raise ValueError("Invalid detector weights")
            state[k]=torch.from_numpy(arr)
        self.model.load_state_dict(state,strict=True)

    def propose_many(self,features):
        import torch
        a=np.asarray(features,dtype=np.float32)
        if a.ndim!=4 or a.shape[1:]!=(CHANNELS,GRID,GRID) or not np.isfinite(a).all() or len(a)==0:
            raise ValueError("Invalid detector feature batch")
        a=(a-self.mean[None,:,None,None])/self.scale[None,:,None,None]
        with torch.inference_mode():
            logits=self.model(torch.from_numpy(a))
            if not torch.isfinite(logits).all():
                raise ValueError("Invalid logits")
            scores=logits[:,0].flatten(1).sigmoid()
            boxes=bounded(logits[:,1:]).reshape(len(a),4,-1)
            # Argmax logits rather than rounded sigmoid in case of saturation.
            cells=logits[:,0].flatten(1).argmax(1)
            return [{"cell":int(c),"box_xyxy_normalized":decode_box(int(c),boxes[i,:,c].numpy()).tolist(),
                     "score":float(scores[i,c]),"score_note":"Unvalidated objectness score; not calibrated."}
                    for i,c in enumerate(cells)]

    def propose(self,features):
        return self.propose_many(np.asarray(features)[None])[0]


def load_detector(path):
    if not 0<path.stat().st_size<=MAX_BYTES:
        raise ValueError("Invalid detector file size")
    return Detector(json.loads(path.read_text(encoding="utf-8")))


def predict(rgb,detector,crop_head,spatial,pool,top_k=3):
    if not crop_head.unvalidated or crop_head.threshold is not None:
        raise ValueError("Crop head must be training-only")
    proposal=detector.propose(spatial(rgb))
    result=crop_head.classify(pool(pixel_crop(rgb,proposal["box_xyxy_normalized"])),top_k)
    result.update(status="abstain",scientific_name=None,proposal=proposal)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--detector",type=Path,required=True)
    p.add_argument("--crop-head",type=Path,required=True)
    p.add_argument("--backbone",type=Path,required=True)
    p.add_argument("--image",type=Path,required=True)
    a=p.parse_args()
    model=load_backbone(a.backbone)
    print(json.dumps(predict(open_rgb(a.image),load_detector(a.detector),load_head(a.crop_head),
                             features14(model),pooled_encoder(model)),allow_nan=False))


if __name__=="__main__":
    main()
