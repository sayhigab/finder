"""Synthetic-only checks of provenance links and privacy-safe aggregate counts."""
import unittest
from finder_audit import source_photo_components as c


def row(token, *, event=None, credit=None, doc=None, taxon="Acanthurus bahianus", mode="natural_underwater"):
    return {"record_id":token,"sha256":token*64,
            "asset_url":None if doc else "https://example.invalid/"+token+".jpg",
            "document_sha256":doc,"document_page":1 if doc else None,
            "panel":token if doc else None,"duplicate_group":None,
            "source_event":event,"photo_credit":credit,"capture_group":None,
            "voucher":None,"taxon":{"name":taxon},"modality":mode}


class ComponentTest(unittest.TestCase):
    def test_policies_and_transitive_metadata_bridge(self):
        a=row("a",credit=" Person A ",event="event-a")
        b=row("b",credit="PERSON  A",event="event-b")
        d=row("d",event="event-b",doc="d"*64)
        e=row("e",doc="d"*64,taxon="Acanthurus chirurgus",mode="controlled_fresh")
        unknown=row("f")
        rows=[a,b,d,e,unknown]
        digital=c.components(rows,"digital")
        event=c.components(rows,"event")
        prov=c.components(rows,"provenance")
        self.assertEqual(len(set(digital.values())),5)
        self.assertEqual(len(set(event.values())),4)
        self.assertEqual(len(set(prov.values())),2)
        self.assertEqual(prov["a"],prov["e"])
        self.assertNotEqual(prov["a"],prov["f"])
        # A held/excluded bridge is still included in component construction.
        out=c.summarize(rows,prov,{"a","e","f"})
        self.assertEqual(out["assets"],3)
        self.assertEqual(out["components"],2)
        self.assertEqual(out["multi_nominal_label_components"],1)
        self.assertEqual(out["capture_identity_missing"],3)
        self.assertFalse(out["independence_certified"])
        self.assertEqual(out["by_nominal_taxon"]["Acanthurus chirurgus"]["by_modality"]["controlled_fresh"],
                         {"assets":1,"declared_proxy_components":1})

    def test_explicit_inat_components_without_guessing_names(self):
        a = row("a", credit="Example Person", event="first")
        b = row("b", credit="(c) Example Person, some rights reserved (CC BY)", event="second")
        d = row("d", credit="different", event="third")
        e = row("e", credit="another", event="fourth")
        f = row("f", credit="(c) EXAMPLE PERSON, some rights reserved (CC BY)", event="fifth")
        g = row("g", credit="Example Person Jr", event="sixth")
        a["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/101/original.jpg"
        b["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/102/original.jpg"
        d["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/102/medium.jpeg"
        e["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/103/original.jpg"
        d["source_page"] = e["source_page"] = "https://www.inaturalist.org/observations/12"
        # Lookalike host and non-identical name cannot create a link.
        f["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com.example.invalid/photos/101/original.jpg"
        # Its full credit would match b under legacy rules, so use a
        # different wrapper that does not match the literal documented form.
        f["photo_credit"] = "(c) Example Person, some rights reserved (CC BY 4.0)"
        g["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/104/original.jpg"
        g["source_page"] = "https://www.inaturalist.org/observations/12?other=1"
        rows = [a, b, d, e, f, g]
        old = c.components(rows, "provenance")
        now = c.components(rows, c.CURRENT_POLICY)
        self.assertEqual(len(set(old.values())), 6)
        self.assertEqual(len(set(now.values())), 3)
        self.assertEqual({x["record_id"] for x in c.related(rows, a["sha256"])}, {"a", "b", "d", "e"})
        self.assertEqual({x["record_id"] for x in c.related(rows, a["sha256"], "provenance")}, {"a"})

    def test_attribution_wrapper_does_not_apply_to_arbitrary_sources(self):
        a = row("a", credit="Example Person")
        b = row("b", credit="(c) Example Person, some rights reserved (CC BY)")
        a["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/105/original.jpg"
        b["asset_url"] = "https://example.invalid/photos/106/original.jpg"
        now = c.components([a, b], c.CURRENT_POLICY)
        self.assertNotEqual(now["a"], now["b"])

    def test_missing_values_and_unknown_policy(self):
        a,b=row("a"),row("b")
        self.assertNotEqual(c.components([a,b])["a"],c.components([a,b])["b"])
        self.assertEqual(c.related([a,b],"z"*64),[])
        with self.assertRaises(c.r.h.NasoFieldError):
            c.components([a,a])
        with self.assertRaises(c.r.h.NasoFieldError):
            c.components([a,b],"unverified")


if __name__=="__main__":
    unittest.main()
