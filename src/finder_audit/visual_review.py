"""Private, offline candidate review pages with integrity-bound thumbnails."""
import base64
import csv
import hashlib
from html import escape
from io import BytesIO
import json
import math
from pathlib import Path
import uuid

from PIL import Image
from .core import load_manifest
from .dataset_scan import candidate_fields
from .provenance import file_sha256, ordered_image_digest, stable_digest
from .review import DECISIONS
from .design import TOKENS

MAX_ROWS = 5000
MAX_PAGE = 100
MAX_PIXELS = 40_000_000
MAX_HTML = 40 * 1024**2
MAX_INPUT = 16 * 1024**2

TEXT = {
    "en": {
        "title": "Candidate review", "private": "PRIVATE • contains image content",
        "intro": "Inspect both images. Similar backgrounds or camera overlays do not establish duplication.",
        "limited": "The search was incomplete. Unreturned pairs have not been ruled out.",
        "page": "Showing candidates {start}–{end} of {total}.",
        "empty": "No candidates returned in this scan.",
        "sample": "Sample", "download": "Download complete review CSV",
        "progress": "Reviewed", "save": "Download before leaving. Changes are not saved automatically.",
        "unreviewed": "Not reviewed", "duplicate": "Duplicate", "distinct": "Distinct", "uncertain": "Uncertain",
        "caption": "Thumbnails show original raw orientation, not a masked rendering. Inspect originals if uncertain.",
        "continue": "To continue on another page, generate a new page with the downloaded CSV as --previous-review.",
        "noscript": "JavaScript is disabled; use the original CSV instead.",
        "measurement": "Measurements", "candidate": "Candidate", "train": "Train",
        "validation": "Validation", "test": "Test",
    },
    "pt-BR": {
        "title": "Revisão de candidatas", "private": "PRIVADO • contém imagens",
        "intro": "Compare as duas imagens. Fundos ou rodapés semelhantes não comprovam duplicação.",
        "limited": "A busca foi incompleta. Pares não retornados não foram descartados.",
        "page": "Candidatas {start}–{end} de {total}.",
        "empty": "Nenhuma candidata retornada nesta busca.",
        "sample": "Amostra", "download": "Baixar CSV completo de revisão",
        "progress": "Revisadas", "save": "Baixe antes de sair. As mudanças não são salvas automaticamente.",
        "unreviewed": "Não revisada", "duplicate": "Duplicata", "distinct": "Distinta", "uncertain": "Incerta",
        "caption": "Miniaturas mostram a orientação original, sem máscara. Consulte os originais se necessário.",
        "continue": "Para continuar em outra página, gere uma nova com o CSV baixado em --previous-review.",
        "noscript": "JavaScript desativado; use o CSV original.",
        "measurement": "Medições", "candidate": "Candidata", "train": "Treino",
        "validation": "Validação", "test": "Teste",
    },
}
MEASUREMENT_PT = {
    "hamming_distance": "Distância Hamming", "secondary_hamming_distance": "Distância Hamming secundária",
    "mutual_matches": "Correspondências mútuas", "inliers": "Pontos consistentes",
    "inlier_fraction": "Fração consistente", "first_coverage": "Cobertura da primeira imagem",
    "second_coverage": "Cobertura da segunda imagem",
}


def _bounded_bytes(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise ValueError("Review input exceeds 16 MiB")
    return data


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _read_scan(directory, manifest):
    directory = Path(directory)
    rec = json.loads(_bounded_bytes(directory / "run.json"))
    if rec.get("schema_version") != 1 or rec.get("status") != "FINISHED":
        raise ValueError("A finished Finder scan is required")
    config = rec.get("config")
    if not isinstance(config, dict) or config.get("command") not in ("scan", "scan-geometry"):
        raise ValueError("A finished scan or scan-geometry is required")
    if stable_digest(config) != rec.get("config_sha256"):
        raise ValueError("Scan configuration integrity failed")
    uuid.UUID(rec["run_id"])
    if not rec.get("ordered_image_sha256_digest"):
        raise ValueError("Scan has no ordered image inventory; rerun scan")
    if file_sha256(manifest) != rec.get("manifest_sha256"):
        raise ValueError("Manifest differs from original scan")
    data = _bounded_bytes(directory / "scan.json")
    expected = rec.get("artifacts", {}).get("scan.json", {})
    if _sha(data) != expected.get("sha256") or len(data) != expected.get("size_bytes"):
        raise ValueError("Scan artifact integrity failed")
    samples = load_manifest(manifest)
    if ordered_image_digest(samples) != rec["ordered_image_sha256_digest"]:
        raise ValueError("Image bytes differ from original scan")
    scan = json.loads(data)
    if scan.get("schema_version") != 1 or scan.get("sample_count") != len(samples):
        raise ValueError("Unexpected scan sample count or schema")
    return rec, scan, samples, _sha(data)


def _rows(near, samples, previous):
    fields = candidate_fields(near.get("algorithm"))
    candidates = near["candidates"]
    if (type(near.get("search_complete")) is not bool or
            len(candidates) != near.get("candidate_count") or len(candidates) > MAX_ROWS):
        raise ValueError("Invalid or oversized candidate queue; use the CSV for queues over 5000")
    rows, identities = [], {}
    for i, pair in enumerate(candidates):
        a, b = pair["first_sample"], pair["second_sample"]
        if not (type(a) is type(b) is int and 1 <= a < b <= len(samples)):
            raise ValueError("Invalid candidate ordinals")
        if (pair["first_split"] != samples[a-1].split or pair["second_split"] != samples[b-1].split
                or pair["first_split"] == pair["second_split"]):
            raise ValueError("Candidate split mismatch")
        for field in fields[4:]:
            v = pair.get(field, "")
            if v == "" and field == "secondary_hamming_distance":
                continue
            if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
                raise ValueError("Invalid candidate measurement")
        key = tuple(str(pair.get(k, "")) for k in fields)
        if key in identities:
            raise ValueError("Duplicate candidate")
        identities[key] = i
        rows.append(list(key) + ["unreviewed", ""])
    if previous is not None:
        import io
        reader = csv.DictReader(io.StringIO(_bounded_bytes(previous).decode("utf-8-sig"), newline=""))
        if not set(fields + ["decision"]).issubset(reader.fieldnames or []):
            raise ValueError("Previous review missing columns")
        seen = set()
        for row in reader:
            key = tuple(row.get(k, "") for k in fields)
            if key not in identities or key in seen:
                raise ValueError("Previous review changed or repeated a candidate")
            seen.add(key)
            decision = (row.get("decision") or "").strip().lower() or "unreviewed"
            if decision not in DECISIONS:
                raise ValueError("Invalid previous decision")
            rows[identities[key]][-2:] = [decision, row.get("notes") or ""]
        if seen != identities.keys():
            raise ValueError("Previous review missing candidates")
    return fields + ["decision", "notes"], rows


def _thumbnail(path):
    with Image.open(path) as im:
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("Visual review image exceeds 40 million pixels")
        # New raster: don't carry EXIF, ICC, comments or original filename.
        rgb = im.convert("RGB")
        rgb.thumbnail((480, 480), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        rgb.save(buffer, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


CSS = TOKENS + """
main{max-width:1060px;margin:auto;padding:var(--space-6) var(--space-5) var(--space-7)}
header{border-top:4px solid var(--accent-deep);padding:var(--space-3) 0 var(--space-4)}
h1{font-size:clamp(2rem,4.7vw,3rem);margin:var(--space-3) 0 var(--space-2)}
.private{font-weight:700;color:var(--gold);font-size:.87rem}
.toolbar{position:sticky;top:0;z-index:2;background:var(--bg);border-block:1px solid var(--line);padding:var(--space-3) 0;display:flex;align-items:center;gap:var(--space-3);flex-wrap:wrap}
button{background:var(--accent);border:1px solid var(--accent);border-radius:6px;min-height:44px;padding:var(--space-3) var(--space-4);color:var(--paper);font:inherit;font-weight:700;cursor:pointer}
button:hover{background:var(--accent-deep)}
.progress{display:flex;align-items:center;flex:1;gap:var(--space-2);font-size:.9rem;min-width:180px}
.progress strong{font-variant-numeric:tabular-nums;white-space:nowrap}
.progress meter{accent-color:var(--accent);width:100%;max-width:152px;min-width:54px;height:12px}
.toolbar .muted{flex-basis:100%;margin:0;font-size:.85rem}
.card{border-top:1px solid var(--line);margin:var(--space-5) 0;padding:var(--space-5) 0}
.card h2{font-family:var(--serif);font-size:1.5rem;font-weight:600;margin:0 0 var(--space-3)}
.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--space-3)}
figure{margin:0;min-width:0}
img{display:block;width:100%;height:clamp(160px,35vw,360px);object-fit:contain;background:var(--image-stage);border:1px solid var(--image-stage);border-radius:6px}
figcaption{margin-top:var(--space-2);font-size:.9rem;color:var(--muted);overflow-wrap:anywhere}
.measure{display:flex;gap:var(--space-2) var(--space-4);flex-wrap:wrap;font-size:.9rem;margin:var(--space-3) 0}
.measure span{color:var(--muted);font-variant-numeric:tabular-nums}
.decision{display:flex;align-items:center;gap:var(--space-3);background:var(--wash);border:1px solid var(--line);border-radius:var(--radius);padding:var(--space-3) var(--space-4)}
label{font-weight:700;flex:0 0 auto}
select{font:inherit;min-height:44px;padding:var(--space-2);border:1px solid var(--muted);border-radius:6px;background:var(--paper);color:var(--ink);max-width:100%;min-width:180px}
[role=alert]{background:var(--warn-bg);color:var(--gold);border:1px solid var(--warn-line);border-radius:var(--radius);padding:var(--space-3)}
@media(max-width:600px){
 main{padding:var(--space-4)}
 .toolbar{gap:var(--space-2);position:static}.progress{flex-basis:100%}
 .card{padding:var(--space-4) 0;margin:var(--space-4) 0}
 .pair{gap:var(--space-2)}
 .decision{display:grid;gap:var(--space-2);padding:var(--space-3)}
 select{width:100%;min-width:0}
 img{height:clamp(150px,44vw,210px)}
}
"""
SCRIPT = r"""
const state=JSON.parse(document.getElementById('queue').textContent);
const selects=[...document.querySelectorAll('select[data-row]')];
function refresh(){
  const reviewed=state.rows.filter(r=>r[r.length-2]!=='unreviewed').length;
  document.getElementById('progress').textContent=reviewed+' / '+state.rows.length;
  const meter=document.getElementById('review-meter');
  meter.max=Math.max(1,state.rows.length);
  meter.value=reviewed;
}
for(const el of selects) el.addEventListener('change',()=>{
  state.rows[Number(el.dataset.row)][state.columns.length-2]=el.value;
  refresh();
});
function cell(value){return '"'+String(value).replaceAll('"','""')+'"';}
document.getElementById('download').addEventListener('click',()=>{
  const csv=[state.columns,...state.rows].map(r=>r.map(cell).join(',')).join('\r\n')+'\r\n';
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download='review.csv';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
refresh();
"""


def _render(columns, rows, samples, start, limit, text, locale, complete):
    cards, thumbs = [], {}
    end = min(start + limit, len(rows))
    for i in range(start, end):
        row = rows[i]
        figs = []
        for col in (0,1):
            ordinal = int(row[col])
            if ordinal not in thumbs:
                thumbs[ordinal] = _thumbnail(samples[ordinal-1].path)
            caption = f'{text["sample"]} {ordinal} · {text[row[col+2]]}'
            figs.append(f'<figure><img alt="{escape(caption)}" src="{thumbs[ordinal]}"><figcaption>{escape(caption)}</figcaption></figure>')
        measure = []
        for field, val in zip(columns[4:-2], row[4:-2]):
            if val:
                name = MEASUREMENT_PT.get(field, field) if locale == "pt-BR" else field.replace("_"," ").capitalize()
                display = f"{float(val):.1%}" if field in ("inlier_fraction","first_coverage","second_coverage") else val
                measure.append(f'<span>{escape(name)}: {escape(display)}</span>')
        options = "".join(f'<option value="{d}"{" selected" if row[-2]==d else ""}>{escape(text[d])}</option>'
                          for d in ("unreviewed","duplicate","distinct","uncertain"))
        cards.append(f'<section class="card"><h2>{text["candidate"]} {i+1}</h2><div class="pair">{"".join(figs)}</div>'
                     f'<div class="measure" aria-label="{text["measurement"]}">{"".join(measure)}</div>'
                     f'<div class="decision"><label for="row-{i}">{text["candidate"]} {i+1}: </label><select id="row-{i}" data-row="{i}">{options}</select></div></section>')
    payload = json.dumps({"columns":columns,"rows":rows},ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    script_hash = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    policy = f"default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'; base-uri 'none'; form-action 'none'"
    message = text["page"].format(start=start+1,end=end,total=len(rows)) if rows else text["empty"]
    warning = f'<p role="alert">{text["limited"]}</p>' if not complete else ""
    return (f'<!doctype html><html lang="{locale}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{policy}"><title>{text["title"]} · Finder</title><style>{CSS}</style>'
            f'<main><header><h1>{text["title"]}</h1><p>{text["intro"]}</p><p class="private">{text["private"]}</p></header>'
            f'<noscript><p>{text["noscript"]}</p></noscript>{warning}<div class="toolbar"><button id="download">{text["download"]}</button><div class="progress"><span>{text["progress"]}: <strong id="progress" role="status" aria-live="polite"></strong></span><meter id="review-meter" min="0" max="1" value="0" aria-label="{text["progress"]}"></meter></div>'
            f'<p class="muted">{text["save"]}</p></div><p>{message}</p><p class="muted">{text["caption"]}</p>'
            f'{"".join(cards)}<p>{text["continue"]}</p></main><script type="application/json" id="queue">{payload}</script><script>{SCRIPT}</script></html>')


def write_visual_review(directory, manifest, output, *, locale="en", offset=0, limit=50, previous=None):
    if locale not in TEXT or type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= MAX_PAGE:
        raise ValueError("Invalid review locale, offset or page size")
    record, scan, samples, scan_sha = _read_scan(directory, manifest)
    columns, rows = _rows(scan["near_duplicates"], samples, previous)
    if offset and offset >= len(rows):
        raise ValueError("Offset outside candidate queue")
    html = _render(columns, rows, samples, offset, limit, TEXT[locale], locale, scan["near_duplicates"]["search_complete"])
    data = html.encode("utf-8")
    if len(data) > MAX_HTML:
        raise ValueError("Visual page exceeds 40 MiB; use a smaller page")
    if (file_sha256(manifest) != record["manifest_sha256"] or
            ordered_image_digest(samples) != record["ordered_image_sha256_digest"] or
            file_sha256(Path(directory)/"scan.json") != scan_sha):
        raise ValueError("Scan inputs changed while rendering")
    with (Path(output)/"visual_review.html").open("xb") as f:
        f.write(data)
    return {"source_scan_sha256":scan_sha, "source_run_id":record["run_id"],
            "ordered_image_sha256_digest":record["ordered_image_sha256_digest"],
            "candidate_count":len(rows), "displayed_count":min(limit,len(rows)-offset)}
