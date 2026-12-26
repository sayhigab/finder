import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_commons_selection import eligible,choose


def row(i,author,label="Eira barbara",license="CC BY-SA 4.0"):
    e={k:{"value":v} for k,v in {"Artist":author,"Credit":"Own work",
        "ImageDescription":label,"LicenseShortName":license,
        "LicenseUrl":"https://creativecommons.org/licenses/by-sa/4.0/","Restrictions":""}.items()}
    return {"pageid":i,"title":f"File:{i}.jpg","imageinfo":[{"mime":"image/jpeg","width":400,"height":300,"size":20000,"extmetadata":e}]}


class CommonsSelectionTests(unittest.TestCase):
    def test_rights_and_limits(self):
        for key,bad in (("LicenseUrl","https://example.org/licenses/by-sa/4.0"),
                        ("Credit","https://www.inaturalist.org/photos/1"),
                        ("LicenseShortName","CC BY-NC 4.0"),("Artist",""),
                        ("Restrictions","restricted")):
            r=row(1,"One")
            r["imageinfo"][0]["extmetadata"][key]["value"]=bad
            self.assertIsNone(eligible(r,"Eira barbara"))
        for key,bad in (("width",200000),("size",21*1024*1024),("mime","image/svg+xml")):
            r=row(1,"One");r["imageinfo"][0][key]=bad
            self.assertIsNone(eligible(r,"Eira barbara"))
        self.assertIsNotNone(eligible(row(1,"One"),"Eira barbara"))

    def test_group_transitivity_and_stability(self):
        pairs=[(1,"A","Leopardus pardalis"),(2,"A","Eira barbara"),(3,"B","Eira barbara"),
               (4,"C","Eira barbara"),(5,"D","Eira barbara")]
        pool=[eligible(row(i,a,l),l) for i,a,l in pairs]
        review={"1":["X"],"2":["Y"],"3":["Y","Z"],"4":["Z"],"5":["W"]}
        result=choose(pool,review)
        self.assertEqual([r["pageid"] for r in result],[1,5])
        self.assertEqual(result,choose(list(reversed(pool)),dict(reversed(list(review.items())))))
        with self.assertRaises(ValueError):choose(pool,{"99":["test"]})
        with self.assertRaises(ValueError):choose(pool,{"1":[]})

    def test_raccoon_scope(self):
        self.assertIsNone(eligible(row(1,"One","Raccoon"),"Procyon lotor"))
        self.assertIsNotNone(eligible(row(1,"One","Procyon lotor"),"Procyon lotor"))
