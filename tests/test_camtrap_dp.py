import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.camtrap_dp import audit_camtrap_dp, PROFILE_ROOT, GBIF_PROFILE, GBIF_SCHEMA_ROOT


START = "2020-01-01T00:00:00Z"
END = "2020-01-02T00:00:00Z"
TIME = "2020-01-01T12:00:00Z"


def csv_write(path, rows):
    fields = sorted({k for r in rows for k in r})
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def deployment(key,location="PRIVATE_LOCATION",camera="PRIVATE_CAMERA"):
    return {"deploymentID":key,"locationID":location,"cameraID":camera,
            "deploymentStart":START,"deploymentEnd":END,"latitude":-12.123456,
            "longitude":3.0123456}


def media(key,deploy,public="true",path="https://private.invalid/SECRET"):
    return {"mediaID":key,"deploymentID":deploy,"timestamp":TIME,"filePath":path,
            "filePublic":public,"fileMediatype":"image/jpeg"}


def obs(key,deploy,mid="",event="PRIVATE_EVENT",level="media",kind="animal",**kwargs):
    return {"observationID":key,"deploymentID":deploy,"mediaID":mid,"eventID":event,
            "eventStart":START,"eventEnd":END,"observationLevel":level,
            "observationType":kind,"scientificName":"PRIVATE_TAXON",
            "bboxX":"0.1","bboxY":"0.1","bboxWidth":"0.2","bboxHeight":"0.2",**kwargs}


class CamtrapDPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.package=self.root/"datapackage.json"
        self.data={"profile":PROFILE_ROOT+"camtrap-dp-profile.json","title":"PRIVATE_TITLE",
                   "resources":[{"name":t,"schema":PROFILE_ROOT+t+"-table-schema.json","path":t+".csv"}
                                for t in ("deployments","media","observations")]+
                               [{"name":"individuals","data":[{"id":"PRIVATE_PERSON"}]}]}
        self.package.write_text(json.dumps(self.data))
        self.deployments=[deployment("d1"),deployment("d2")]
        self.media=[media("m1","d1"),media("m2","d2",public="false")]
        self.observations=[obs("o1","d1","m1",event="e1"),obs("o2","d2","m2",event="e2")]
        self.write()

    def write(self):
        for key in ("deployments","media","observations"):
            csv_write(self.root/(key+".csv"),getattr(self,key))

    def test_aggregate_only_and_no_network(self):
        with patch("urllib.request.urlopen",side_effect=AssertionError("Must not fetch media")):
            result=audit_camtrap_dp(self.package)
        self.assertEqual(result["image_readiness"]["public_single_animal_box_event_candidates"],1)
        self.assertEqual(result["image_readiness"]["declared_nonpublic"],1)
        self.assertEqual(result["counts"]["repeated_media_references"],1)
        self.assertIsNone(result["split_plan"])
        payload=json.dumps(result)
        for private in ("PRIVATE_","private.invalid","SECRET","12.123456"):
            self.assertNotIn(private,payload)
        self.assertEqual(result["source_sha256"]["media"],
                         hashlib.sha256((self.root/"media.csv").read_bytes()).hexdigest())

    def test_candidate_support_separates_repeated_frames_from_units_and_missing_keys(self):
        self.media[1]["filePublic"]="true"
        self.deployments[1]["locationID"]=""
        self.deployments[1]["cameraID"]=""
        self.observations[1]["scientificName"]="PRIVATE_OTHER_TAXON"
        self.media.append(media("m3","d1"))
        self.observations.append(obs("o3","d1","m3",event="e1"))
        self.write()
        splits=self.root/"splits.csv"
        csv_write(splits,[{"deploymentID":"d1","split":"train"},{"deploymentID":"d2","split":"test"}])
        report=audit_camtrap_dp(self.package,splits)
        support=report["candidate_support"]
        self.assertEqual(support["candidate_images"],3)
        self.assertEqual(support["deployments"],2)
        self.assertEqual(support["event_ids"],2)
        self.assertEqual(support["largest_event_images"],2)
        self.assertEqual(support["categories"],2)
        self.assertEqual(support["categories_with_one_event"],2)
        self.assertEqual(support["location_ids"],1)
        self.assertEqual(support["images_without_location"],1)
        self.assertEqual(support["images_without_device"],1)
        self.assertEqual(support["categories_with_zero_known_locations"],1)
        self.assertEqual(support["categories_with_one_known_location"],1)
        self.assertEqual(support["by_split"]["train"]["candidate_images"],2)
        self.assertEqual(support["by_split"]["validation"]["candidate_images"],0)
        self.assertEqual(support["by_split"]["test"]["categories_absent_from_train"],1)
        self.assertNotIn("PRIVATE",json.dumps(support))
        from finder_audit.metadata_report import render_metadata_report
        html=render_metadata_report(report,"camtrap-dp","pt-BR")
        self.assertIn("Suporte dentro das candidatas",html)
        self.assertIn("Categorias ausentes das candidatas de treino",html)
        self.assertIn("Caixa normalizada exata válida",html)
        self.assertIn("Fora da precisão decimal suportada",html)
        self.assertNotIn("PRIVATE",html)
        self.media=[dict(m,filePublic="false") for m in self.media]
        self.write()
        zero=audit_camtrap_dp(self.package)["candidate_support"]
        self.assertEqual(zero["candidate_images"],0)
        self.assertEqual(zero["largest_event_images"],0)
        self.assertIsNone(zero["by_split"])

    def use_gbif_profile(self):
        self.data["profile"]=GBIF_PROFILE
        for resource in self.data["resources"][:3]:
            resource["schema"]="http://"+GBIF_SCHEMA_ROOT+resource["name"]+".json"
        self.package.write_text(json.dumps(self.data))

    def test_gbif_alias_is_offline_and_preserves_preflight_semantics(self):
        tdwg=audit_camtrap_dp(self.package)
        self.assertEqual(tdwg["profile_family"],"tdwg")
        self.use_gbif_profile()
        # Both exact HTTP and HTTPS identifiers are recognized, not fetched.
        self.data["resources"][0]["schema"]="https://"+GBIF_SCHEMA_ROOT+"deployments.json"
        self.package.write_text(json.dumps(self.data))
        with patch("urllib.request.urlopen",side_effect=AssertionError("No network")):
            result=audit_camtrap_dp(self.package)
        self.assertEqual((result["profile_family"],result["profile_version"]),("gbif","1.0"))
        for key in ("counts","box_rows","image_readiness","observation_types"):
            self.assertEqual(result[key],tdwg[key])
        self.assertEqual(result["source_sha256"]["datapackage"],hashlib.sha256(self.package.read_bytes()).hexdigest())
        self.assertNotEqual(tdwg["source_sha256"]["datapackage"],result["source_sha256"]["datapackage"])

    def test_gbif_refuses_mixed_unknown_or_remote_resources(self):
        self.use_gbif_profile()
        resource=self.data["resources"][1]
        known=resource["schema"]
        for wrong in (PROFILE_ROOT+"media-table-schema.json",
                      known+"?redirect=true",known.replace("/1.0/","/1.1/"),
                      known.replace("rs.gbif.org","example.invalid")):
            resource["schema"]=wrong
            self.package.write_text(json.dumps(self.data))
            with self.assertRaisesRegex(ValueError,"unsupported schema"):
                audit_camtrap_dp(self.package)
        resource["schema"]=known
        resource["path"]="https://example.invalid/media.csv"
        self.package.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,"local relative CSV"):
            audit_camtrap_dp(self.package)

    def test_gbif_missing_events_nonpublic_and_invalid_boxes_are_not_eligible(self):
        self.use_gbif_profile()
        for row in self.media:
            row["filePublic"]="false"
        for row in self.observations:
            row["eventID"]=""
        self.observations[0]["bboxX"]=""
        self.observations[1]["bboxWidth"]="1.1"
        self.write()
        report=audit_camtrap_dp(self.package)
        self.assertEqual(report["counts"]["observations_without_event_id"],2)
        self.assertEqual(report["image_readiness"]["declared_nonpublic"],2)
        self.assertEqual(report["image_readiness"]["public_single_animal_box_event_candidates"],0)
        self.assertEqual(report["box_rows"],{"partial":1,"invalid":1})

    def test_event_level_is_not_propagated_and_human_event_blocks(self):
        self.observations.append(obs("human","d1",event="e1",level="event",kind="human"))
        self.media.append(media("m3","d1",path="image3.jpg"))
        self.write()
        r=audit_camtrap_dp(self.package)
        self.assertEqual(r["image_readiness"]["without_media_observations"],1)
        self.assertEqual(r["image_readiness"]["public_single_animal_box_event_candidates"],0)
        self.assertEqual(r["observation_levels"]["event"],1)

    def test_boxes_partial_invalid_and_multiple_observations(self):
        self.observations[0]["bboxWidth"]=""
        self.observations[1]["bboxWidth"]="0.95"
        self.observations.append(obs("o3","d1","m1",event="e3"))
        self.write()
        r=audit_camtrap_dp(self.package)
        self.assertEqual(r["box_rows"],{"partial":1,"invalid":1,"valid":1})
        self.assertEqual(r["image_readiness"]["multiple_media_observations"],1)
        self.assertEqual(r["image_readiness"]["multiple_linked_event_ids"],1)

    def test_split_plan_keeps_location_and_device_separate(self):
        self.deployments[1]["cameraID"]="PRIVATE_DIFFERENT_DEVICE"
        self.observations[1]["eventID"]="e1"
        self.write()
        splits=self.root/"splits.csv"
        csv_write(splits,[{"deploymentID":"d1","split":"train"},{"deploymentID":"d2","split":"test"}])
        r=audit_camtrap_dp(self.package,splits)["split_plan"]
        self.assertEqual(r["cross_split_location_ids"],1)
        self.assertEqual(r["cross_split_camera_device_ids"],0)
        self.assertEqual(r["cross_split_exact_media_references"],1)
        self.assertEqual(r["cross_split_reused_event_ids"],1)
        self.assertEqual(r["missing_splits"],["validation"])
        csv_write(splits,[{"deploymentID":"d1","split":"train"}])
        with self.assertRaisesRegex(ValueError,"every deployment"):
            audit_camtrap_dp(self.package,splits)

    def test_components_transitive_links_and_separate_namespaces(self):
        self.deployments = [
            deployment("d1", "PRIVATE_A", "PRIVATE_X"),
            deployment("d2", "PRIVATE_A", "PRIVATE_Y"),
            deployment("d3", "PRIVATE_B", "PRIVATE_Y"),
            deployment("d4", "PRIVATE_X", "PRIVATE_Z"),
            deployment("d5", "", ""),
            deployment("d6", "", ""),
        ]
        self.media = [media(f"m{i}", f"d{i}") for i in range(1, 6)]
        self.media.append({**media("m6", "d3"), "fileMediatype": "video/mp4"})
        self.observations = [obs("o1", "d1", "m1", event="e1")]
        self.write()
        split = self.root/"components.csv"
        csv_write(split, [{"deploymentID": f"d{i}", "split": "train" if i < 3 else "test"}
                          for i in range(1, 7)])
        r = audit_camtrap_dp(self.package, split)
        c = r["location_device_components"]
        self.assertEqual(c["component_count"], 4)
        self.assertEqual(c["components_with_images"], 3)
        self.assertEqual(c["largest_component_deployments"], 3)
        self.assertEqual(c["largest_component_media"], 4)
        self.assertEqual(c["largest_component_images"], 3)
        self.assertEqual(c["largest_component_image_fraction"], 3/5)
        self.assertEqual(c["components_with_incomplete_identity"], 2)
        self.assertEqual(c["images_in_components_with_incomplete_identity"], 1)
        self.assertEqual(c["split_plan"], {
            "cross_split_components": 1,
            "deployments_in_cross_split_components": 3,
            "media_in_cross_split_components": 4,
            "images_in_cross_split_components": 3,
        })
        self.assertNotIn("PRIVATE_", json.dumps(c))
        self.deployments.reverse()
        self.media.reverse()
        self.write()
        self.assertEqual(audit_camtrap_dp(self.package, split)["location_device_components"], c)

    def test_components_coherent_plan_and_missing_id_semantics(self):
        self.deployments = [deployment("d1", "NA", "nan"),
                            deployment("d2", "NA", "NaN")]
        self.write()
        c = audit_camtrap_dp(self.package)["location_device_components"]
        self.assertEqual(c["component_count"], 2)
        self.assertEqual(c["deployments_missing_location_or_device_id"], 2)
        self.assertIsNone(c["split_plan"])
        self.use_gbif_profile()
        c = audit_camtrap_dp(self.package)["location_device_components"]
        self.assertEqual(c["component_count"], 1)
        self.assertEqual(c["deployments_missing_location_or_device_id"], 0)
        split = self.root/"components.csv"
        csv_write(split, [{"deploymentID": d, "split": "test"} for d in ("d1", "d2")])
        self.assertEqual(audit_camtrap_dp(self.package, split)["location_device_components"]
                         ["split_plan"]["cross_split_components"], 0)

    def test_missing_tdwg_event_and_required_keys(self):
        self.observations[0]["eventID"] = "NA"
        self.write()
        r = audit_camtrap_dp(self.package)
        self.assertEqual(r["counts"]["observations_without_event_id"], 1)
        self.assertEqual(r["image_readiness"]["public_single_animal_box_event_candidates"], 0)
        self.deployments[0]["deploymentID"] = "NaN"
        self.write()
        with self.assertRaisesRegex(ValueError, "missing or duplicate primary key"):
            audit_camtrap_dp(self.package)

    def test_rejects_duplicates_and_mismatched_media_links(self):
        self.media.append(dict(self.media[0]))
        self.write()
        with self.assertRaisesRegex(ValueError,"duplicate primary key"):
            audit_camtrap_dp(self.package)
        self.media.pop()
        self.observations[0]["deploymentID"]="d2"
        self.write()
        with self.assertRaisesRegex(ValueError,"mismatched media reference"):
            audit_camtrap_dp(self.package)

    def test_rejects_remote_traversal_and_unpinned_profiles(self):
        for value in ("https://private.invalid/file.csv","../media.csv","C:/media.csv"):
            self.data["resources"][1]["path"]=value
            self.package.write_text(json.dumps(self.data))
            with self.assertRaises(ValueError):
                audit_camtrap_dp(self.package)
        self.data["profile"]="https://example.invalid/spec"
        self.package.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,"pinned"):
            audit_camtrap_dp(self.package)

    def test_clock_anomaly_reported_not_silently_removed(self):
        self.media[0]["timestamp"]="2020-01-04T12:00:00Z"
        self.write()
        r=audit_camtrap_dp(self.package)
        self.assertEqual(r["counts"]["media_outside_deployment"],1)
        self.assertEqual(r["counts"]["media_observations_outside_event"],1)
        self.assertEqual(r["image_readiness"]["public_single_animal_box_event_candidates"],0)

    def test_cli_provenance_and_no_private_identifiers(self):
        out=self.root/"out"
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        r=subprocess.run([sys.executable,"-m","finder_audit","camtrap-dp","--package",
                          str(self.package),"--output",str(out)],cwd=repo,env=env,
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        payload=(out/"camtrap_dp.json").read_bytes()
        record=json.loads((out/"run.json").read_text())
        self.assertEqual(record["status"],"FINISHED")
        self.assertEqual(record["artifacts"]["camtrap_dp.json"]["sha256"],hashlib.sha256(payload).hexdigest())
        self.assertEqual(record["metadata_source_sha256"],json.loads(payload)["source_sha256"])
        self.assertEqual(json.loads(payload)["location_device_components"]["component_count"], 1)
        self.assertNotIn(b"PRIVATE_",payload)
        self.assertNotIn("PRIVATE_",(out/"run.json").read_text())
