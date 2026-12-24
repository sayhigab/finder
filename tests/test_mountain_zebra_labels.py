"""Protocol regressions for the independent Mountain Zebra study."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from mountain_zebra_label_support import prepare_plan, labels_for_events, verify_and_screen
from finder_audit.event_chronology import audit_event_chronology
from finder_audit.event_temporal import FIELDS,THRESHOLDS


class MountainZebraTests(unittest.TestCase):
    def test_quarantine_and_boundary_ties(self):
        def frame(key,time,position=1,size=1,location="a"):
            return dict(id=key,location=location,frame_num=position,seq_num_frames=size,datetime=time)
        events={str(i):[frame(str(i),f"2020-01-01 00:00:0{min(i,4)}")] for i in range(6)}
        events["invalid"]=[frame("invalid","")]
        events["partial"]=[frame("partial","2020-01-01 00:00:00",1,2)]
        events["decreasing"]=[frame("d1","2020-01-01 00:00:05",1,2),frame("d2","2020-01-01 00:00:01",2,2)]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"plan"
            r=prepare_plan(events,path)
            self.assertEqual(r["split"],{"train":4,"test":2,"validation":3})
            self.assertEqual(r["clock_quality"],{"valid_recorded_time":6,"missing_or_invalid_recorded_time":1,"inconsistent_declared_size":1,"decreasing_recorded_time":1})
            with (path/"fixed-window.csv").open(newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertTrue(all(not row["clock_id"] for row in rows if row["split"]=="validation"))

    def test_label_quality(self):
        events={"good":[{"id":"a"}],"empty":[{"id":"b"}],"missing":[{"id":"c"}],
                "conflict":[{"id":"d"}],"repeated":[{"id":"e"}]}
        labels,reasons=labels_for_events(events,{"a":[1],"b":[0],"d":[0,1],"e":[1,1]},
                                        {0:{"id":0,"name":"Empty"},1:{"id":1,"name":"animal"}})
        self.assertEqual(labels,{"good":"1","empty":"","missing":"","conflict":"","repeated":""})
        self.assertEqual(list(reasons.values()),["known_consistent_source_label","non_target_source_category",
                         "missing_frame_annotation","conflicting_categories","repeated_frame_annotation"])

    def test_feasible_pair_requires_removed_event(self):
        rows=[];labels={}
        def add(group,split,label,start):
            event=str(len(rows));rows.append((event,group,split,"c",start,start))
            labels[event]=label
        for group in ("A","B"):
            for label in ("a","b"):
                for i in range(10): add(group,"train",label,i)
                for i in range(5): add(group,"test",label,100000+i)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"events.csv";l=Path(d)/"labels.csv"
            for remove in (False,True):
                if remove: add("A","train","a",99999)
                for path,fields,data in ((p,FIELDS,rows),(l,["event_id","label"],labels.items())):
                    with path.open("w",newline="") as f:
                        w=csv.writer(f);w.writerow(fields);w.writerows(data)
                r=audit_event_chronology(p,THRESHOLDS,l)
                parsed=[dict(zip(FIELDS,(str(v) for v in row))) for row in rows]
                checks,screen=verify_and_screen(parsed,labels,r)
                self.assertEqual(checks,410 if remove else 400)
                self.assertEqual(screen["qualifying_label_pairs"],int(remove))
                self.assertEqual(screen["maximum_removed_train_events"],int(remove))
