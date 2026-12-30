"""Validate and compare two private human drafts from naso_blind_review.

No images, source labels, taxonomic lookup, label changes or eligibility.
Run from the repository as python -m tools.naso_blind_drafts.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

from tools.naso_blind_review import (
    FIELDS, CHOICES, TEXT, ID, SHA, MAX_INDEX, MAX_IMAGES,
)
from finder_audit.naso_field_views import _root_fd, _private_read, _name, _exists_at, _private_mode
from finder_audit.naso_field_head import NasoFieldError

VISIBILITY = tuple(key for key, _ in FIELDS)
CHOICE_VALUES = {key: tuple(values) for key, _, values in CHOICES}
TEXT_FIELDS = tuple(key for key, _ in TEXT)
REQUIRED_CONTEXT = tuple(k for k in CHOICE_VALUES if k not in ("best_support", "rostrum_state", "caudal_state"))
CATEGORICAL_STATES = {"rostrum_state": "head_profile", "caudal_state": "caudal_shape"}
LITERAL_STATES = {"flank_state": "flank_pattern", "plate_state": "peduncle_plates",
                  "dorsal_state": "dorsal_pigment", "anal_state": "anal_pigment"}
FIELDS_EXACT = {"id", "review_status", *VISIBILITY, *CHOICE_VALUES, *TEXT_FIELDS}
STATES = ("O", "N", "I")
INDETERMINATE_TEXT = ("indeterminate", "indeterminado", "indeterminada")
MAX_TEXT_UTF16 = 4000  # browser maxlength contract
MAX_DRAFT = 80 * 1024 * 1024
SCHEMA = "finder-naso-blind-drafts-summary-v1"
QUEUE_SCHEMA = "finder-naso-blind-drafts-private-queue-v1"


class DraftError(ValueError):
    pass


def _unique(pairs):
    obj = {}
    for key,value in pairs:
        if key in obj:
            raise DraftError("Duplicate JSON object field")
        obj[key]=value
    return obj


def _invalid(_):
    raise DraftError("Invalid JSON constant")


def _jsonl(data, limit, *, allow_bom=False):
    # JSONL uses literal LF boundaries, not Unicode splitlines (which would
    # incorrectly treat e.g. U+2028 inside a JSON string as a record separator).
    try:
        text=data.decode("utf-8-sig" if allow_bom else "utf-8")
        if text.endswith("\n"):
            text=text[:-1]
        lines=text.split("\n")
        if not 1 <= len(lines) <= limit:
            raise DraftError("Invalid JSONL record count")
        output=[]
        for line in lines:
            if not line.strip():
                raise DraftError("Blank JSONL record")
            row=json.loads(line,object_pairs_hook=_unique,parse_constant=_invalid)
            if not isinstance(row,dict):
                raise DraftError("JSONL record must be an object")
            output.append(row)
        return output
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise DraftError("Invalid bounded JSONL document") from None


def _index(data, expected_sha):
    if not isinstance(expected_sha,str) or not SHA.fullmatch(expected_sha) or hashlib.sha256(data).hexdigest()!=expected_sha:
        raise DraftError("Blind index does not match independently pinned SHA-256")
    ids=set();digests=set()
    for row in _jsonl(data,MAX_IMAGES):
        if (set(row)!={"id","sha256"} or not isinstance(row["id"],str)
                or not ID.fullmatch(row["id"]) or not isinstance(row["sha256"],str)
                or not SHA.fullmatch(row["sha256"])):
            raise DraftError("Invalid blind index row")
        if row["id"] in ids or row["sha256"] in digests:
            raise DraftError("Duplicate blind index ID or SHA-256")
        ids.add(row["id"]);digests.add(row["sha256"])
    return ids


def _bounded_text(value):
    try:
        return (isinstance(value,str) and len(value.encode("utf-16-le"))//2 <= MAX_TEXT_UTF16
                and not any(ord(c)<32 and c not in "\t\n\r" for c in value)
                and not any(0x7f <= ord(c) <= 0x9f for c in value))
    except UnicodeError:
        return False


def _row_errors(row):
    """Fixed reason codes and field names, never interpolate a draft value."""
    errors=set()
    def add(field,code):
        errors.add((field,code))
    if row["review_status"]!="draft":
        add("review_status","must_remain_draft")
    for key in VISIBILITY:
        if row[key] not in STATES:
            add(key,"visibility_required_or_invalid")
    for key in REQUIRED_CONTEXT:
        if row[key] not in CHOICE_VALUES[key]:
            add(key,"context_required_or_invalid")
    if row["best_support"] not in ("",*CHOICE_VALUES["best_support"]):
        add("best_support","optional_hypothesis_invalid")
    for key in TEXT_FIELDS:
        if not _bounded_text(row[key]):
            add(key,"text_bound_or_encoding_invalid")
    if not row["note"].strip():
        add("note","justification_required")
    for key,visibility in CATEGORICAL_STATES.items():
        value=row[key]
        if value not in ("",*CHOICE_VALUES[key]):
            add(key,"state_invalid")
        elif row[visibility]=="O" and not value:
            add(key,"observable_state_required")
        elif row[visibility] in ("N","I") and value not in ("","indeterminate"):
            add(key,"nonobservable_determinate_state")
    for key,visibility in LITERAL_STATES.items():
        value=row[key]
        if row[visibility]=="O" and not value.strip():
            add(key,"observable_literal_state_required")
        elif row[visibility] in ("N","I") and value.strip() and value.strip().casefold() not in INDETERMINATE_TEXT:
            add(key,"nonobservable_literal_not_indeterminate")
    fish=row["any_fish_in_frame"];organism=row["organism_type"];naso=row["any_naso_in_frame"]
    if organism=="fish" and fish!="present":
        add("any_fish_in_frame","focal_fish_requires_present")
    if naso=="possible" and fish!="present":
        add("any_naso_in_frame","possible_naso_requires_fish_present")
    if fish=="absent_apparent" or organism in ("non_fish","indeterminate"):
        for field in VISIBILITY:
            if row[field]!="I":
                add(field,"no_recognizable_focal_fish_requires_I")
    if row["focal_sufficient"]=="yes" and (
            row["focal_subject"]!="single_clear" or organism!="fish" or fish!="present"):
        add("focal_sufficient","sufficient_requires_clear_focal_fish")
    hyp=row["best_support"]
    if hyp=="Naso_possible" and (naso!="possible" or organism!="fish"):
        add("best_support","hypothesis_inconsistent_with_context")
    elif hyp=="other_fish" and organism!="fish":
        add("best_support","hypothesis_inconsistent_with_context")
    elif hyp=="non_fish" and organism!="non_fish":
        add("best_support","hypothesis_inconsistent_with_context")
    return sorted(errors)


def _draft(data):
    # Duplicates are reported and block comparisons; never select one as truth.
    rows={};duplicates=Counter();errors={}
    for row in _jsonl(data,MAX_IMAGES,allow_bom=True):
        if (set(row)!=FIELDS_EXACT or not all(isinstance(value,str) for value in row.values())
                or not ID.fullmatch(row["id"])):
            raise DraftError("Draft must use the exact exported string-only schema")
        token=row["id"]
        if token in rows:
            duplicates[token]+=1
        else:
            rows[token]=row
        problems=_row_errors(row)
        if problems:
            errors.setdefault(token,set()).update(problems)
    return rows,duplicates,errors


def _counts(pairs,labels):
    c=Counter(pairs)
    return {x:{y:c[x,y] for y in labels} for x in labels}


def _summary_of_valid(a,b,ids):
    visibility={}
    for field in VISIBILITY:
        pairs=[(a[i][field],b[i][field]) for i in ids]
        visibility[field]={"paired_counts_a_by_b":_counts(pairs,STATES),
                           "exact_agreement":sum(x==y for x,y in pairs),
                           "both_observable":sum(x==y=="O" for x,y in pairs)}
    categorical={}
    for field,vfield in CATEGORICAL_STATES.items():
        both=[(a[i][field],b[i][field]) for i in ids if a[i][vfield]==b[i][vfield]=="O"]
        determinate=[(x,y) for x,y in both if x not in ("","indeterminate") and y not in ("","indeterminate")]
        allowed=tuple(x for x in CHOICE_VALUES[field] if x!="indeterminate")
        categorical[field]={"both_observable":len(both),"both_determinate":len(determinate),
                            "both_determinate_exact_agreement":sum(x==y for x,y in determinate),
                            "determinate_pairs_a_by_b":_counts(determinate,allowed),
                            "indeterminate_or_missing":len(both)-len(determinate)}
    # Provisional hypotheses and literal text never become a distribution of
    # labels or substantive agreement, and no verbatim string is emitted.
    return {"visibility":visibility,"categorical_states":categorical,
            "context_exact_difference_counts":{
                field:sum(a[i][field]!=b[i][field] for i in ids) for field in REQUIRED_CONTEXT},
            "optional_hypothesis_difference_count":sum(a[i]["best_support"]!=b[i]["best_support"] for i in ids),
            "literal_text_difference_counts":{field:sum(a[i][field]!=b[i][field] for i in ids) for field in TEXT_FIELDS},
            "nonsemantic_text_comparison_only":True}


def compare_bytes(index_data,index_sha256,draft_a,draft_b):
    """Parse pinned index and two independently exported human drafts in memory."""
    ids=_index(index_data,index_sha256)
    a,ad,ae=_draft(draft_a);b,bd,be=_draft(draft_b)
    ordered=sorted(ids)
    identical=(draft_a==draft_b)
    validation={}
    queue={}
    def entry(i):
        return queue.setdefault(i,{"schema":QUEUE_SCHEMA,"id":i,"validation_issues":[],
                                   "visibility_differences":[],"categorical_state_differences":[],
                                   "context_differences":[],"optional_hypothesis_differs":False,
                                   "literal_text_differences_not_semantic":[],"review_flags":[],
                                   "review_status":"pending_human_reconciliation","model_eligible":False})
    for reader,rows,dups,errors in (("A",a,ad,ae),("B",b,bd,be)):
        missing=ids-set(rows);extra=set(rows)-ids
        error_counts=Counter(code for problems in errors.values() for _,code in problems)
        validation[reader]={"unique_rows":len(rows),"missing_index_ids":len(missing),
                            "extra_nonindex_ids":len(extra),"duplicate_id_count":len(dups),
                            "duplicate_rows":sum(dups.values()),"rows_with_validation_errors":len(errors),
                            "validation_reason_counts":dict(sorted(error_counts.items()))}
        for token in sorted(missing):
            entry(token)["validation_issues"].append({"reader":reader,"field":"id","code":"missing_index_id"})
        for token in sorted(ids&set(dups)):
            entry(token)["validation_issues"].append({"reader":reader,"field":"id","code":"duplicate_id"})
        for token in sorted(ids&set(errors)):
            for field,code in sorted(errors[token]):
                entry(token)["validation_issues"].append({"reader":reader,"field":field,"code":code})
    blocked=any(any(v[k] for k in ("missing_index_ids","extra_nonindex_ids","duplicate_id_count",
                                   "rows_with_validation_errors")) for v in validation.values())
    comparisons=None
    same_responses=None if blocked else a==b
    if not blocked:
        comparisons=_summary_of_valid(a,b,ordered)
        for i in ordered:
            row_a,row_b=a[i],b[i]
            groups={
                "visibility_differences":[k for k in VISIBILITY if row_a[k]!=row_b[k]],
                "categorical_state_differences":[k for k in CATEGORICAL_STATES if row_a[k]!=row_b[k]],
                "context_differences":[k for k in REQUIRED_CONTEXT if row_a[k]!=row_b[k]],
                "optional_hypothesis_differs":row_a["best_support"]!=row_b["best_support"],
                "literal_text_differences_not_semantic":[k for k in TEXT_FIELDS if row_a[k]!=row_b[k]],
            }
            flags=[]
            if any(r["identifying_text_apparent"]!="no" for r in (row_a,row_b)):
                flags.append("possible_blinding_compromise_needs_review")
            if identical:
                flags.append("identical_draft_bytes_reader_independence_unverified")
            elif same_responses:
                flags.append("identical_draft_responses_reader_independence_unverified")
            if any(groups.values()) or flags:
                entry(i).update(groups,review_flags=flags)
    summary={"schema":SCHEMA,"status":"draft_validation_blocked" if blocked else "pending_human_reconciliation",
             "index_records":len(ids),"validation":validation,"comparison_performed":not blocked,
             "comparisons":comparisons,"private_queue_records":len(queue),
             "all_index_records_pending_human_review":len(ids),"draft_bytes_identical":identical,
             "draft_responses_identical":same_responses,"review_completed":False,
             "reader_independence_verified":False,"expert_diagnosis_validated":False,
             "scientific_accuracy_measured":False,"truth_established":False,
             "eligibility_assigned":0,"model_eligible_records":0,"labels_changed":0,
             "limitations":["Exact file/field agreement is not biological truth or reader independence.",
                            "Unknown, unobservable and apparent absence remain distinct declarations.",
                            "Hypotheses and literal text comparisons are not species labels or semantic adjudication.",
                            "No source, raw image or external record was accessed; pinned index is transport only.",
                            "Every image remains pending externally authorized human review, including agreement."]}
    return summary,[queue[i] for i in sorted(queue)]


def _write(rootfd,name,summary,queue):
    directory=None
    try:
        os.mkdir(name,mode=0o700,dir_fd=rootfd)
        directory=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd)
        _private_mode(os.fstat(directory),"Private output directory")
        payloads={"summary.json":(json.dumps(summary,sort_keys=True,ensure_ascii=False)+"\n").encode(),
                  "discordance-queue.jsonl":"".join(json.dumps(row,sort_keys=True)+"\n" for row in queue).encode()}
        for filename,data in payloads.items():
            fd=os.open(filename,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=directory)
            with os.fdopen(fd,"wb") as stream:
                stream.write(data)
    except OSError:
        raise DraftError("Private output failed; existing files never overwritten") from None
    finally:
        if directory is not None:
            os.close(directory)


def reconcile_private(*,private_root,index,index_sha256,draft_a,draft_b,private_output):
    names=[_name(n) for n in (index,draft_a,draft_b,private_output)]
    if len(set(names))!=len(names):
        raise DraftError("Distinct index, reader files and output names required")
    with _root_fd(private_root) as fd:
        if _exists_at(fd,private_output):
            raise DraftError("Private output already exists")
        index_data=_private_read(fd,index,MAX_INDEX,"blind index")
        # Validate the pinned index before reading either reader draft.
        _index(index_data,index_sha256)
        a=_private_read(fd,draft_a,MAX_DRAFT,"reader A draft")
        b=_private_read(fd,draft_b,MAX_DRAFT,"reader B draft")
        summary,queue=compare_bytes(index_data,index_sha256,a,b)
        _write(fd,private_output,summary,queue)
    return summary


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",type=Path,required=True)
    for key in ("index","index-sha256","draft-a","draft-b","private-output"):
        parser.add_argument("--"+key,required=True)
    try:
        result=reconcile_private(**vars(parser.parse_args(argv)))
    except (DraftError,NasoFieldError,OSError,ValueError,TypeError,RecursionError,OverflowError):
        parser.exit(2,"Private blind-draft reconciliation blocked: invalid paths, pin, JSONL or schema.\n")
    print(json.dumps({"status":result["status"],"index_records":result["index_records"],
                      "private_queue_records":result["private_queue_records"],
                      "eligibility_assigned":0,"labels_changed":0},sort_keys=True))
    # A structurally readable but inconsistent/incomplete review has a private
    # correction queue and returns nonzero; no pairwise agreement is computed.
    return 2 if result["status"]=="draft_validation_blocked" else 0


if __name__=="__main__":
    raise SystemExit(main())
