import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit.metadata_report import render_metadata_report, load_completed_metadata


ROOT=Path(__file__).resolve().parents[1]


class MetadataReportTests(unittest.TestCase):
    def test_cct_real_aggregate_localized_and_no_untrusted_text(self):
        source=json.loads((ROOT/"experiments/KAROO_SEQUENCE_METRICS.json").read_text())
        report=source["preflight"]
        assignment=source["assignments"]["location"]
        report["split_plan"]=assignment["split_plan"]
        report["annotation_support"]["split_coverage"]=assignment["coverage"]
        report["private_extra"]="<script>alert('PRIVATE')</script>"
        report["limitations"]=["PRIVATE"]
        en=render_metadata_report(report,"coco-camtrap","en")
        pt=render_metadata_report(report,"coco-camtrap","pt-BR")
        self.assertIn("38,293",en)
        self.assertIn("38.293",pt)
        self.assertIn("14.900",pt)
        self.assertIn("14.889",pt)
        self.assertIn("Ausentes do treino",pt)
        self.assertIn("Pré-verificação de metadados",pt)
        self.assertNotIn("PRIVATE",pt)
        self.assertNotIn("<script",pt)
        self.assertIn("default-src 'none'",pt)
        self.assertIn('lang="pt-BR"',pt)

    def test_dp_missing_plan_and_legacy_group(self):
        source=json.loads((ROOT/"experiments/GBIF_CAMTRAP_METRICS.json").read_text())
        r=source["preflight"]
        no_plan=render_metadata_report(r,"camtrap-dp","pt-BR")
        self.assertIn("Nenhum plano informado",no_plan)
        self.assertIn("21.396",no_plan)
        self.assertNotIn("Grupos conexos",no_plan)
        components=json.loads((ROOT/"experiments/GBIF_COMPONENTS_METRICS.json").read_text())
        r["location_device_components"]=components["components"]
        r["location_device_components"]["split_plan"]=components["location_assignment"]["component_overlap"]
        r["split_plan"]=source["location_assignment"]["split_plan"]
        html=render_metadata_report(r,"camtrap-dp","pt-BR")
        self.assertIn("3.452",html)
        self.assertIn("16,1%",html)
        self.assertIn("Grupos conjuntos",html)
        self.assertNotIn("Nenhum plano informado",html)

    def test_numeric_allowlist_rejects_invalid_value(self):
        r={"schema_version":1,"dataset_format":"COCO Camera Traps",
           "counts":{"image_records":"<script>bad</script>"}}
        with self.assertRaisesRegex(ValueError,"numeric metadata"):
            render_metadata_report(r,"coco-camtrap")

    def test_cli_and_verified_rerender(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            metadata=root/"cct.json"
            metadata.write_text(json.dumps({
                "images":[{"id":"PRIVATE_IMAGE","file_name":"PRIVATE_FILE.jpg","seq_id":"PRIVATE_EVENT","location":"PRIVATE_LOCATION"}],
                "annotations":[{"id":"PRIVATE_ANNOTATION","image_id":"PRIVATE_IMAGE","category_id":0,"sequence_level_annotation":True}],
                "categories":[{"id":0,"name":"PRIVATE_SPECIES"}]}))
            run=root/"run"
            env={**os.environ,"PYTHONPATH":str(ROOT/"src")}
            def cli(*args):
                return subprocess.run([sys.executable,"-m","finder_audit",*map(str,args)],
                                      cwd=ROOT,env=env,capture_output=True,text=True)
            r=cli("coco-camtrap","--metadata",metadata,"--output",run,"--report-locale","pt-BR")
            self.assertEqual(r.returncode,0,r.stderr)
            record,report=load_completed_metadata(run)
            self.assertEqual(record["artifacts"]["report.html"]["sha256"],
                             hashlib.sha256((run/"report.html").read_bytes()).hexdigest())
            self.assertEqual(report["counts"]["image_records"],1)
            self.assertNotIn("PRIVATE",(run/"report.html").read_text())
            self.assertIn("Geometria das caixas declaradas",(run/"report.html").read_text())
            self.assertIn("Anotações sem caixa",(run/"report.html").read_text())
            self.assertEqual(report["box_geometry"]["annotation_states"]["absent"],1)
            before={p.name:p.read_bytes() for p in run.iterdir()}
            metadata.unlink()
            out=root/"new"
            r=cli("render-metadata-report","--run",run,"--output",out,"--report-locale","en")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("Dataset metadata preflight",(out/"report.html").read_text())
            self.assertEqual(before,{p.name:p.read_bytes() for p in run.iterdir()})
            self.assertEqual(json.loads((out/"run.json").read_text())["status"],"FINISHED")
            (run/"coco_camtrap.json").write_text("{}")
            r=cli("render-metadata-report","--run",run,"--output",root/"bad")
            self.assertNotEqual(r.returncode,0)
            self.assertIn("integrity check failed",r.stderr)
            self.assertFalse((root/"bad").exists())

    def test_iwildcam_cli_distinguishes_id_ood(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            f=p/"metadata.csv"
            f.write_text("split,filename,y,location_remapped,sequence_remapped\ntrain,a.jpg,0,1,1\nid_val,b.jpg,0,1,2\ntest,c.jpg,1,2,3\n")
            r=subprocess.run([sys.executable,"-m","finder_audit","iwildcam","--metadata",str(f),
                              "--output",str(p/"out"),"--report-locale","pt-BR"],
                             cwd=ROOT,env={**os.environ,"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            html=(p/"out/report.html").read_text()
            self.assertIn("Validação no domínio",html)
            self.assertIn("fora do domínio",html)
            self.assertIn("pode ser intencional",html)
            self.assertIn("partições não contêm registros",html)
