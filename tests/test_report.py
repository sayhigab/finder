from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from finder_audit.core import Sample, audit
from finder_audit.report import write_report
from finder_audit.report_text import TEXT


def result(root):
    # One image has a full-frame annotation, so its random background control
    # is absent. This makes the random-control subset differ from all_test.
    a, b = root/"a.png", root/"b.png"
    Image.new("RGB", (10,10), "white").save(a)
    Image.new("RGB", (10,10), "black").save(b)
    samples = [
        Sample(a,"<class&>","test","private-camera","event",(0,0,10,10)),
        Sample(b,"<class&>","test","other-camera","event",(0,0,3,3)),
    ]
    return audit(samples,lambda im: ("<class&>",.8,{"<class&>":.8,"other":.2}))


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
        self.attrs=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
        self.attrs.append(dict(attrs))


class ReportTests(unittest.TestCase):
    def test_locale_complete(self):
        self.assertEqual(set(TEXT["en"]),set(TEXT["pt-BR"]))

    def test_identifiers_escaped_and_json_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            r=result(root)
            model="<script>alert(1)</script>"
            write_report({model:r},root/"en")
            write_report({model:r},root/"pt",locale="pt-BR",summary_only=True)
            en=(root/"en/report.html").read_text(encoding="utf-8")
            pt=(root/"pt/report.html").read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;",en)
            self.assertNotIn("<script>",en)
            self.assertIn("private-camera",en)
            self.assertIn("&lt;class&amp;&gt;",en)
            self.assertNotIn("private-camera",pt)
            self.assertNotIn("&lt;class&amp;&gt;",pt)
            self.assertIn('lang="pt-BR"',pt)
            self.assertIn("Indisponível",pt)
            self.assertIn("100,0%",pt)
            self.assertIn("audit.json contém registros detalhados",pt)
            self.assertIn("Primeiro plano versus controle de mesma área",pt)
            self.assertIn("Suporte por evento de captura",pt)
            self.assertIn("2 / 2 / 2",pt)
            self.assertIn("Menos de cinco câmeras",pt)
            self.assertIn("1 / 2",pt)
            self.assertEqual(json.loads((root/"pt/audit.json").read_text()),{model:r})
            self.assertEqual((root/"pt/audit.json").read_bytes(),(root/"en/audit.json").read_bytes())
            parser=Elements()
            parser.feed(en)
            self.assertIn("details",parser.tags)
            self.assertIn("meter",parser.tags)
            self.assertNotIn("script",parser.tags)
            self.assertTrue(all(not any(value.startswith(("http://","https://")) for value in attrs.values() if value)
                                for attrs in parser.attrs))
            self.assertNotIn(str(root),en)

    def test_model_comparison_links_and_missing_support(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=result(root)
            write_report({"a":r,"b":r},root/"compare")
            html=(root/"compare/report.html").read_text()
            self.assertIn('class="table-wrap comparison"',html)
            self.assertIn('<a href="#model-1">a</a>',html)
            self.assertIn('<a href="#model-2">b</a>',html)
            self.assertIn("Not available",html)
            self.assertEqual(json.loads((root/"compare/audit.json").read_text()),{"a":r,"b":r})

    def test_missing_seen_unseen_and_random_control_support(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=result(root)
            self.assertEqual(r["metrics"]["all_test"]["random_background_masked"]["n"],1)
            self.assertNotIn("declared_seen_groups",r["metrics"])
            write_report({"custom_model":r},root/"report")
            html=(root/"report/report.html").read_text()
            self.assertIn("Not available",html)
            self.assertIn("Not scanned",html)
            self.assertIn("Random background mask (same area)</th><td>1</td>",html)
            self.assertIn("Paired original",html)
            self.assertIn("Foreground vs same-area control",html)
            self.assertIn("1 / 2",html)
            self.assertIn("True-class score difference",html)
            self.assertIn("at least five groups",html)

    def test_older_audit_does_not_invent_matched_values(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=result(root)
            del r["matched_control"]
            del r["event_support"]
            write_report({"custom_model":r},root/"report")
            html=(root/"report/report.html").read_text()
            self.assertIn("This audit predates the matched-control summary",html)
            self.assertNotIn("Matched / total",html)
            self.assertIn("This audit predates the capture-event summary",html)
            self.assertEqual(json.loads((root/"report/audit.json").read_text()),{"custom_model":r})

    def test_cli_report_locale_and_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"demo"
            cwd=Path(__file__).resolve().parents[1]
            env={**os.environ,"PYTHONPATH":str(cwd/"src")}
            result=subprocess.run([sys.executable,"-m","finder_audit","demo","--output",str(out),
                 "--report-locale","pt-BR","--report-summary-only"],cwd=cwd,env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            page=(out/"report.html").read_text(encoding="utf-8")
            self.assertIn("Demonstração sintética",page)
            self.assertIn("Atalho sintético conhecido",page)
            audit_data=json.loads((out/"audit.json").read_text())
            self.assertEqual(audit_data["raw_pixels"]["metrics"]["all_test"]["original"]["fixed_true_class_score_drop"]["n"],160)
            self.assertNotIn("Expandir resultados por câmera e classe",page)
            record=json.loads((out/"run.json").read_text())
            self.assertEqual(record["config"]["report_locale"],"pt-BR")
            self.assertTrue(record["config"]["report_summary_only"])
            self.assertEqual(record["status"],"FINISHED")

    def test_rerender_existing_verified_run_without_model_or_json_copy(self):
        from finder_audit.provenance import record_run
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source"
            r=result(root)
            with record_run(source,{"command":"audit","seed":42}):
                write_report({"custom_model":r},source)
            before=(source/"audit.json").read_bytes()
            cwd=Path(__file__).resolve().parents[1]
            env={**os.environ,"PYTHONPATH":str(cwd/"src")}
            cmd=[sys.executable,"-m","finder_audit","render-report","--run",str(source),
                 "--report-locale","pt-BR","--report-summary-only","--output",str(root/"rendered")]
            completed=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)
            self.assertEqual(before,(source/"audit.json").read_bytes())
            self.assertFalse((root/"rendered/audit.json").exists())
            page=(root/"rendered/report.html").read_text(encoding="utf-8")
            self.assertNotIn("private-camera",page)
            self.assertIn("execução original mantém audit.json",page)
            record=json.loads((root/"rendered/run.json").read_text())
            self.assertEqual(set(record["artifacts"]),{"report.html"})
            self.assertEqual(record["config"]["source_audit_sha256"],
                             json.loads((source/"run.json").read_text())["artifacts"]["audit.json"]["sha256"])
            with (source/"audit.json").open("a") as handle: handle.write(" ")
            cmd[-1]=str(root/"tampered")
            failure=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True)
            self.assertNotEqual(failure.returncode,0)
            self.assertIn("Audit integrity check failed",failure.stderr)
            self.assertFalse((root/"tampered").exists())
