"""Synthetic exact float32 cache builder/dual query tests; no optional encoders."""
import contextlib
import copy
import hashlib
import io
import json
import socket
import unittest
from unittest.mock import patch

import numpy as np

from finder_audit import source_photo_gallery_cache as c
from finder_audit import source_photo_dual_query as u
import test_source_photo_dual_query as fixture


class CacheTest(unittest.TestCase):
    setUp=fixture.DualQueryTest.setUp
    put=fixture.DualQueryTest.put
    jsonfile=fixture.DualQueryTest.jsonfile
    row=fixture.DualQueryTest.row
    box=fixture.DualQueryTest.box
    setup_case=fixture.DualQueryTest.setup_case
    base=fixture.DualQueryTest.base
    make=fixture.DualQueryTest.make

    VERSIONS={"python":"fixture","numpy":"fixture","pillow":"fixture","torch":"fixture",
              "torchvision":"fixture","open_clip_torch":"fixture","transformers":"fixture","safetensors":"fixture"}

    @staticmethod
    def vector(image,size):
        # Deterministic synthetic embedding of synthetic pixels, not a model.
        raw=hashlib.sha256(image.tobytes()).digest()
        vec=np.zeros(size,dtype=np.float32)
        vec[:len(raw)]=np.array(list(raw),dtype=np.float32)+1
        vec/=np.linalg.norm(vec)
        return vec

    def call(self,module,flags,pins,good=True,versions=None):
        dc,dw,dn,bc,bw,bn=pins
        out,err=io.StringIO(),io.StringIO()
        def encode_bio(torch,model,transform,image):
            with self.assertRaises(RuntimeError):
                socket.create_connection(("127.0.0.1",1))
            return self.vector(image,c.b.FEATURES)
        def encode_dino(model,image):
            return self.vector(image,c.h.FEATURES)
        with patch.object(c.q,"CONFIG_SHA256",dc),patch.object(c.h,"BACKBONE_SHA256",dw),\
                patch.object(c.h,"BACKBONE_BYTES",dn),patch.object(c.b,"CONFIG_SHA256",bc),\
                patch.object(c.b,"WEIGHTS_SHA256",bw),patch.object(c.b,"WEIGHTS_BYTES",bn),\
                patch.object(c,"versions",return_value=self.VERSIONS if versions is None else versions),\
                patch.object(c.b,"runtime",return_value=(object(),object())) as rt,\
                patch.object(c.b,"load_bioclip",return_value=(object(),object())) as bio_load,\
                patch.object(c.b,"descriptor",side_effect=encode_bio) as bio,\
                patch.object(c.h,"load_backbone_bytes",return_value=object()) as dino_load,\
                patch.object(c.d,"_dino_descriptor",side_effect=encode_dino) as dino,\
                contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=module.main(flags)
        self.assertEqual(status,0 if good else 2,err.getvalue())
        for secret in ("private1","Private Credit","museum.invalid","photo1.png","query.png",'"vectors"'):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        if not good:self.assertEqual(out.getvalue(),"")
        return (json.loads(out.getvalue()) if good else err.getvalue(),rt.call_count,bio_load.call_count,
                bio.call_count,dino_load.call_count,dino.call_count)

    def builder_flags(self,flags,output="gallery-cache.json"):
        result=list(flags)
        for param in ("--query","--query-sha256"):
            i=result.index(param);del result[i:i+2]
        return result+["--output",output]

    def setup_cache(self,rows=None,known=None):
        flags,pins=self.make(self.base() if rows is None else rows,known)
        result,*calls=self.call(c,self.builder_flags(flags),pins)
        self.assertEqual(result["status"],"development_gallery_cache_only")
        self.assertEqual(result["cached_reference_assets"],4 if rows is None else len(rows))
        self.assertEqual(calls,[1,1,2*result["cached_reference_assets"],1,2*result["cached_reference_assets"]])
        path=self.root/"gallery-cache.json"
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        self.assertEqual(path.stat().st_nlink,1)
        self.assertEqual(c.h._digest(path.read_bytes()),result["cache_sha256"])
        return flags,pins,result["cache_sha256"],json.loads(path.read_bytes())

    def test_exact_float32_round_trip_and_vector_rejection(self):
        vec=np.zeros(c.h.FEATURES,dtype=np.float32)
        vec[0]=1.;vec[1]=-0.
        restored=c.decode_vector(vec.tolist(),"dinov2_frozen")
        np.testing.assert_array_equal(restored.view(np.uint32),vec.view(np.uint32))
        for malformed in ([1.]*(c.h.FEATURES-1),[0.]*c.h.FEATURES,
                          [1]+[0.]*(c.h.FEATURES-1),[float("nan")]+[0.]*(c.h.FEATURES-1),
                          [0.9999999999]+[0.]*(c.h.FEATURES-1),[True]+[0.]*(c.h.FEATURES-1)):
            with self.subTest(length=len(malformed)):
                self.assertRaises(c.h.NasoFieldError,c.decode_vector,malformed,"dinov2_frozen")

    def test_exact_cached_uncached_output_and_query_only_encoding(self):
        flags,pins,pin,obj=self.setup_cache()
        self.assertEqual(len(obj["rows"]),4)
        self.assertTrue(all(set(row)=={"record_id","original_sha256","original_bytes","focal_box","vectors"} for row in obj["rows"]))
        for extra,n in (([],1),(["--query-box","100","100","900","900"],2)):
            ordinary,*old=self.call(u,flags+extra,pins)
            cached,*new=self.call(u,flags+extra+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",pin],pins)
            self.assertEqual(ordinary,cached)
            self.assertEqual(old,[1,1,5*n,1,5*n])
            self.assertEqual(new,[1,1,n,1,n])
            self.assertEqual(cached["status"],"abstain")

    def test_cached_known_query_exclusion_identical(self):
        rows=self.base()+[self.row(5),self.row(6,"tractus")]
        # Known bytes of row 5 and same-event row 1 remove two gallery refs.
        rows[0]["source_event"]=rows[4]["source_event"]
        flags,pins,pin,_=self.setup_cache(rows,known=rows[4])
        un,*_=self.call(u,flags,pins)
        got,*calls=self.call(u,flags+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",pin],pins)
        self.assertEqual(un,got)
        self.assertEqual(got["origin"],"known_bytes_source_groups_excluded")
        self.assertEqual(got["excluded_gallery_assets"],2)
        self.assertEqual(got["reason"],"insufficient_gallery_support")
        self.assertEqual(calls,[0,0,0,0,0])

    def test_repin_wrong_binding_and_vectors_no_load(self):
        flags,pins,pin,obj=self.setup_cache()
        mutations=("missing","duplicate","reorder","record_id","sha","bytes","crop","registry","boxes",
                   "rule","model","version","dim","nonfloat","precision","norm")
        for mutation in mutations:
            changed=copy.deepcopy(obj)
            rows=changed["rows"]
            if mutation=="missing":rows.pop()
            elif mutation=="duplicate":rows[1]=copy.deepcopy(rows[0])
            elif mutation=="reorder":rows[0],rows[1]=rows[1],rows[0]
            elif mutation=="record_id":rows[0]["record_id"]="unknown"
            elif mutation=="sha":rows[0]["original_sha256"]="f"*64
            elif mutation=="bytes":rows[0]["original_bytes"]+=1
            elif mutation=="crop":rows[0]["focal_box"][0]+=1
            elif mutation=="registry":changed["registry_sha256"]="f"*64
            elif mutation=="boxes":changed["boxes_sha256"]="e"*64
            elif mutation=="rule":changed["rule"]="different"
            elif mutation=="model":changed["encoders"]["bioclip_frozen"]["weights_sha256"]="a"*64
            elif mutation=="version":changed["runtime_versions"]["numpy"]="different"
            else:
                vec=rows[0]["vectors"]["dinov2_frozen"]["whole"]
                if mutation=="dim":vec.pop()
                elif mutation=="nonfloat":vec[0]=0
                elif mutation=="precision":vec[0]=0.123456789012345
                elif mutation=="norm":
                    rows[0]["vectors"]["dinov2_frozen"]["whole"]=[0.]*len(vec)
            newpin=self.jsonfile("gallery-cache.json",changed)
            with self.subTest(mutation=mutation):
                result,*calls=self.call(u,flags+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",newpin],pins,False)
                self.assertEqual(calls,[0,0,0,0,0])
        # Same valid bytes, independently pinned, still reject runtime mismatch.
        newpin=self.jsonfile("gallery-cache.json",obj)
        altered={**self.VERSIONS,"numpy":"different"}
        self.assertEqual(self.call(u,flags+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",newpin],pins,False,altered)[1:],(0,0,0,0,0))

    def test_focal_manifest_changed_even_if_cache_header_repinned(self):
        flags,pins,pin,obj=self.setup_cache()
        boxes=json.loads((self.root/"boxes.json").read_bytes())
        for reading in boxes["rows"][0]["readings"]:reading["box"]=[120,120,880,880]
        newbox=self.jsonfile("boxes.json",boxes)
        flags[flags.index("--boxes-sha256")+1]=newbox
        obj["boxes_sha256"]=newbox
        newpin=self.jsonfile("gallery-cache.json",obj)
        self.assertEqual(self.call(u,flags+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",newpin],pins,False)[1:],(0,0,0,0,0))

    def test_stale_pin_current_original_and_reserved_alias_reject(self):
        flags,pins,pin,obj=self.setup_cache()
        cached_args=["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",pin]
        self.assertEqual(self.call(u,flags+cached_args[:2],pins,False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(u,flags+["--gallery-cache","query-cache.json","--gallery-cache-sha256",pin],pins,False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(c,self.builder_flags(flags,"reserved-cache.json"),pins,False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(c,self.builder_flags(flags,"gallery-cache.json"),pins,False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(c,self.builder_flags(flags,"registry.json"),pins,False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(c,self.builder_flags(flags,"photo1.png"),pins,False)[1:],(0,0,0,0,0))
        path=self.root/"gallery-cache.json"
        path.rename(self.root/"original-cache.json")
        path.symlink_to("original-cache.json")
        self.assertEqual(self.call(u,flags+cached_args,pins,False)[1:],(0,0,0,0,0))
        path.unlink()
        import os
        os.link(self.root/"original-cache.json",path)
        self.assertEqual(self.call(u,flags+cached_args,pins,False)[1:],(0,0,0,0,0))
        path.unlink()
        (self.root/"original-cache.json").rename(path)
        self.put("gallery-cache.json",b"tampered")
        self.assertEqual(self.call(u,flags+cached_args,pins,False)[1:],(0,0,0,0,0))
        pin=self.jsonfile("gallery-cache.json",obj)
        self.put("photo1.png",b"tampered original")
        self.assertEqual(self.call(u,flags+["--gallery-cache","gallery-cache.json","--gallery-cache-sha256",pin],pins,False)[1:],(0,0,0,0,0))


if __name__=="__main__":
    unittest.main()
