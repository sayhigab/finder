"""Static offline DINOv2 export/parity on already-viewed Acanthurus views.

No learned head or deployment path is changed; graphs and features stay local.
"""
import hashlib
import json
from pathlib import Path
import socket
import statistics
import sys
import time
from unittest.mock import patch

import numpy as np
from finder_audit import fish_dev_retrieval as d, naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_retrieval as s, source_photo_query as q
from experiments.acanthurus_hawaii_video_dev import source_gallery
from experiments.acanthurus_historical_satellite_compare import REG, BOX, HOLD

PLAN='2c7761e5b4c4913b9cb79a53e70f4551f55fc9dc80d41415e66e33c7c5743fbd'
METHODS=('torch_fp32','ort_fp32','ort_dynamic_int8')
SHAPE=(1,257,384)
INPUT=(1,3,224,224)
REPEATS=3


def sha(raw):return hashlib.sha256(raw).hexdigest()


def tensor(out):
    if not isinstance(out,np.ndarray) or out.shape!=SHAPE or out.dtype!=np.float32 or not np.isfinite(out).all():
        raise ValueError('Invalid bounded static token output')
    return out


def normalized(outputs):
    if len(outputs)!=28:raise ValueError('Frozen view count differs')
    return np.stack([d._checked_unit(tensor(out)[0,0]) for out in outputs])


def compare_outputs(base,other):
    if len(base)!=28 or len(other)!=28:raise ValueError('Frozen view count differs')
    a,b=normalized(base),normalized(other)
    # Normalize in float64 for reporting analytic cosines; ranking uses the
    # same float32 vectors and cosine kernel as the current Finder motor.
    a64=a.astype(np.float64);b64=b.astype(np.float64)
    a64/=np.linalg.norm(a64,axis=1,keepdims=True);b64/=np.linalg.norm(b64,axis=1,keepdims=True)
    return dict(max_abs_all_tokens=float(max(np.max(np.abs(tensor(x)-tensor(y))) for x,y in zip(base,other))),
                min_cls_cosine=float(np.min(np.sum(a64*b64,axis=1))),
                max_pairwise_cosine_drift=float(np.max(np.abs(a@a.T-b@b.T))))


def graph_bytes(path,onnx,quantized=False):
    # Pin after local creation, use bounded byte-only model parsing. Reject
    # external files, nonstandard operators, subgraphs or custom functions.
    with path.open('rb') as f:raw=f.read(120_000_001)
    if not 0<len(raw)<=120_000_000:raise ValueError('Graph byte bound exceeded')
    model=onnx.load_model_from_string(raw)
    if (model.functions or model.training_info or len(model.opset_import)!=1
        or model.opset_import[0].domain not in ('','ai.onnx') or model.opset_import[0].version!=17):
        raise ValueError('Unexpected operator domain or opset')
    def dims(value):return tuple(x.dim_value for x in value.type.tensor_type.shape.dim)
    g=model.graph
    if (len(g.input)!=1 or len(g.output)!=1 or g.input[0].name!='pixel_values'
        or g.output[0].name!='tokens' or dims(g.input[0])!=INPUT or dims(g.output[0])!=SHAPE
        or g.input[0].type.tensor_type.elem_type!=onnx.TensorProto.FLOAT
        or g.output[0].type.tensor_type.elem_type!=onnx.TensorProto.FLOAT):
        raise ValueError('Unexpected static encoder interface')
    def external(t):return t.data_location==onnx.TensorProto.EXTERNAL or bool(t.external_data)
    if any(external(t) for t in g.initializer) or g.sparse_initializer:
        raise ValueError('External or sparse initializer rejected')
    for node in g.node:
        if node.domain not in ('','ai.onnx'):raise ValueError('Nonstandard operator rejected')
        for a in node.attribute:
            if a.type in (onnx.AttributeProto.GRAPH,onnx.AttributeProto.GRAPHS,
                          onnx.AttributeProto.SPARSE_TENSOR,onnx.AttributeProto.SPARSE_TENSORS):
                raise ValueError('Unexpected nested graph or sparse tensor')
            if (a.type==onnx.AttributeProto.TENSOR and external(a.t)) or (a.type==onnx.AttributeProto.TENSORS and any(external(t) for t in a.tensors)):
                raise ValueError('External tensor rejected')
    if quantized and not any(t.data_type==onnx.TensorProto.INT8 for t in g.initializer):
        raise ValueError('INT8 graph lacks int8 tensors')
    onnx.checker.check_model(model)
    return raw,dict(bytes=len(raw),sha256=sha(raw),nodes=len(g.node),
                    int8_initializers=sum(t.data_type==onnx.TensorProto.INT8 for t in g.initializer))


def comparisons(rows,all_rows,outputs,subsets):
    z=normalized(outputs);count=len(rows)
    features=[{'whole':z[i],'crop':z[i+count]} for i in range(count)]
    results={}
    for name,indices in subsets.items():
        subset=[rows[i] for i in indices]
        supported,without_same,without_contrast=s.comparison_support(subset,all_rows)
        records={}
        for i,js in supported:
            query=indices[i];others=[indices[j] for j in js];r=[rows[j] for j in others];f=[features[j] for j in others]
            methods={'whole':q.rank_nominal({'whole':features[query]['whole']},r,f,4),
                     'crop':q.rank_nominal({'whole':features[query]['crop']},r,[{'whole':x['crop']} for x in f],4),
                     'fusion':q.rank_nominal(features[query],r,f,4)}
            records[query]={k:tuple(x['taxon_name'] for x in vv) for k,vv in methods.items()}
        results[name]=dict(records=records,assets=len(indices),supported=len(supported),
                           queries_without_nominal_match=without_same,queries_without_contrast=without_contrast)
    return results


def ranking_summary(rows,base,other):
    result={}
    if set(base)!=set(other):raise ValueError('Cohort mismatch')
    for name,a in base.items():
        b=other[name]
        if set(a['records'])!=set(b['records']) or any(a[k]!=b[k] for k in ('assets','supported','queries_without_nominal_match','queries_without_contrast')):
            raise ValueError('Support or query set changed')
        modes={}
        for mode in ('whole','crop','fusion'):
            x=a['records'];y=b['records']
            if any(not x[i][mode] or not y[i][mode] for i in x):raise ValueError('Empty ranked list')
            hit=lambda vec,i:vec[i][mode][0]==rows[i]['taxon']['name']
            modes[mode]=dict(base_nominal_hits=sum(hit(x,i) for i in x),nominal_hits=sum(hit(y,i) for i in y),
                             top1_changes=sum(x[i][mode][0]!=y[i][mode][0] for i in x),
                             complete_list_changes=sum(x[i][mode]!=y[i][mode] for i in x),
                             paired_wins=sum(hit(y,i) and not hit(x,i) for i in x),
                             paired_losses=sum(hit(x,i) and not hit(y,i) for i in x))
        result[name]={k:v for k,v in a.items() if k!='records'}|{'modes':modes}
    return result


def criterion(name,metrics,rankings,bytes_ratio,latency_ratio):
    if name not in METHODS[1:]:raise ValueError('Invalid comparison backend')
    if not np.isfinite(list(metrics.values())+[bytes_ratio,latency_ratio]).all() or min(bytes_ratio,latency_ratio)<=0:
        raise ValueError('Invalid performance metrics')
    stable=all(v['complete_list_changes']==0 for c in rankings.values() for v in c['modes'].values())
    if name=='ort_fp32':
        gates={'max_abs_all_tokens':metrics['max_abs_all_tokens']<=.001,
               'min_cls_cosine':metrics['min_cls_cosine']>=.99999,
               'max_cosine_drift':metrics['max_pairwise_cosine_drift']<=.0001,
               'all_ranked_lists_unchanged':stable}
    else:
        gates={'max_abs_all_tokens':metrics['max_abs_all_tokens']<=.5,
               'min_cls_cosine':metrics['min_cls_cosine']>=.995,
               'max_cosine_drift':metrics['max_pairwise_cosine_drift']<=.01,
               'all_ranked_lists_unchanged':stable,
               'size_at_most_70_percent_fp32':bytes_ratio<=.7,
               'median_latency_at_most_80_percent_fp32':latency_ratio<=.8}
    return {'gates':gates,'passes_predeclared_engineering_gate':all(gates.values())}


def run(folder,plan,runtime,graph_root):
    if sha(plan.read_bytes())!=PLAN:raise ValueError('Frozen plan mismatch')
    if graph_root.exists():raise ValueError('Output graph directory must be new')
    graph_root.mkdir(mode=0o700)
    rows,whole,crops=source_gallery(folder)
    # The helper already checked and did not decode the rights-held closure.
    # Read the pinned complete manifest again solely for component grouping.
    from zipfile import ZipFile
    from experiments.acanthurus_historical_satellite_compare import ARCHIVES,manifest_rows
    name=list(ARCHIVES)[2];archive=folder/name
    if sha(archive.read_bytes())!=ARCHIVES[name]:raise ValueError('Metadata archive mismatch')
    with ZipFile(archive) as z:all_rows=manifest_rows(z,'registry16.json',REG)['rows']
    subsets={'mixed':list(range(14)),'strict_natural':[i for i,r in enumerate(rows) if r['modality']=='natural_underwater']}
    if len(subsets['strict_natural'])!=8:raise ValueError('Frozen subset mismatch')
    inputs=[h.preprocess_image_bytes(v._png(im)) for im in whole+crops]
    def blocked(*a,**kw):raise RuntimeError('Network disallowed for local encoder experiment')
    with patch.object(socket.socket,'connect',blocked),patch.object(socket.socket,'connect_ex',blocked),patch.object(socket,'create_connection',blocked):
        import torch,transformers,safetensors,onnx,onnxruntime as ort
        from onnxruntime.quantization import quantize_dynamic,QuantType
        versions={'torch':torch.__version__,'transformers':transformers.__version__,'safetensors':safetensors.__version__,
                  'onnx':onnx.__version__,'onnxruntime':ort.__version__}
        if tuple(versions.values())!=('2.6.0+cpu','4.48.3','0.5.3','1.17.0','1.22.1'):raise ValueError('Runtime version mismatch')
        d.configure_cpu_threads(torch)
        config=(runtime/'config.json').read_bytes()
        if sha(config)!=q.CONFIG_SHA256:raise ValueError('Config digest mismatch')
        model=h.load_backbone_bytes((runtime/'model.safetensors').read_bytes(),config)
        class Wrapper(torch.nn.Module):
            def __init__(self,mod):super().__init__();self.mod=mod
            def forward(self,pixel_values):
                # Exporter leaves the token length symbolic even for this fixed input.
                # A fixed reshape declares the contract; a different element count fails.
                return self.mod(pixel_values=pixel_values).last_hidden_state.reshape(SHAPE)
        wrap=Wrapper(model).eval();fp=graph_root/'dinov2-fp32.onnx';iq=graph_root/'dinov2-dynamic-int8.onnx'
        start=time.perf_counter()
        with torch.inference_mode():
            torch.onnx.export(wrap,torch.from_numpy(inputs[0]),str(fp),opset_version=17,input_names=['pixel_values'],output_names=['tokens'],dynamo=False,external_data=False,do_constant_folding=True)
        export_time=time.perf_counter()-start
        fpraw,fp_meta=graph_bytes(fp,onnx)
        start=time.perf_counter()
        quantize_dynamic(fp,iq,per_channel=True,weight_type=QuantType.QInt8,op_types_to_quantize=['MatMul','Gemm'],use_external_data_format=False)
        quant_time=time.perf_counter()-start
        iraw,int_meta=graph_bytes(iq,onnx,True)
        opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1;opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL;opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        sess_fp=ort.InferenceSession(fpraw,sess_options=opts,providers=['CPUExecutionProvider'])
        sess_int=ort.InferenceSession(iraw,sess_options=opts,providers=['CPUExecutionProvider'])
        if any(x.get_providers()!=['CPUExecutionProvider'] for x in (sess_fp,sess_int)):raise ValueError('Unexpected provider')
        functions={'torch_fp32':lambda x:h._encode_tokens(model,x),'ort_fp32':lambda x:sess_fp.run(['tokens'],{'pixel_values':x})[0],
                   'ort_dynamic_int8':lambda x:sess_int.run(['tokens'],{'pixel_values':x})[0]}
        outputs={};durations={k:[] for k in METHODS}
        for repeat in range(REPEATS):
            for method in METHODS[repeat:]+METHODS[:repeat]:
                fn=functions[method];tensor(fn(inputs[0]));values=[];elapsed=[]
                for x in inputs:
                    start=time.perf_counter();out=fn(x);elapsed.append(time.perf_counter()-start);values.append(tensor(out).copy())
                durations[method].append(statistics.median(elapsed))
                if method not in outputs:outputs[method]=values
                elif any(not np.array_equal(a,b) for a,b in zip(outputs[method],values)):
                    raise ValueError('Same-backend repeated arrays differ')
    all_ranks={k:comparisons(rows,all_rows,vals,subsets) for k,vals in outputs.items()}
    base=all_ranks['torch_fp32'];diag=ranking_summary(rows,base,base)
    if (diag['mixed']['supported'],diag['mixed']['modes']['crop']['nominal_hits'],diag['strict_natural']['supported'],diag['strict_natural']['modes']['crop']['nominal_hits'])!=(12,9,5,5):raise ValueError('Historical baseline did not replay')
    median={k:statistics.median(v) for k,v in durations.items()}
    checks={}
    for method,meta in (('ort_fp32',fp_meta),('ort_dynamic_int8',int_meta)):
        metrics=compare_outputs(outputs['torch_fp32'],outputs[method]);rankings=ranking_summary(rows,base,all_ranks[method])
        checks[method]=dict(metrics=metrics,ranking=rankings,**criterion(method,metrics,rankings,meta['bytes']/fp_meta['bytes'],median[method]/median['ort_fp32']))
    result=dict(schema='finder-dino-onnx-parity-dev-v1',plan_sha256=PLAN,registry_sha256=REG,boxes_sha256=BOX,holds_sha256=HOLD,
                backbone_sha256=h.BACKBONE_SHA256,runtime=versions,views=28,opset=17,input_shape=list(INPUT),output_shape=list(SHAPE),
                torch_checkpoint_bytes=h.BACKBONE_BYTES,graphs={'ort_fp32':fp_meta,'ort_dynamic_int8':int_meta},
                baseline=diag,comparisons=checks,repeats=REPEATS,repeat_arrays_identical=True,local_cpu_only=True,
                scientific_validation=False,independence_certified=False,training_performed=False,model_eligible=False)
    return result,dict(encoder_median_seconds={k:round(v,6) for k,v in median.items()},repeat_medians_seconds={k:[round(x,6) for x in v] for k,v in durations.items()},export_seconds=round(export_time,6),quantize_seconds=round(quant_time,6))


if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('bank16 plan runtime new_graph_dir')
    result,timing=run(*(Path(x) for x in sys.argv[1:]))
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    print(json.dumps(timing,sort_keys=True,allow_nan=False),file=sys.stderr)
