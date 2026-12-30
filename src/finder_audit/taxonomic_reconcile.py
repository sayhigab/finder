"""Offline documentary rank reconciliation; never a classifier or confidence model."""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import stat
from urllib.parse import parse_qs, unquote, urlsplit

AUTHORITY = "WoRMS"
SPECIES_LEDGER_AUTHORITY = "World Register of Marine Species (WoRMS), individual factual identifiers and parent relationships verified by public REST queries"
RANK_LEDGER_AUTHORITY = "World Register of Marine Species (WoRMS) REST; selected lookups only"
WORMS_REST = "https://www.marinespecies.org/rest/"
SCHEMA = "finder-taxonomic-reconcile-v1"
OUTPUT_RANKS = ("species", "genus", "family", "order")
RANK_ORDER = ("superdomain", "kingdom", "phylum", "subphylum", "infraphylum",
              "parvphylum", "gigaclass", "superclass", "class", "subclass", "infraclass",
              "superorder", "order", "suborder", "family", "subfamily", "tribe", "genus", "species")
RANKS = frozenset(RANK_ORDER)
STATES = ("observed_present", "observed_absent", "observed_value", "unknown", "not_observable")
EVIDENCE_KINDS = ("direct_observed_character", "geography_context", "literature_sample_interval",
                  "historical_context", "model_score_context", "other_unassessed_context")
MAX_LEDGER = 16 * 1024 * 1024
MAX_REQUEST = 512_000
MAX_ENTRIES = 200
HEX64 = re.compile("[0-9a-f]{64}\\Z")


class ReconcileError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise ReconcileError(message)


def _keys(obj, fields, kind):
    _require(isinstance(obj, dict) and set(obj) == set(fields), "Invalid "+kind+" fields")


def _id(value):
    return type(value) is int and 0 < value < 10**12


def _text(value, maximum=4000):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= maximum


def _texts(values, *, required=False):
    return (isinstance(values, list) and (not required or bool(values))
            and len(values) <= MAX_ENTRIES and all(_text(v) for v in values))


def _ledger_citation(snapshot):
    return (f"WoRMS Editorial Board ({snapshot[:4]}). World Register of Marine Species. "
            f"Available from https://www.marinespecies.org at VLIZ. Accessed {snapshot}. "
            "https://doi.org/10.14284/170")


def _worms_name_source(value, source_id):
    """Validate the recorded query form, not its result or synonym inference.

    A name-query can legitimately be the original name rather than the later
    accepted name in the crosswalk. IDs in direct-record queries must match.
    """
    try:
        if not _text(value) or any(c.isspace() or ord(c)<32 for c in value):
            return False
        u = urlsplit(value)
        if u.scheme != "https" or u.netloc != "www.marinespecies.org" or u.fragment:
            return False
        if u.path == f"/rest/AphiaRecordByAphiaID/{source_id}":
            return not u.query
        query = parse_qs(u.query, keep_blank_values=True, strict_parsing=True)
        if query.pop("like", None) != ["false"] or query.pop("marine_only", None) not in (["true"], ["false"]):
            return False

        def query_name(name):
            return (_text(name, 240) and name == name.strip() and name not in (".", "..")
                    and not any(c in name for c in "/\\?#") and not any(ord(c)<32 for c in name))

        if u.path == "/rest/AphiaRecordsByNames":
            names = query.pop("scientificnames[]", [])
            return not query and 0 < len(names) <= MAX_ENTRIES and all(query_name(x) for x in names)
        prefix = "/rest/AphiaRecordsByName/"
        return (u.path.startswith(prefix) and not query and query_name(unquote(u.path[len(prefix):])))
    except (TypeError, ValueError, UnicodeError):
        return False


def _worms_lineage_source(value, accepted_id):
    return value == f"{WORMS_REST}AphiaClassificationByAphiaID/{accepted_id}"


def _supplement_citation(citation, when, snapshot):
    prefix = (f"WoRMS Editorial Board ({when[:4]}), World Register of Marine Species, "
              "VLIZ, DOI 10.14284/170.")
    return (_text(citation) and citation.startswith(prefix)
            and f"queries on {when} " in citation
            and f"frozen {snapshot} lineage" in citation)


def _unique(pairs):
    result = {}
    for k,v in pairs:
        _require(k not in result, "Duplicate JSON key")
        result[k] = v
    return result


def _invalid_constant(_):
    raise ReconcileError("Nonfinite JSON constant")


def _load(path, bound, expected=None):
    try:
        _require(stat.S_ISREG(Path(path).stat().st_mode), "Input is not a regular local file")
        with Path(path).open("rb") as stream:
            data = stream.read(bound+1)
        _require(0 < len(data) <= bound, "Input byte bound exceeded")
        digest = hashlib.sha256(data).hexdigest()
        if expected is not None:
            _require(isinstance(expected,str) and HEX64.fullmatch(expected) and digest==expected,
                     "Ledger does not match pinned SHA-256")
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                         parse_constant=_invalid_constant)
        _require(isinstance(obj,dict), "Invalid JSON object")
        return obj,digest
    except (OSError, UnicodeError, ValueError, RecursionError, OverflowError):
        raise ReconcileError("Invalid, unreadable or mismatched documentary JSON") from None


class WoRMSLedger:
    """Exact accepted-name records plus authority-specific lineage; no synonyms inferred."""

    def __init__(self, species, ranks, species_sha256, ranks_sha256):
        self.nodes = {}
        self.accepted = defaultdict(list)
        self.history = defaultdict(list)
        self.accepted_supplement = defaultdict(list)
        self.snapshot = species.get("retrieved_on")
        _require(isinstance(self.snapshot,str), "Missing authority snapshot")
        try:
            _require(date.fromisoformat(self.snapshot).isoformat()==self.snapshot, "Invalid snapshot")
        except ValueError:
            raise ReconcileError("Invalid snapshot") from None
        self.provenance = {"authority": AUTHORITY, "retrieved_on": self.snapshot,
                           "species_ledger_sha256": species_sha256, "rank_ledger_sha256": ranks_sha256,
                           "species_ledger_authority": species.get("authority"),
                           "rank_ledger_authority": ranks.get("authority"),
                           "species_ledger_citation": species.get("citation"),
                           "rank_ledger_citation": ranks.get("citation"),
                           "authority_difference_notes": species.get("authority_difference"),
                           "authorities_merged":False}
        for ledger, authority_label in ((species, SPECIES_LEDGER_AUTHORITY), (ranks, RANK_LEDGER_AUTHORITY)):
            _require(ledger.get("schema_version")=="1.0" and ledger.get("retrieved_on")==self.snapshot
                     and ledger.get("authority")==authority_label
                     and ledger.get("citation")==_ledger_citation(self.snapshot),
                     "Mixed or unsupported authority snapshots")
            nodes = ledger.get("nodes_by_aphia_id")
            _require(isinstance(nodes,dict) and nodes, "Missing authority nodes")
            for raw,node in nodes.items():
                _require(isinstance(raw,str) and raw.isascii() and raw.isdecimal() and len(raw)<12,
                         "Invalid authority ID key")
                key=int(raw)
                _require(_id(key) and str(key)==raw, "Noncanonical authority ID")
                _keys(node,("rank","name","parent_id"),"lineage node")
                _require(isinstance(node["rank"],str) and node["rank"] in RANKS
                         and _text(node["name"],240)
                         and (node["parent_id"] is None or _id(node["parent_id"])), "Invalid lineage node")
                _require(key not in self.nodes or self.nodes[key]==node,
                         "Contradictory shared WoRMS lineage node")
                self.nodes[key]=dict(node)
        for key,node in self.nodes.items():
            parent=node["parent_id"]
            _require((parent is None and node["rank"]=="superdomain")
                     or (parent in self.nodes and RANK_ORDER.index(self.nodes[parent]["rank"])<RANK_ORDER.index(node["rank"])),
                     "Invalid authority rank order or missing parent")
            self.chain(key)
        for ledger,field in ((species,"species_mappings"),(ranks,"rank_mappings")):
            records=ledger.get(field)
            _require(isinstance(records,list), "Missing nomenclatural mappings")
            for rec in records:
                _require(isinstance(rec,dict), "Invalid nomenclatural mapping")
                is_species=field=="species_mappings"
                source_id=rec.get("aphia_id_in_source" if is_species else "source_aphia_id")
                status=rec.get("status" if is_species else "nomenclatural_status")
                # The species crosswalk lacks explicit original rank for
                # historical records (including trinomials). Never guess it.
                source_rank=("species" if status=="accepted" else "not_explicit_in_species_crosswalk") if is_species else rec.get("source_rank")
                accepted_rank="species" if is_species else rec.get("accepted_rank")
                target=rec.get("accepted_aphia_id")
                reports=[rec.get("report")] if is_species else rec.get("reports")
                lineage_url=rec.get("source" if is_species else "lineage_source")
                _require(_id(source_id) and _id(target) and target in self.nodes
                         and _text(rec.get("name_in_source"),240) and _text(status,240)
                         and _text(source_rank,80) and _texts(reports,required=True)
                         and self.nodes[target]["name"]==rec.get("accepted_name")
                         and self.nodes[target]["rank"]==accepted_rank
                         and _worms_name_source(rec.get("name_source"), source_id)
                         and _worms_lineage_source(lineage_url, target),
                         "Invalid mapping to accepted lineage")
                if not is_species:
                    _require(rec.get("inference_eligible") is False,
                             "Rank crosswalk must remain documentary")
                if status=="accepted":
                    _require(source_id==target and source_rank==accepted_rank
                             and rec["name_in_source"]==rec["accepted_name"],
                             "Accepted mapping is not an exact identity")
                    self.accepted[target].append(dict(rec))
                else:
                    for report in reports:
                        self.history[(source_id,source_rank,rec["name_in_source"],report)].append(dict(rec))

    @classmethod
    def load(cls,species,ranks,species_sha256,ranks_sha256):
        _require(all(isinstance(x,str) and HEX64.fullmatch(x) for x in (species_sha256,ranks_sha256)),
                 "Both ledger SHA-256 pins required")
        s,sd=_load(species,MAX_LEDGER,species_sha256)
        r,rd=_load(ranks,MAX_LEDGER,ranks_sha256)
        return cls(s,r,sd,rd)

    def add_accepted_supplement(self,path,expected_sha256):
        _require(isinstance(expected_sha256,str) and HEX64.fullmatch(expected_sha256),
                 "Supplement SHA-256 pin required")
        supplement,digest=_load(path,MAX_REQUEST,expected_sha256)
        _keys(supplement,("schema","authority","retrieved_on","lineage_snapshot",
                          "citation","records"),"accepted-status supplement")
        when=supplement["retrieved_on"]
        try:
            _require(isinstance(when,str) and date.fromisoformat(when).isoformat()==when
                     and when>=self.snapshot, "Invalid supplemental record date")
        except ValueError:
            raise ReconcileError("Invalid supplemental record date") from None
        _require(supplement["schema"]=="finder-worms-direct-accepted-supplement-v1"
                 and supplement["authority"]==AUTHORITY and supplement["lineage_snapshot"]==self.snapshot
                 and _supplement_citation(supplement["citation"], when, self.snapshot)
                 and isinstance(supplement["records"],list)
                 and 0<len(supplement["records"])<=MAX_ENTRIES, "Invalid accepted-status supplement")
        _require("accepted_status_supplement" not in self.provenance, "Supplement already loaded")
        seen=set();staged={}
        for record in supplement["records"]:
            _keys(record,("aphia_id","accepted_name","rank","status","valid_aphia_id",
                          "source","parent_relationship_revalidated"),"supplement record")
            key=self.resolve({k:record[k] for k in ("aphia_id","accepted_name","rank")},direct=False)
            _require(key not in seen and record["status"]=="accepted"
                     and _id(record["valid_aphia_id"]) and record["valid_aphia_id"]==key
                     and record["source"]==f"{WORMS_REST}AphiaRecordByAphiaID/{key}"
                     and record["parent_relationship_revalidated"] is False,
                     "Supplement must verify direct accepted status without changing frozen lineage")
            seen.add(key)
            staged[key]={"record":dict(record),"retrieved_on":when}
        for key,record in staged.items():
            self.accepted_supplement[key].append(record)
        self.provenance["accepted_status_supplement"]={"sha256":digest,"retrieved_on":when,
            "lineage_snapshot":self.snapshot,"citation":supplement["citation"],
            "parent_relationships_updated":False}

    def chain(self,key):
        _require(_id(key) and key in self.nodes, "Unknown authority ID")
        chain=[];seen=set()
        while key is not None:
            _require(key in self.nodes and key not in seen and len(chain)<64,
                     "Missing parent or cyclic authority lineage")
            seen.add(key);node=self.nodes[key]
            chain.append({"aphia_id":key,**node})
            key=node["parent_id"]
        return chain

    def resolve(self, ref, *, direct=True):
        _keys(ref,("aphia_id","accepted_name","rank"),"taxon reference")
        key=ref["aphia_id"]
        _require(_id(key) and key in self.nodes and self.nodes[key]["name"]==ref["accepted_name"]
                 and self.nodes[key]["rank"]==ref["rank"], "Unverified exact authority taxon")
        if direct:
            _require(bool(self.accepted.get(key) or self.accepted_supplement.get(key)), "No direct exact accepted-name mapping; lineage only")
        return key

    def describe(self,key):
        chain=self.chain(key)
        return {"authority":AUTHORITY,"retrieved_on":self.snapshot,"aphia_id":key,
                "accepted_name":self.nodes[key]["name"],"rank":self.nodes[key]["rank"],
                "direct_accepted_name_verified":bool(self.accepted.get(key) or self.accepted_supplement.get(key)),
                "lineage":chain,"direct_accepted_records":self.accepted.get(key,[]),
                "later_accepted_status_records":self.accepted_supplement.get(key,[])}

    def historical(self,ref):
        _keys(ref,("source_aphia_id","source_rank","name_in_source","report"),"historical reference")
        _require(_id(ref["source_aphia_id"]) and all(_text(ref[k],240) for k in
                 ("source_rank","name_in_source","report")), "Invalid historical reference")
        records=self.history.get((ref["source_aphia_id"],ref["source_rank"],
                                  ref["name_in_source"],ref["report"]),[])
        _require(bool(records), "Unverified historical reference")
        # Preserve the authority-specific original records; explicitly not
        # reidentified and never enter reconciliation support.
        return {"source_reference":ref,"nomenclatural_records":records,
                "inference_eligible":False,"historical_concept_reidentified":False,
                "original_historical_lineage_available":False}


def reconcile(request,ledger):
    _keys(request,("schema","authority","retrieved_on","candidate_list_exhaustive",
                   "unknowns_outside_catalog_possible","known_authority_conflict",
                   "candidates","unresolved_candidates","observations","historical_references",
                   "limitations"),"reconciliation request")
    _require(request["schema"]==SCHEMA and request["authority"]==AUTHORITY
             and request["retrieved_on"]==ledger.snapshot
             and request["candidate_list_exhaustive"] is False
             and request["unknowns_outside_catalog_possible"] is True
             and type(request["known_authority_conflict"]) is bool
             and _texts(request["limitations"],required=True)
             and _texts(request["unresolved_candidates"]), "Nonexhaustive authority-scoped request required")
    for key in ("candidates","observations","historical_references"):
        _require(isinstance(request[key],list) and len(request[key])<=MAX_ENTRIES,
                 "Invalid request collection")
    candidates=[ledger.resolve(ref) for ref in request["candidates"]]
    _require(len(set(candidates))==len(candidates), "Duplicate accepted candidate")
    historical=[ledger.historical(ref) for ref in request["historical_references"]]
    support=defaultdict(list);contradict=defaultdict(list);missing=[];unassessed=[]
    observation_ids=set();group_rank={}
    for o in request["observations"]:
        _keys(o,("observation_id","independence_group","target","state","observed_value",
                 "character","modality","source_reference","assessment","basis","evidence_kind",
                 "rank_specific_independent","externally_reviewed","limitations"),"observation")
        _require(all(_text(o[k],240) for k in ("observation_id","character","modality"))
                 and _text(o["source_reference"]) and _texts(o["limitations"],required=True)
                 and o["observation_id"] not in observation_ids
                 and o["state"] in STATES and o["evidence_kind"] in EVIDENCE_KINDS and o["assessment"] in ("supports","contradicts","unassessed")
                 and type(o["rank_specific_independent"]) is bool
                 and type(o["externally_reviewed"]) is bool, "Invalid observation")
        observation_ids.add(o["observation_id"])
        state=o["state"];assessment=o["assessment"]
        if state in ("unknown","not_observable"):
            _require(o["observed_value"] is None and assessment=="unassessed",
                     "Missing observation cannot assert presence, absence or evidence")
        elif state=="observed_absent":
            _require(o["observed_value"]=="absent", "Absence must be explicitly observed")
        elif state=="observed_present":
            _require(o["observed_value"]=="present", "Presence must be explicitly observed")
        else:
            _require(_text(o["observed_value"]), "Observed value must be explicit documentary text")
        if assessment=="unassessed":
            _require(o["basis"]=="unassessed" and o["rank_specific_independent"] is False
                     and o["independence_group"] is None, "Unassessed observation cannot be support")
            if o["target"] is not None:
                ledger.resolve(o["target"],direct=False)
            (missing if state in ("unknown","not_observable") else unassessed).append(o)
        else:
            _require(o["basis"]=="external_rank_specific_review"
                     and o["evidence_kind"]=="direct_observed_character"
                     and o["rank_specific_independent"] is True and o["externally_reviewed"] is True
                     and _text(o["independence_group"],240), "Independent reviewed rank evidence required")
            target=ledger.resolve(o["target"])
            rank=ledger.nodes[target]["rank"]
            _require(rank in OUTPUT_RANKS, "Assessed rank outside supported documentary output contract")
            group=o["independence_group"]
            _require(group not in group_rank or group_rank[group]==rank,
                     "Evidence group reused across ranks")
            group_rank[group]=rank
            (support if assessment=="supports" else contradict)[target].append(o)

    all_keys=set(candidates)|set(support)|set(contradict)
    lineages={key:{n["aphia_id"] for n in ledger.chain(key)} for key in all_keys}
    def comparable(a,b):
        return a in lineages[b] or b in lineages[a]
    rejected=[];eligible=[]
    for key in support:
        reasons=[]
        if request["known_authority_conflict"]:
            reasons.append("known_authority_conflict")
        if request["unresolved_candidates"]:
            reasons.append("unresolved_plausible_candidate")
        if any(not comparable(key,c) for c in candidates):
            reasons.append("incompatible_plausible_candidate")
        if any(not comparable(key,c) for c in support):
            reasons.append("incompatible_external_rank_support")
        # A direct contradiction at this taxon or an ancestor prevents a
        # descendant conclusion, never transfers a character or eliminates
        # other taxa. A contradiction at a descendant is not an ancestor fact.
        if any(c in lineages[key] for c in contradict):
            reasons.append("direct_or_ancestral_taxon_contradiction")
        if reasons:
            rejected.append({"taxon":ledger.describe(key),"reason_codes":reasons})
        else:
            eligible.append(key)
    selected=max(eligible,key=lambda k:len(lineages[k])) if eligible else None
    status="tentative_rank" if selected is not None else "abstain"
    return {"schema":SCHEMA,"identification_status":status,
            "taxon":ledger.describe(selected) if selected is not None else None,
            "calibrated_confidence":None,"scientific_validation":False,
            "authority_provenance":ledger.provenance,
            "alternatives":[ledger.describe(k) for k in candidates],
            "candidate_list_exhaustive":False,"unknowns_outside_catalog_possible":True,
            "unresolved_candidates":request["unresolved_candidates"],
            "known_authority_conflict":request["known_authority_conflict"],
            "supporting_observations":support.get(selected,[]),
            "other_rank_support_observations":[o for k,v in support.items() if k!=selected for o in v],
            "conflicting_observations":[o for obs in contradict.values() for o in obs],
            "missing_observations":missing,"unassessed_observations":unassessed,
            "blocked_rank_proposals":rejected,"historical_context":historical,
            "reason_codes":(["exact_rank_external_support_no_known_blocker"] if selected is not None
                            else ["no_defensible_rank_specific_support"]),
            "limitations":request["limitations"]+[
                "Documentary reconciliation only; external observations are declarations, not verified measurements.",
                "Ancestry is consistency checking only, never evidence or confidence.",
                "Unknown and non-observable are not absence. No character inheritance, interval or geographic exclusion.",
                "Historical names remain documentary; no reidentification. Independent rank validation is required."]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("species-ledger","rank-ledger","request"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("species-sha256","rank-sha256"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--accepted-supplement",type=Path)
    parser.add_argument("--supplement-sha256")
    args=parser.parse_args(argv)
    try:
        ledger=WoRMSLedger.load(args.species_ledger,args.rank_ledger,args.species_sha256,args.rank_sha256)
        _require((args.accepted_supplement is None)==(args.supplement_sha256 is None),
                 "Supplement file and pin must be supplied together")
        if args.accepted_supplement is not None:
            ledger.add_accepted_supplement(args.accepted_supplement,args.supplement_sha256)
        request,_=_load(args.request,MAX_REQUEST)
        result=reconcile(request,ledger)
    except (ReconcileError,TypeError,KeyError,ValueError,OSError,RecursionError,OverflowError):
        parser.exit(2,"Documentary reconciliation blocked: invalid authority, ledger or request.\n")
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
