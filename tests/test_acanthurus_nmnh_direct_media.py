import importlib.util
from pathlib import Path
import unittest

s=importlib.util.spec_from_file_location("audit",Path(__file__).parents[1]/"experiments/acanthurus_nmnh_direct_media.py")
audit=importlib.util.module_from_spec(s);s.loader.exec_module(audit)


def specimen(key=1,taxon="Acanthurus bahianus",country="Brazil",media=None):
    return {"_id":key,"idefa":{"ideqn":taxon},"darct":country,"mulmm":media or []}


def medium(key=1,title="Acanthurus bahianus photograph lateral view",rights="Not determined"):
    return {"mulid":key,"multt":title,"detrs":rights,"mulmt":"image"}


class TestNMNHMedia(unittest.TestCase):
    def test_notes_are_not_lateral_fish_photos(self):
        m=medium(title="field notes")
        self.assertEqual(audit.modality(m),"field_note")
        m["multt"]="Acanthurus bahianus RAD123456-001"
        self.assertEqual(audit.modality(m),"radiograph_metadata")
        self.assertEqual(audit.rights(m),"Not determined")

    def test_media_deduplicated_and_not_independent(self):
        a=specimen(1,country="Haiti",media=[medium(1)])
        b=specimen(2,country="Haiti",media=[medium(1)])
        c=specimen(3,media=[medium(2,title="Field note")])
        pool={1:a,2:b,3:c}
        row,_=audit.aggregate("bahianus",pool,{1:a,2:b},pool)
        self.assertEqual(row["image_filter_record_media_links"],2)
        self.assertEqual(row["image_filter_unique_media"],1)
        self.assertEqual(row["literal_brazil_records_with_any_media"],1)
        self.assertEqual(row["literal_brazil_records_in_image_filter"],0)
        self.assertEqual(row["outside_filter_link_metadata"],{"field_note|Not determined":1})

    def test_name_modifier_not_literal_target(self):
        a=specimen(taxon="Acanthurus cf. bahianus")
        row,_=audit.aggregate("bahianus",{1:a},{},{1:a})
        self.assertEqual(row["nominal_counts"],{"not_literal_target":1})
        self.assertEqual(row["literal_target_country_counts"],{})

    def test_shared_media_rights_conflict_blocks(self):
        a=specimen(1,media=[medium(1,rights="CC0")])
        b=specimen(2,media=[medium(1,rights="Not determined")])
        with self.assertRaisesRegex(ValueError,"conflict"):
            audit.media_projection({1:a,2:b})

    def test_nonmatching_media_filter_blocks(self):
        a=specimen(1)
        b=specimen(2)
        with self.assertRaisesRegex(ValueError,"disagree"):
            audit.aggregate("bahianus",{1:a},{2:b},{1:a})
