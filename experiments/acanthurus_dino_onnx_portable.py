"""Replay pinned gallery through ORT-only encoder; never report species accuracy."""
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import Image
from finder_audit import source_photo_dino_onnx as encoder, naso_field_views as v
from experiments.acanthurus_hawaii_video_dev import source_gallery
from experiments.acanthurus_dino_onnx_parity import comparisons, ranking_summary
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, manifest_rows

PARITY_SHA='704e824283c2bd1ef8d5b57e916e00cf70a07846768ec0d2ddb54000d4976d77'

def run(folder,graph,aggregate):
    optional={name:importlib.util.find_spec(name) is not None for name in ('torch','transformers','safetensors','onnx')}
    if any(optional.values()):raise ValueError('Run this in the ORT-only environment, not the export runtime')
    raw=aggregate.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARITY_SHA:raise ValueError('Parity aggregate pin mismatch')
    prior=json.loads(raw)
    if not prior['comparisons']['ort_fp32']['passes_predeclared_engineering_gate'] or prior['graphs']['ort_fp32']['sha256']!=encoder.GRAPH_SHA256:
        raise ValueError('Expected verified FP32 graph')
    rows,whole,crops=source_gallery(folder)
    name=list(ARCHIVES)[2];archive=folder/name
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVES[name]:raise ValueError('Metadata archive mismatch')
    with ZipFile(archive) as z:all_rows=manifest_rows(z,'registry16.json',REG)['rows']
    views=[v._png(im) for im in whole+crops]
    def blocked(*a,**kw):raise RuntimeError('Network disallowed')
    with patch.object(socket.socket,'connect',blocked),patch.object(socket.socket,'connect_ex',blocked),patch.object(socket,'create_connection',blocked):
        first=encoder.DinoOnnxEncoder.from_file(graph)
        a=[first.encode_image_bytes(view) for view in views]
        second=encoder.DinoOnnxEncoder.from_file(graph)
        b=[second.encode_image_bytes(view) for view in views]
    if any(not np.array_equal(x,y) for x,y in zip(a,b)):raise ValueError('ORT-only session outputs not identical')
    subsets={'mixed':list(range(14)),'strict_natural':[i for i,r in enumerate(rows) if r['modality']=='natural_underwater']}
    ranks=comparisons(rows,all_rows,a,subsets);stats=ranking_summary(rows,ranks,ranks)
    if stats!=prior['baseline']:raise ValueError('Portable aggregate disagrees with frozen PyTorch nominal support')
    # Actual CLI, synthetic pixels (no fish identity, no private image output).
    fixture=v._png(Image.new('RGB',(320,180),'#587286'))
    cli=subprocess.run([sys.executable,'-m','finder_audit.source_photo_dino_onnx','--graph',str(graph),'--usage',encoder.USAGE],input=fixture,capture_output=True,check=True)
    status=json.loads(cli.stdout)
    if status['status']!='embedding_only' or status['identified_taxon'] is not None:raise ValueError('Unexpected smoke receipt')
    missing=[name for name in optional if name not in sys.modules]
    if len(missing)!=len(optional):raise ValueError('Unexpected heavy module import')
    return dict(schema='finder-dino-onnx-portable-dev-v1',graph_sha256=encoder.GRAPH_SHA256,parity_sha256=PARITY_SHA,
                absent_optional_modules=sorted(missing),views=len(views),two_fresh_sessions_array_identical=True,
                cohort_aggregate_matches_pytorch=True,cli=status,scientific_validation=False,training_performed=False,model_eligible=False)

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('bank16 graph parity aggregate')
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
