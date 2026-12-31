"""Conservative source-photo grouping for leakage prevention, not independence.

A byte/locator match, a shared declared voucher/capture/event, the same
normalized credited photographer or the very same pinned publication can
connect otherwise different records. Components are transitive and include
all registry rows before eligibility filtering, so excluded or held rows
cannot hide bridges. Missing values are never synthesized as identities.
"""
from collections import Counter, defaultdict
import re

from . import source_photo_registry as r
from . import api_photo_intake as a

CURRENT_POLICY = "provenance_explicit"
POLICIES = ("digital", "event", "provenance", CURRENT_POLICY)
# Recognize only the literal iNaturalist CC BY attribution wrapper observed
# in pinned API exports; do not parse arbitrary copyright or author strings.
INAT_CREDIT = re.compile(r"\(c\) (.+), some rights reserved \(CC BY\)")


def normalized_credit(value):
    # Exact case-insensitive whitespace equivalence only. No fuzzy personal
    # name matching, inferred aliases or semantic merging of credits.
    return " ".join(value.casefold().split())


def link_keys(row, policy):
    if policy not in POLICIES:
        r.fail("Unknown source-photo component policy")
    keys=[("sha",row["sha256"]),r.locator(row)]
    fields=["duplicate_group"]
    if policy in ("event", "provenance", CURRENT_POLICY):
        fields.extend(("capture_group","voucher","source_event"))
    if policy in ("provenance", CURRENT_POLICY):
        fields.extend(("photo_credit","document_sha256"))
    for field in fields:
        value=row.get(field)
        if value is not None:
            keys.append((field,normalized_credit(value) if field=="photo_credit" else value))
    if policy == CURRENT_POLICY:
        # Exact, platform-scoped source IDs, never inferred from filenames.
        observation = a.observation_id(row.get("source_page"))
        if observation is not None:
            keys.append(("inat_observation", observation))
        photo = a.photo_parts(row.get("asset_url"))
        if photo is not None:
            keys.append(("inat_photo", photo[0]))
            credit = row.get("photo_credit")
            if credit is not None:
                wrapped = INAT_CREDIT.fullmatch(credit)
                name = wrapped[1] if wrapped else credit
                # A matching display name is only a conservative exclusion
                # proxy, not proof of identity or authenticated authorship.
                keys.append(("inat_display_credit", normalized_credit(name)))
    return keys


def components(rows, policy=CURRENT_POLICY):
    """Private mapping from declared record IDs to opaque component ordinals.

    Explicit policy "provenance" preserves v1 for historical reproduction.
    """
    rows=list(rows)
    if policy not in POLICIES or len(rows)>r.MAX_ROWS:
        r.fail("Invalid bounded source-photo component population")
    tokens=[row["record_id"] for row in rows]
    if len(tokens)!=len(set(tokens)):
        r.fail("Repeated source-photo record ID")
    parent=list(range(len(rows))); size=[1]*len(rows); first={}
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(i,j):
        a,b=root(i),root(j)
        if a==b:return
        if size[a]<size[b]:a,b=b,a
        parent[b]=a;size[a]+=size[b]
    for i,row in enumerate(rows):
        for key in link_keys(row,policy):
            union(i,first.setdefault(key,i))
    return {token:root(i) for i,token in enumerate(tokens)}


def related(rows, query_pin, policy=CURRENT_POLICY):
    """Return the complete declared provenance component(s) for known bytes."""
    mapping=components(rows, policy)
    matched={mapping[row["record_id"]] for row in rows if row["sha256"]==query_pin}
    return [row for row in rows if mapping[row["record_id"]] in matched]


def summarize(rows, mapping, subset):
    """Aggregate proxy components for selected rows; never expose membership."""
    groups=defaultdict(list)
    for row in rows:
        token=row["record_id"]
        if token in subset:
            groups[mapping[token]].append(row)
    totals=Counter(row["taxon"]["name"] for group in groups.values() for row in group)
    by_label={}
    for name,count in sorted(totals.items()):
        related_groups=[group for group in groups.values()
                        if any(row["taxon"]["name"]==name for row in group)]
        modalities=Counter(row["modality"] for group in related_groups for row in group
                           if row["taxon"]["name"]==name)
        by_label[name]={"assets":count,"declared_proxy_components":len(related_groups),
            "by_modality": {modality: {"assets":n,"declared_proxy_components":
                sum(any(row["taxon"]["name"]==name and row["modality"]==modality
                        for row in group) for group in related_groups)}
                for modality,n in sorted(modalities.items())}}
    return {"assets":sum(totals.values()),"components":len(groups),
            "largest_component_assets":max((len(group) for group in groups.values()),default=0),
            "multi_nominal_label_components":sum(len({row["taxon"]["name"] for row in group})>1
                                                for group in groups.values()),
            "by_nominal_taxon":by_label,
            "capture_identity_missing":sum(row["capture_group"] is None
                for group in groups.values() for row in group),
            "voucher_missing":sum(row["voucher"] is None
                for group in groups.values() for row in group),
            "source_event_missing":sum(row["source_event"] is None
                for group in groups.values() for row in group),
            "independence_certified":False}
