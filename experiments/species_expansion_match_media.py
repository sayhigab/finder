"""Retrieve the independently pinned supplemental expansion cohort."""
import argparse
from pathlib import Path
from species_expansion_media import materialize

PIN="39bfee4b199cefcacf99b24f60eb7a835e9150ffb330810c3bc76ad89bc7a9b1"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    materialize(a.selection,a.output,PIN)
