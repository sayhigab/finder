import importlib.util
from pathlib import Path
import unittest

s=importlib.util.spec_from_file_location("audit",Path(__file__).parents[1]/"experiments/acanthurus_br_genbank_vouchers.py")
audit=importlib.util.module_from_spec(s);s.loader.exec_module(audit)


def row(accession="AB1.1",country="Brazil: Pernambuco",comment="",**more):
    return {"accession":accession,"organism":"Acanthurus bahianus","comment":comment,
            "qualifiers":{"organism":["Acanthurus bahianus"],"geo_loc_name":[country],**more}}


class TestGenBankVoucher(unittest.TestCase):
    def test_country_must_be_source_qualifier(self):
        a=row(country="USA")
        a["definition"]="Study of fish from Brazil"
        self.assertEqual(audit.origin(a,"Acanthurus bahianus"),"other_country")
        a["qualifiers"]["country"]=["Brazil"]
        self.assertEqual(audit.origin(a,"Acanthurus bahianus"),"country_conflict")

    def test_refseq_exact_alias_not_independent(self):
        a=row()
        b=row("NC_123.1",comment="The reference sequence is identical to AB1.")
        result=audit.aggregate("Acanthurus bahianus",{a["accession"]:a},{a["accession"]:a,b["accession"]:b})
        self.assertEqual(result["brazil_records_after_explicit_refseq_dedup"],1)
        self.assertEqual(result["brazil_source_records_recovered_outside_country_search"],1)
        self.assertFalse(result["specimen_independence_certified"])

    def test_isolate_not_voucher(self):
        a=row(isolate=["sample-1"],db_xref=["taxon:123"])
        result=audit.aggregate("Acanthurus bahianus",{},{"AB1.1":a})
        self.assertEqual(result["brazil_explicit_link_counts"]["any_explicit_specimen_link"],0)
        a["qualifiers"]["specimen_voucher"]=["MUSEUM:123"]
        result=audit.aggregate("Acanthurus bahianus",{},{"AB1.1":a})
        self.assertEqual(result["brazil_explicit_link_counts"]["any_explicit_specimen_link"],1)
        self.assertFalse(result["specimen_independence_certified"])

    def test_missing_limited_query_fails(self):
        with self.assertRaisesRegex(ValueError,"not contained"):
            audit.aggregate("Acanthurus bahianus",{"AB1.1":row()},{})

    def test_extract_drops_sequence(self):
        raw=b'<GBSet><GBSeq><GBSeq_accession-version>AB1.1</GBSeq_accession-version><GBSeq_organism>Acanthurus bahianus</GBSeq_organism><GBSeq_sequence>ATCG</GBSeq_sequence><GBSeq_feature-table><GBFeature><GBFeature_key>source</GBFeature_key><GBFeature_quals><GBQualifier><GBQualifier_name>organism</GBQualifier_name><GBQualifier_value>Acanthurus bahianus</GBQualifier_value></GBQualifier></GBFeature_quals></GBFeature></GBSeq_feature-table></GBSeq></GBSet>'
        self.assertNotIn("sequence",audit.extract(raw)[0])
