import unittest
from finder_audit import catalogue_linkage_preflight as c
from finder_audit import source_photo_registry as r


def record(token, number, taxon="Naso tuberosus", urls=()):
    return {"record_id":token, "namespace":"example-collection",
            "catalog_number":number, "source_url":"https://example.org/"+token,
            "nominal_taxon":taxon,"media_urls":list(urls)}


def relation(a,b):
    return {"a":a,"b":b,"relation":"extracted_from",
            "reviews":[{"reviewer":x,"evidence_urls":["https://example.org/"+a,
                                                     "https://example.org/"+b]}
                       for x in ("reader-a","reader-b")]}


def manifest(rows,links=(),roles=None):
    return {"schema":c.SCHEMA,"usage":r.USAGE,"records":rows,
            "relations":list(links),"hypothetical_roles":roles or {}}


class LinkageTest(unittest.TestCase):
    def test_media_free_bridge_crosses_roles(self):
        rows=[record("a","1",urls=["https://example.org/image-a"]),
              record("b","2"),record("c","3",urls=["https://example.org/image-c"])]
        o=c.evaluate(manifest(rows,[relation("a","b"),relation("b","c")],
                              {"a":"train","c":"test"}))
        self.assertEqual(o["exact_identity_components_before_reviewed_links"],3)
        self.assertEqual(o["conservative_components"],1)
        self.assertEqual(o["hypothetical_cross_role_components"],1)
        self.assertEqual(o["hypothetical_cross_role_records"],3)
        self.assertFalse(o["hypothetical_no_declared_cross_role_overlap"])
        self.assertFalse(o["actual_split_created"])
        self.assertFalse(o["independence_certified"])

    def test_namespace_distinct_and_same_taxon_does_not_link(self):
        a,b=record("a","1"),record("b","1")
        b["namespace"]="different"
        o=c.evaluate(manifest([a,b],roles={"a":"train","b":"test"}))
        self.assertEqual(o["conservative_components"],2)
        self.assertTrue(o["hypothetical_no_declared_cross_role_overlap"])
        self.assertFalse(o["independence_certified"])

    def test_exact_media_bridge_reports_conflicting_nominal_names(self):
        rows=[record("a","1",urls=["https://example.org/media"]),
              record("b","2","Naso mcdadei",["https://example.org/media"])]
        o=c.evaluate(manifest(rows))
        self.assertEqual(o["conservative_components"],1)
        self.assertEqual(o["multi_nominal_taxon_components"],1)
        self.assertEqual(o["distinct_exact_media_urls"],1)
        self.assertEqual(o["media_declarations"],2)
        self.assertIsNone(o["hypothetical_no_declared_cross_role_overlap"])
        self.assertFalse(o["model_eligible"])

    def test_no_fuzzy_media_alias_or_unverified_relation(self):
        rows=[record("a","1",urls=["https://example.org/media"]),
              record("b","2",urls=["https://example.org/media?size=small"])]
        self.assertEqual(c.evaluate(manifest(rows))["conservative_components"],2)
        link=relation("a","b");link["reviews"][1]["reviewer"]=" READER-A ".strip()
        with self.assertRaises(r.h.NasoFieldError):
            c.evaluate(manifest(rows,[link]))
        link=relation("a","b");link["reviews"][0]["evidence_urls"]=[]
        with self.assertRaises(r.h.NasoFieldError):
            c.evaluate(manifest(rows,[link]))
        with self.assertRaises(r.h.NasoFieldError):
            c.evaluate(manifest(rows,[relation("a","missing")]))

    def test_same_catalogue_number_exact_and_duplicate_review_rejected(self):
        rows=[record("a","1"),record("b","1")]
        self.assertEqual(c.evaluate(manifest(rows))["conservative_components"],1)
        with self.assertRaises(r.h.NasoFieldError):
            c.evaluate(manifest(rows,[relation("a","b"),relation("b","a")]))

    def test_http_and_https_are_distinct_metadata_not_fetched(self):
        a=record("a","1",urls=["http://example.org/media"])
        b=record("b","2",urls=["https://example.org/media"])
        o=c.evaluate(manifest([a,b]))
        self.assertEqual(o["distinct_exact_media_urls"],2)
        self.assertEqual(o["conservative_components"],2)
        self.assertFalse(o["photo_bytes_verified"])
        a["media_urls"]=["http://username:password@example.org/media"]
        with self.assertRaises(r.h.NasoFieldError):
            c.evaluate(manifest([a]))

    def test_no_actual_identity_assertion_or_keys_in_result(self):
        o=c.evaluate(manifest([record("private-a","private-voucher")]))
        self.assertEqual(o["catalogue_records"],1)
        self.assertNotIn("private-voucher",str(o))
        self.assertNotIn("private-a",str(o))
        self.assertFalse(o["taxonomic_identity_certified"])
        self.assertFalse(o["photo_bytes_verified"])


if __name__=="__main__":
    unittest.main()
