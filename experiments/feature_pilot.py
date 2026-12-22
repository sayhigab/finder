"""Exploratory feature comparison on the exact pilot split; not confirmatory."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from finder_audit.core import load_manifest, image, audit
from finder_audit.report import write_report

def hog(im):
    # Unoriented, nine-bin gradient histograms in 8 x 8 cells on a 64 x 64 image.
    gray=np.asarray(im.convert("L").resize((64,64),Image.Resampling.BILINEAR),dtype=np.float32)/255
    gy,gx=np.gradient(gray)
    mag=np.hypot(gx,gy)
    bins=np.floor((np.arctan2(gy,gx)%np.pi)*9/np.pi).astype(int)%9
    cells=[]
    for y in range(0,64,8):
        for x in range(0,64,8):
            v=np.bincount(bins[y:y+8,x:x+8].ravel(),weights=mag[y:y+8,x:x+8].ravel(),minlength=9)
            cells.append(v/(np.linalg.norm(v)+1e-6))
    return np.concatenate(cells)

def color_hist(im):
    arr=np.asarray(im.resize((64,64),Image.Resampling.BILINEAR))
    return np.concatenate([np.histogram(arr[:,:,c],bins=16,range=(0,256))[0]/4096 for c in range(3)])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    if args.output.exists(): p.error("Use a new output directory")
    samples=load_manifest(args.manifest)
    train=[s for s in samples if s.split=="train"]
    results={}
    for name,feature in [("gradient_histograms",hog),("color_histograms",color_hist)]:
        model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42))
        model.fit(np.stack([feature(image(s)) for s in train]),[s.label for s in train])
        def predict(im):
            scores=model.predict_proba(feature(im)[None,:])[0]
            j=int(scores.argmax())
            return str(model.classes_[j]),float(scores[j])
        results[name]=audit(samples,predict)
    write_report(results,args.output)
    for name,r in results.items():
        print(name,{g:r["metrics"][g]["original"]["accuracy"] for g in ("declared_seen_groups","declared_unseen_groups")})

if __name__=="__main__": main()
