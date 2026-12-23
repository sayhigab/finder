"""Accessible, offline visual summary and unchanged machine-readable results."""
from html import escape
import json
from pathlib import Path

from .report_text import TEXT

AGGREGATES = ("all_test", "declared_seen_groups", "declared_unseen_groups")
VARIANTS = ("original", "foreground_masked", "background_masked", "random_background_masked")

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
:root{color-scheme:light;--ink:#172e2b;--muted:#536966;--line:#d9e4df;--paper:#fff;--bg:#f1f5f2;--accent:#145e50;--gold:#754913}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1160px;margin:auto;padding:32px 24px 64px}
header{background:#113b33;color:#fff;border-radius:20px;padding:26px 30px;position:relative;overflow:hidden}
header p{color:#d9eee7;max-width:68ch;margin:12px 0 0}
header .brand{font-size:.9rem;font-weight:750;letter-spacing:.12em}
header h1{font-size:clamp(1.75rem,4.3vw,2.7rem);line-height:1.12;margin:10px 0 6px;max-width:26ch}
.eyebrow{font-size:.78rem;letter-spacing:.09em;font-weight:750;text-transform:uppercase;color:var(--muted);margin:0}
header .eyebrow{color:#c5e5da}
.notice{background:#fff8e9;border:1px solid #ead7ac;border-left:5px solid #a87932;border-radius:12px;padding:16px 20px;margin-top:20px;color:var(--gold)}
.notice strong{display:block;margin-bottom:3px}.notice p{margin:3px 0}.notice details{border:0;padding:5px 0 0;margin:5px 0 0}.notice details summary{font-size:.88rem}.notice details[open]>summary{margin-bottom:5px}.mobile-hint{display:none}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 24px}
nav a,.back{color:var(--accent);font-weight:650;text-decoration:none}
nav a{display:inline-block;padding:8px 12px;border:1px solid var(--line);border-radius:9px;background:var(--paper)}
a:hover{text-decoration:underline}
a:focus-visible,summary:focus-visible,.table-wrap:focus-visible{outline:3px solid #296e9f;outline-offset:3px}
.model{background:var(--paper);border:1px solid var(--line);border-radius:18px;padding:28px;margin:24px 0}
h2,h3,h4{line-height:1.25;overflow-wrap:anywhere}h2{font-size:1.85rem;margin:0 0 6px}h3{font-size:1.25rem;margin:28px 0 8px}h4{font-size:1rem;margin:16px 0 8px}
p{margin:8px 0}.muted{color:var(--muted);font-size:.93rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0}
.card{border:1px solid var(--line);border-radius:12px;padding:15px 16px;min-width:0;background:#f8faf8}
.card dt{font-size:.83rem;color:var(--muted);font-weight:650}.card dd{font-size:clamp(1.35rem,3vw,1.8rem);font-weight:750;line-height:1.2;margin:6px 0 0;overflow-wrap:anywhere}
.card dd.small{font-size:1rem;line-height:1.4}
.panel{border:1px solid var(--line);border-radius:12px;padding:17px;margin-top:12px}
.panel h3{margin:0 0 7px}.panel .cards{margin:10px 0}
.pill{display:inline-block;font-weight:700;font-size:.88rem;padding:4px 10px;border-radius:999px;background:#e5efeb;color:var(--ink)}
.pill.warn{background:#f8ebd1;color:var(--gold)}
.table-wrap{overflow-x:auto;margin:10px 0 18px;border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;min-width:770px;font-variant-numeric:tabular-nums;font-size:.86rem}
.matched-table table{min-width:1000px}
th,td{padding:12px 10px;text-align:left;vertical-align:middle;border-bottom:1px solid var(--line)}
th{background:#edf3ef;color:#294b44;font-weight:750}tr:last-child td,tr:last-child th{border-bottom:0}
tbody th{background:var(--paper);font-weight:650;min-width:145px;max-width:220px}
td{white-space:nowrap}.accuracy{min-width:130px}.accuracy meter{display:block;margin-top:4px;width:105px;height:11px;accent-color:var(--accent)}
meter::-webkit-meter-optimum-value{background:var(--accent)}
details{border:1px solid var(--line);border-radius:10px;padding:12px 15px;margin:10px 0}
summary{cursor:pointer;font-weight:720;line-height:1.4;overflow-wrap:anywhere}
details details{background:#f8faf8}details[open]>summary{margin-bottom:12px}
footer{color:var(--muted);max-width:90ch}
@media(max-width:560px){main{padding:14px 12px 32px}header{padding:19px 18px;border-radius:14px}.model{padding:18px 14px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.card{padding:12px 10px}.card dd{font-size:1.35rem}.panel{padding:12px}.mobile-hint{display:block;color:var(--muted);font-size:.85rem;margin:6px 0}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{main{padding:0}header{background:#fff;color:#000;border:1px solid #aaa}header p,header .eyebrow{color:#333}nav,.back{display:none}.model{break-inside:avoid}.table-wrap{overflow:visible}table,.matched-table table{min-width:0;font-size:9pt}th,td{padding:5px}}
"""


def _num(value, locale, *, signed=False):
    # Do not display negative zero for tiny floating-point residuals.
    value = 0.0 if round(value, 1) == 0 else value
    s = f"{value:+.1f}" if signed else f"{value:.1f}"
    return s.replace(".", ",") if locale == "pt-BR" else s


def _pct(value, locale):
    return _num(100 * value, locale) + "%"


def _pp(value, locale):
    return _num(100 * value, locale, signed=True)


def _card(label, value, small=False):
    attr = ' class="small"' if small else ""
    return f'<div class="card"><dt>{escape(label)}</dt><dd{attr}>{escape(str(value))}</dd></div>'


def _group_name(group, t):
    if group in t:
        return t[group]
    if group.startswith("group:"):
        return f"{t['group_label']}: {group[6:]}"
    if group.startswith("class:"):
        return f"{t['class_label']}: {group[6:]}"
    return group


def _metric_table(variants, title, t, locale):
    headers = [t[key] for key in ("variant", "n", "accuracy", "paired_original", "macro_f1", "drop", "changes", "fixed")]
    out = [f'<h4>{escape(title)}</h4><p class="mobile-hint">{escape(t["table_hint"])}</p><div class="table-wrap" tabindex="0" role="region" aria-label="{escape(title)}"><table>',
           "<thead><tr>" + "".join(f'<th scope="col">{escape(h)}</th>' for h in headers) + "</tr></thead><tbody>"]
    for name in VARIANTS:
        if name not in variants:
            continue
        m = variants[name]
        score = m.get("fixed_true_class_score_drop", {})
        score_text = (f"{_pp(score['mean_drop'], locale)} (n={score['n']})"
                      if score.get("n") else t["no_support"])
        accuracy = float(m["accuracy"])
        out.append(f'<tr><th scope="row">{escape(t[name])}</th><td>{int(m["n"])}</td>'
                   f'<td class="accuracy">{_pct(accuracy,locale)}<meter min="0" max="1" value="{accuracy:.8f}" aria-label="{escape(t["accuracy"])}"></meter></td>'
                   f'<td>{_pct(accuracy+m["accuracy_drop_vs_paired_original"],locale)}</td>'
                   f'<td>{_pct(m["macro_f1"],locale)}</td><td>{_pp(m["accuracy_drop_vs_paired_original"],locale)}</td>'
                   f'<td>{_pct(m["prediction_change_rate"],locale)}</td><td>{escape(score_text)}</td></tr>')
    out.append("</tbody></table></div>")
    return "".join(out)


def _overview(result, t, locale):
    metrics = result["metrics"]
    original = metrics["all_test"]["original"]
    seen = metrics.get("declared_seen_groups", {}).get("original")
    unseen = metrics.get("declared_unseen_groups", {}).get("original")
    cards = [
        _card(t["samples"], result["n_test"]),
        _card(t["original_accuracy"], _pct(original["accuracy"], locale)),
        _card(t["seen_accuracy"] + (f" (n={seen['n']})" if seen else ""), _pct(seen["accuracy"], locale) if seen else t["no_support"], not seen),
        _card(t["unseen_accuracy"] + (f" (n={unseen['n']})" if unseen else ""), _pct(unseen["accuracy"], locale) if unseen else t["no_support"], not unseen),
        _card(t["gap"], _pp(seen["accuracy"]-unseen["accuracy"], locale) + " pp" if seen and unseen else t["no_support"], not (seen and unseen)),
    ]
    return '<dl class="cards">' + "".join(cards) + '</dl>'


def _leakage(result, t):
    counts = result["split_leakage"]
    out = [f'<div class="panel"><h3>{escape(t["split"])}</h3><p class="muted">{escape(t["split_intro"])}</p><dl class="cards">']
    out.extend(_card(t[key], len(counts.get(key, []))) for key in ("group", "sequence", "pixels"))
    out.append("</dl>")
    near = result.get("near_duplicates")
    if near is None:
        out.append(f'<p><strong>{escape(t["perceptual"])}:</strong> <span class="pill">{escape(t["not_scanned"])}</span></p>')
    else:
        state = t["search_complete"] if near["search_complete"] else t["search_incomplete"]
        out.append(f'<p><strong>{escape(t["perceptual"])}: {int(near["candidate_count"])}</strong> · '
                   f'{escape(t["algorithm"])}: {escape(str(near["algorithm"]))} · {escape(t["hamming"])} {int(near["threshold"])}<br>'
                   f'<span class="pill{" warn" if not near["search_complete"] else ""}">{escape(state)}</span></p>'
                   f'<p class="muted">{escape(t["perceptual_intro"])}</p>')
    out.append("</div>")
    return "".join(out)


def _cluster(result, t, locale):
    summary = result["metrics"]["all_test"]["original"].get("camera_cluster_summary")
    if not summary:
        return ""
    interval = summary.get("bootstrap_95")
    value = f'{_pct(interval[0],locale)} – {_pct(interval[1],locale)}' if interval is not None else t["no_support"]
    return (f'<div class="panel"><h3>{escape(t["cluster"])}</h3><p class="muted">{escape(t["cluster_intro"])}</p>'
            '<dl class="cards">' + _card(t["clusters"], summary["n_groups"])
            + _card(t["equal_camera"], _pct(summary["equal_camera_accuracy"], locale))
            + _card(t["interval"], value, True) + "</dl></div>")


def _matched_table(result, t, locale):
    title = t["matched_title"]
    out = [f'<div class="panel"><h3>{escape(title)}</h3>']
    matched = result.get("matched_control")
    if matched is None:
        return "".join(out) + f'<p class="muted">{escape(t["matched_legacy"])}</p></div>'
    headers = [t[key] for key in ("matched_subset", "matched_support", "original",
               "matched_fg", "matched_bg", "matched_contrast", "matched_score",
               "matched_camera", "matched_interval")]
    out.append(f'<p class="muted">{escape(t["matched_intro"])}</p>'
               f'<p class="mobile-hint">{escape(t["table_hint"])}</p>'
               f'<div class="table-wrap matched-table" tabindex="0" role="region" aria-label="{escape(title)}">'
               '<table><thead><tr>' + "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
               + '</tr></thead><tbody>')
    for group in AGGREGATES:
        if group not in matched:
            continue
        m = matched[group]
        score = m["fixed_true_class"]
        cluster = m["camera_cluster"]
        interval = cluster["bootstrap_95"]
        values = [f'{m["n"]} / {m["total_n"]}']
        values.extend(_pct(m[k], locale) if m[k] is not None else t["no_support"]
                      for k in ("original_accuracy", "foreground_accuracy", "control_accuracy"))
        values.append(_pp(m["accuracy_contrast"], locale) if m["n"] else t["no_support"])
        values.append(f'{_pp(score["contrast"],locale)} (n={score["n"]})'
                      if score["n"] else f'{t["no_support"]} (n=0)')
        values.append(f'{_pp(cluster["equal_camera_contrast"],locale)} ({cluster["n_groups"]})'
                      if cluster["n_groups"] else t["no_support"])
        values.append(f'{_pp(interval[0],locale)} – {_pp(interval[1],locale)}'
                      if interval is not None else t["no_support"])
        out.append(f'<tr><th scope="row">{escape(t[group])}</th>'
                   + "".join(f'<td>{escape(value)}</td>' for value in values) + '</tr>')
    return "".join(out) + '</tbody></table></div></div>'


def _event_table(result, t, locale):
    title = t["event_title"]
    out = [f'<div class="panel"><h3>{escape(title)}</h3>']
    support = result.get("event_support")
    if support is None:
        return "".join(out) + f'<p class="muted">{escape(t["event_legacy"])}</p></div>'
    headers = [t[k] for k in ("matched_subset", "event_metric", "event_images_events",
               "event_burst", "event_mixed", "event_equal", "event_camera_equal", "event_interval")]
    out.append(f'<p class="muted">{escape(t["event_intro"])}</p>'
               f'<p class="mobile-hint">{escape(t["table_hint"])}</p>'
               f'<div class="table-wrap matched-table" tabindex="0" role="region" aria-label="{escape(title)}">'
               '<table><thead><tr>' + "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
               + '</tr></thead><tbody>')
    for group in AGGREGATES:
        for key, name in (("original_accuracy", "event_original"),
                          ("matched_control_contrast", "event_contrast")):
            if group not in support or key not in support[group]:
                continue
            m = support[group][key]
            fmt = _pct if key == "original_accuracy" else _pp
            values = [t[name], f'{m["n_images"]} / {m["n_events"]} / {m["n_groups"]}',
                      f'{m["multi_image_events"]} / {m["max_images_per_event"]}',
                      f'{m["mixed_label_events"]} / {m["single_event_groups"]}']
            values.extend(fmt(m[k], locale) if m[k] is not None else t["no_support"]
                          for k in ("equal_event_mean", "equal_camera_event_mean"))
            interval = m["hierarchical_bootstrap_95"]
            reason = m.get("interval_unavailable_reason")
            values.append(f'{fmt(interval[0],locale)} – {fmt(interval[1],locale)}'
                          if interval is not None else t.get("event_reason_"+str(reason),t["no_support"]))
            out.append(f'<tr><th scope="row">{escape(t[group])}</th>'
                       + "".join(f'<td>{escape(value)}</td>' for value in values[:-1])
                       + f'<td style="white-space:normal;min-width:120px">{escape(values[-1])}</td></tr>')
    return "".join(out) + '</tbody></table></div></div>'


def write_report(results, output, *, locale="en", summary_only=False, synthetic=False, include_json=True):
    """Write JSON unchanged, and an HTML report in English or Brazilian Portuguese.

    summary_only omits group/class breakdowns from HTML, not the detailed JSON.
    Model names and aggregate metrics remain visible.
    """
    if locale not in TEXT:
        raise ValueError("Unsupported report locale")
    t = TEXT[locale]
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if include_json:
        (output/"audit.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    model_names = {name: t[name] if name in ("raw_pixels","foreground_control","custom_model") else name
                   for name in results}
    nav = [f'<a href="#model-{i}">{escape(model_names[name])}</a>' for i,name in enumerate(results,1)]
    privacy = t["summary_privacy"] if summary_only else t["privacy"]
    parts = [
        f'<!doctype html><html lang="{locale}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:">'
        f'<title>Finder | {escape(t["title"])}</title><style>{CSS}</style></head><body><main id="overview">',
        f'<header><p class="brand">FINDER</p><p class="eyebrow">{escape(t["demo"] if synthetic else t["audit"])}</p>'
        f'<h1>{escape(t["title"])}</h1><p>{escape(t["subtitle"])}</p></header>',
        f'<aside class="notice"><strong>{escape(t["limits"])}</strong><p>{escape(t["limits_short"])}</p>'
        + (f'<p>{escape(t["demo_note"])}</p>' if synthetic else "")
        + f'<details><summary>{escape(t["limits_expand"])}</summary><p>{escape(t["limits_body"])}</p><p>{escape(privacy)}</p></details></aside>',
        f'<h2 style="margin-top:24px">{escape(t["overview"])}</h2><nav aria-label="{escape(t["overview"])}">'
        + "".join(nav) + "</nav>",
    ]
    for i,(model,result) in enumerate(results.items(),1):
        parts.append(f'<section class="model" id="model-{i}"><p class="eyebrow">{escape(t["model"])} {i:02d}</p>'
                     f'<h2>{escape(model_names[model])}</h2><p class="muted">{escape(t["seed"])}: {int(result["seed"])}</p>')
        parts.append(_overview(result,t,locale))
        parts.append(_leakage(result,t))
        parts.append(_cluster(result,t,locale))
        parts.append(_matched_table(result,t,locale))
        parts.append(_event_table(result,t,locale))
        parts.append(f'<h3>{escape(t["paired"])}</h3><p class="muted">{escape(t["paired_intro"])}</p>'
                     f'<p class="muted">{escape(t["fixed_intro"])}</p>')
        for group in AGGREGATES:
            if group in result["metrics"]:
                parts.append(_metric_table(result["metrics"][group], t[group],t,locale))
        details = [key for key in result["metrics"] if key not in AGGREGATES]
        if summary_only:
            parts.append(f'<p class="muted">{escape(t["detail_hidden"])}</p>')
        elif details:
            parts.append(f'<details><summary>{escape(t["details"])} ({len(details)})</summary><p class="muted">{escape(t["detail_note"])}</p>')
            for key in details:
                name = _group_name(key,t)
                parts.append(f'<details><summary>{escape(name)}</summary>'
                             + _metric_table(result["metrics"][key],name,t,locale) + "</details>")
            parts.append("</details>")
        parts.append(f'<a class="back" href="#overview">{escape(t["back"])}</a></section>')
    parts.append(f'<footer>{escape(t["footer"] if include_json else t["source_footer"])}</footer></main></body></html>')
    (output/"report.html").write_text("\n".join(parts),encoding="utf-8")
