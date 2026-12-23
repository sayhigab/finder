"""Offline HTML summary and machine-readable paired results."""
from html import escape
import json
from pathlib import Path

def write_report(results,output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    (output/"audit.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
    blocks=[]
    for model,r in results.items():
        blocks.append(f"<h2>{escape(model)}</h2><p>{r['n_test']} test images · Seed {r['seed']}</p>")
        blocks.append('<p class="warning">Split overlaps: '+" · ".join(f"{escape(k)}: {len(v)}" for k,v in r["split_leakage"].items())+"</p>")
        near=r.get("near_duplicates")
        if near is not None:
            state="complete within configured fingerprint threshold" if near["search_complete"] else "INCOMPLETE: "+str(near["stop_reason"])
            blocks.append(f'<p class="warning">Perceptual candidates: {near["candidate_count"]} · '
                          f'{escape(near["algorithm"])} · Hamming distance ≤ {near["threshold"]} · {escape(state)}. '
                          'Manual review required; similarity is not proof of a duplicate. See audit.json.</p>')
        for group,vs in r["metrics"].items():
            has_scores=any(m.get("fixed_true_class_score_drop",{}).get("n",0)>0 for m in vs.values())
            extra_header="<th>True-class score drop (pp; n)</th>" if has_scores else ""
            blocks.append(f"<h3>{escape(group)}</h3><table><thead><tr><th>Input</th><th>n</th><th>Accuracy</th><th>Macro F1</th><th>Drop (pp)</th><th>Label changes</th>{extra_header}</tr></thead><tbody>")
            for name,m in vs.items():
                score=m.get("fixed_true_class_score_drop",{})
                extra=""
                if has_scores:
                    extra=(f"<td>{100*score['mean_drop']:+.1f} (n={score['n']})</td>"
                           if score.get("n") else "<td>Not available</td>")
                blocks.append(f"<tr><td>{escape(name)}</td><td>{m['n']}</td><td><meter min='0' max='1' value='{m['accuracy']}'></meter> {m['accuracy']:.1%}</td><td>{m['macro_f1']:.1%}</td><td>{100*m['accuracy_drop_vs_paired_original']:+.1f}</td><td>{m['prediction_change_rate']:.1%}</td>{extra}</tr>")
            blocks.append("</tbody></table>")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Finder | Audit</title><style>
*{box-sizing:border-box}body{margin:0;background:#f0f2ee;color:#182d29;font:16px system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:40px 24px}header{background:#143e36;color:white;padding:32px;border-radius:12px}h1{font-size:44px;margin:0 0 10px}h2{margin-top:40px}table{width:100%;background:white;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:12px;border-bottom:1px solid #dce2df}th{background:#e2e9e4}.warning{background:#fff2d4;padding:12px;color:#80521b}.scroll{overflow-x:auto}footer{margin:48px 0;color:#516960}</style><main><header><h1>Finder</h1>Visual shortcut and generalization audit</header>
<p>Masking sensitivity is a warning, not causal proof. Declared training groups may not represent a pretrained model's actual training data. Images in sequences may be correlated. Synthetic demo data are not evidence about real wildlife.</p><div class="scroll">"""+ "\n".join(blocks)+"""</div><footer>audit.json contains paired results. Source images and paths are not embedded; group and class labels may still be sensitive.</footer></main></html>"""
    (output/"report.html").write_text(page,encoding="utf-8")
