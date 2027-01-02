import unittest

from experiments.cardume_catalog_preflight import screen


def direct(n, name, country="Brasil"):
    genus = name.split()[0]
    return {"catalogNumber": n, "scientificName": name, "country": country,
            "institutionCode":"MNRJ","collectionCode":"Ichthyology",
            "basisOfRecord":"PreservedSpecimen", "genus":genus,"year":"2020"}


def original(n, species, country="Brasil"):
    return {"mnrj":"MNRJ "+n,"genus":"Acanthurus","species":species,
            "family":"Acanthuridae","country":country, "alc":"1","esq":"0",
            "notes":"","locality_notes":""}


def gbif(n, species, name=None):
    return {"datasetKey":screen.PLAN["source_gbif_dataset"],"institutionCode":"MNRJ",
            "collectionCode":"MNRJ_Ictiologia","basisOfRecord":"PRESERVED_SPECIMEN",
            "countryCode":"BR","species":"Acanthurus "+species,
            "scientificName":name or "Acanthurus "+species+" (author)",
            "catalogNumber":n, "media":[]}


class CardumeCatalogTests(unittest.TestCase):
    def test_prefix_and_duplicate_checks(self):
        with self.assertRaises(ValueError):
            screen.indexed([{"id":"OTHER 14"}],"id","MNRJ ")
        with self.assertRaises(ValueError):
            screen.indexed([{"id":"MNRJ 14"},{"id":"MNRJ 14"}],"id","MNRJ ")
        with self.assertRaises(ValueError):
            screen.indexed([{"id":"MNRJ 14a"}],"id","MNRJ ")

    def test_direct_country_or_taxon_mismatch_fails_closed(self):
        for record in (direct("1","Acanthurus bahianus","Argentina"),
                       direct("1","Acanthurus chirurgus")):
            with self.assertRaises(ValueError):
                screen.direct_index([original("1","bahianus")],[record],[])
        wrong = direct("1","Acanthurus bahianus")
        wrong["collectionCode"] = "Other"
        with self.assertRaises(ValueError):
            screen.direct_index([original("1","bahianus")],[wrong],[])

    def test_historical_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            screen.direct_index([original("1","bahianus")],
                [direct("1","Acanthurus bahianus")],[direct("1","Teuthis bahianus")])

    def test_legacy_spelling_not_automatically_accepted(self):
        a,b,c = screen.direct_index([original("1","bahianus"),original("2","bahianus"),
                                      original("3","chirurgos")],
            [direct("1","Acanthurus bahianus"),direct("2","Acanthurus bahianus"),
             direct("3","Acanthurus chirurgos")],
            [direct("4","Teuthis bahianus")])
        ba = screen.gbif_index({"count":2,"endOfRecords":True,"results":[
            gbif("1","bahianus"),gbif("4","bahianus","Teuthis bahianus (author)")]}, "bahianus")
        ch = screen.gbif_index({"count":1,"endOfRecords":True,"results":[gbif("3","chirurgus")]}, "chirurgus")
        r = screen.compare(a,b,c,ba,"bahianus")
        self.assertEqual(r["exact_catalog_literal_country_agreement"],1)
        self.assertEqual(r["historical_name_catalog_correspondences_not_relabelled"],1)
        self.assertEqual(r["direct_literal_br_not_in_species_gbif_query"],1)
        self.assertEqual(r["eligible_new_photos"],0)
        q = screen.compare(a,b,c,ch,"chirurgus")
        self.assertEqual(q["catalog_name_or_country_discrepancies"],1)
        self.assertEqual(q["exact_catalog_literal_country_agreement"],0)

    def test_gbif_unrelated_collection_or_partial_denied(self):
        row = gbif("1","bahianus")
        with self.assertRaises(ValueError):
            screen.gbif_index({"count":2,"endOfRecords":True,"results":[row]},"bahianus")
        row["institutionCode"] = "OTHER"
        with self.assertRaises(ValueError):
            screen.gbif_index({"count":1,"endOfRecords":True,"results":[row]},"bahianus")
