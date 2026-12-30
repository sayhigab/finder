"""Synthetic only. Never requests URLs or reads real source data."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from finder_audit import finder_stegastes_freeze_sealed as f

KEY = b"synthetic-test-key-not-real-12345"  # 32 bytes below normalized explicitly
KEY = hashlib.sha256(KEY).digest()

def fixture():
    D={}
    for j,(tid,exclude,recent) in f.JOBS.items():
        rs=[];target=j.endswith("_target");n=20 if recent else 40
        offset={"recent_target":0,"recent_negative":100,"historical_target":200,"historical_negative":300}[j]
        for i in range(n):
            uid=9000000+offset+i
            rid=8000000+offset+i
            pid=7000000+offset+i
            # Clearly synthetic geometry; not real geography or iNat records.
            x=(-100 if recent else 10)+(i%10)*.5
            y=(0 if target else 20)+(i//10)*.5
            rs.append({"id":rid,"taxon":{"id":6000000+offset,"name":"Synthetic example",
                "rank":"species","is_active":True,"ancestor_ids":[tid]},
                "community_taxon_id":6000000+offset,"quality_grade":"research","captive":False,
                "num_identification_disagreements":0,"user":{"id":uid},"observed_on":"2024-01-01" if recent else "2020-01-01",
                "place_ids":[6878 if recent else 9999],"obscured":False,"positional_accuracy":100,
                "geojson":{"type":"Point","coordinates":[x,y]},
                "photos":[{"id":pid,"license_code":"cc-by","attribution":"Synthetic credit "+str(uid),
                     "url":"https://"+f.HOST+"/photos/"+str(pid)+"/square.jpg"}]})
        D[j]=rs
    S={"schema":f.VERSION,"snapshot_sha256":{j:"0"*64 for j in f.JOBS},
       "country_place_ids":{"6878":"BR","9999":"US"}}
    return S,D

class FreezeTests(unittest.TestCase):
    def test_deterministic_development_only(self):
        s,d=fixture()
        a,z=f.freeze(KEY,s,d);b,z2=f.freeze(KEY,s,d)
        self.assertEqual(f.canonical(z),f.canonical(z2))
        self.assertEqual(a['sealed_sha256'],f.digest(f.canonical(z)))
        self.assertEqual(f.verify_sealed(f.canonical(z),a['sealed_sha256'],a['selection_sha256']),z)
        self.assertTrue({x['photo_url'] for x in a['selection']}.isdisjoint(x['photo_url'] for x in z['selection']))
        self.assertNotIn('reservation',a)
        self.assertEqual({x['label'] for x in z['selection']},{'stegastes','other_pomacentridae'})
        self.assertTrue(all(x['photo_url'].encode() not in f.canonical(a) for x in z['selection']))
        self.assertEqual(f.canonical(a),f.canonical(b))
        self.assertEqual(len(a["selection"]),40)
        self.assertEqual(a["counts"]["selected"],[20,20])
        self.assertEqual(len({r["photo_hmac"] for r in a["selection"]}),40)
        self.assertEqual(len({r["group_hmac"] for r in a["selection"]}),40)
        for r in a["selection"]:
            self.assertEqual(r["partition"],"development_only")
            self.assertEqual(r["country_metadata"],"US")
            self.assertEqual(r["label_rank"],"genus")
            self.assertFalse(r["model_eligible"])
            self.assertNotIn("coordinates",r)
            self.assertNotIn("observer_id",r)
        self.assertFalse(a["model_eligible"])
        self.assertFalse(a["true_independence_certified"])
        self.assertEqual(f.verify_bundle(f.canonical(a),f.digest(f.canonical(a))),a)
        with self.assertRaises(ValueError):f.verify_bundle(f.canonical(a),"1"*64)

    def test_missing_external_proxy_and_credit_overlap(self):
        s,d=fixture()
        del d["recent_target"][0]["user"]
        with self.assertRaises(ValueError):f.freeze(KEY,s,d)
        s,d=fixture()
        # One historical group must be removed due to the external raw credit.
        d["historical_target"][0]["photos"][0]["attribution"]=d["recent_negative"][0]["photos"][0]["attribution"]
        a,_=f.freeze(KEY,s,d)
        self.assertEqual(a["counts"]["retained_historical"][0],39)

    def test_sealed_alternative_and_rejected_reservation(self):
        s,d=fixture()
        row=d["recent_target"][0]
        p=copy.deepcopy(row["photos"][0]);p["id"]=7999999;p["url"]="https://"+f.HOST+"/photos/7999999/square.jpg"
        row["photos"].append(p)
        a,z=f.freeze(KEY,s,d)
        alt=[x for x in z["selection"] if x["observation_hmac"]==f.token(KEY,"observation",row["id"])]
        self.assertEqual([x["candidate_order"] for x in alt],[1,2])
        self.assertEqual(len(z["reservation"]["external_raw_photo_hmacs"]),41)
        self.assertNotIn("7999999",f.canonical(a).decode())

    def test_bad_photo_and_missing_country(self):
        s,d=fixture()
        r=d["historical_target"][0]
        r["photos"][0]["license_code"]="cc-by-nc"
        self.assertIsNone(f.strict("historical_target",r,set(),s["country_place_ids"]))
        r=d["historical_target"][1];r["place_ids"]=[1234]
        self.assertIsNone(f.strict("historical_target",r,set(),s["country_place_ids"]))
        r=d["historical_target"][2];r["photos"][0]["url"]="https://example.invalid/photos/1/square.jpg"
        self.assertIsNone(f.strict("historical_target",r,set(),s["country_place_ids"]))

    def test_shared_photo_quarantine(self):
        s,d=fixture()
        d["historical_target"][0]["photos"][0]=copy.deepcopy(d["historical_negative"][0]["photos"][0])
        a,_=f.freeze(KEY,s,d)
        self.assertEqual(a["counts"]["retained_historical"],[39,39])

    def test_external_transitive_components_floor(self):
        s,d=fixture()
        for row in d["recent_target"]:
            row["photos"][0]["attribution"]="Synthetic shared credit"
        with self.assertRaises(f.SupportBlocked) as err:
            f.freeze(KEY,s,d)
        q=err.exception.external_support["by_category"]["recent_target"]
        self.assertEqual(q["event_proxies"],20)
        self.assertEqual(q["observer_proxies"],20)
        self.assertEqual(q["components"],1)

    def test_scope_fail_closed(self):
        s,d=fixture()
        d["recent_negative"]=d["recent_negative"][:19]
        with self.assertRaises(ValueError):f.freeze(KEY,s,d)

    def test_cli_and_tampered_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); inp=root/"in";out=root/"out"
            inp.mkdir(mode=0o700);out.mkdir(mode=0o700);seal=root/'seal';seal.mkdir(mode=0o700)
            s,d=fixture()
            def write(name,b):
                with f._root_fd(inp) as fd:f.write_once(fd,name,b)
            write("key.bin",KEY)
            for j,rows in d.items():
                b=f.canonical({"query":f.query_for(j),"response":{"page":1,"per_page":200,
                              "total_results":len(rows),"results":rows}})
                write(j+".json",b);s["snapshot_sha256"][j]=f.digest(b)
            write("spec.json",f.canonical(s))
            cmd=[sys.executable,"-m","finder_audit.finder_stegastes_freeze_sealed","freeze","--private-input",str(inp),"--sealed-output",str(seal),"--private-output",str(out)]
            x=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertNotIn("Synthetic credit",x.stdout)
            self.assertNotIn(str(root),x.stdout)
            report=json.loads(x.stdout);pin=report["bundle_sha256"]
            self.assertFalse((out/"sealed-freeze.json").exists())
            self.assertFalse((seal/"development-freeze.json").exists())
            v=subprocess.run([sys.executable,"-m","finder_audit.finder_stegastes_freeze_sealed","verify-sealed-copy","--sealed-copy",str(seal),"--sha256",report["sealed_sha256"],"--development-selection-sha256",report["selection_sha256"]],capture_output=True,text=True)
            self.assertEqual(v.returncode,0,v.stderr)
            y=subprocess.run([sys.executable,"-m","finder_audit.finder_stegastes_freeze_sealed","verify-copy","--private-copy",str(out),"--sha256",pin],capture_output=True,text=True)
            self.assertEqual(y.returncode,0,y.stderr)
            # Output cannot be overwritten.
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            # Tamper a pin; use separate output to isolate failure.
            a=inp/"recent_target.json";a.write_bytes(a.read_bytes()+b" ")
            out2=root/"out2";out2.mkdir(mode=0o700)
            self.assertEqual(subprocess.run(cmd[:-1]+[str(out2)],capture_output=True).returncode,2)
            self.assertFalse((out2/"development-freeze.json").exists())
            # Private read rejects both symlink and hardlink inputs.
            sy=inp/"sy.json";sy.symlink_to(inp/"key.bin")
            hard=inp/"hard.bin";os.link(inp/"key.bin",hard)
            with f._root_fd(inp) as fd:
                with self.assertRaises(f.NasoFieldError):f.read_private(fd,"sy.json")
                with self.assertRaises(f.NasoFieldError):f.read_private(fd,"hard.bin")
            nested=out/"nested";nested.mkdir(mode=0o700)
            self.assertEqual(subprocess.run(cmd[:-3]+[str(nested),"--private-output",str(out)],capture_output=True).returncode,2)

if __name__=="__main__":unittest.main()
