"""Controlled synthetic benchmark with actual fitted models, not fake predictions."""
import csv
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from .core import load_manifest, image, audit

def generate(folder, seed=42):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"images").mkdir()
    rng=np.random.default_rng(seed)
    cases=[("train","camera-a",False,100),("test","camera-a",False,40),
           ("train","camera-b",False,100),("test","camera-b",False,40),
           ("test","camera-c",True,80)]
    rows=[]
    for split,group,reverse,count in cases:
        for i in range(count):
            target=i%2
            color=target^reverse
            base=np.array([(190,60,60),(60,190,60)][color])
            pix=np.clip(base+rng.integers(-12,13,(48,48,3)),0,255).astype("uint8")
            img=Image.fromarray(pix)
            draw=ImageDraw.Draw(img)
            shape=(19,19,28,28)
            if target==0: draw.ellipse(shape,fill=(240,240,240))
            else: draw.rectangle(shape,fill=(240,240,240))
            name=f"images/{split}-{group}-{i:03}.png"
            img.save(folder/name)
            rows.append([name,("circle","square")[target],split,group,f"{split}-{i:03}",18,18,30,30])
    manifest=folder/"manifest.csv"
    with manifest.open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
        writer.writerows(rows)
    return manifest

def benchmark(folder,seed=42):
    from sklearn.linear_model import LogisticRegression
    samples=load_manifest(generate(folder,seed))
    train=[s for s in samples if s.split=="train"]
    def raw(im):
        return np.asarray(im,dtype="float32").ravel()/255
    def shape(im):
        # Known foreground crop; threshold isolates the white shape from the colored backdrop.
        return (np.asarray(im.convert("L"))[18:30,18:30]>200).astype("float32").ravel()
    results={}
    for name,feature in [("raw_pixels",raw),("foreground_control",shape)]:
        model=LogisticRegression(random_state=seed,max_iter=1000)
        model.fit(np.stack([feature(image(s)) for s in train]),[s.label for s in train])
        def predict(im):
            probs=model.predict_proba(feature(im).reshape(1,-1))[0]
            i=int(np.argmax(probs))
            return str(model.classes_[i]),float(probs[i]),dict(zip(map(str,model.classes_),map(float,probs)))
        results[name]=audit(samples,predict,seed)
    return results
