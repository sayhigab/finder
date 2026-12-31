"""Offline VLM colour-observability comparison on the frozen 12 reviewed crops.

Not a species classifier, training procedure, or independent validation.
Two option orders are fixed before inference, and no individual outputs leave
private memory. Exact one-letter replies only; no post-hoc prompt editing.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch
import zipfile

from acanthurus_biocap_trait_compare import (OLD_ARCHIVE, TRAIT_ARCHIVE, TRAIT_PLAN,
    OLD_RESULT, STATES, ALLOWED, read_json_member, r, v, h, s, hold, d, p, trait)

MODEL = "HuggingFaceTB/SmolVLM-256M-Instruct"
REVISION = "d039ab0d4b9311b617e8ffec1d06c8464364aeb3"
WEIGHTS = "74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e"
WEIGHTS_BYTES = 513028808
# Four answers, including explicit other/unknown, with A/B reversed.
OPTIONS = {"caudal_posterior": (("yellow_orange", "yellow or orange"), ("white_light_blue", "white or light blue")),
           "dorsal_margin": (("orange_red", "orange or red"), ("light_blue_white", "light blue or white"))}
REGION_NAMES = {"caudal_posterior": "posterior edge of the tail fin", "dorsal_margin": "outer margin of the dorsal fin"}


def prompt(part, reverse=False):
    options = OPTIONS[part][::-1] if reverse else OPTIONS[part]
    text = (f"Look only at the visible {REGION_NAMES[part]} in this photo, not the fish species. "
            "What apparent colour is the edge? Choose D if the edge is unclear or the lighting or blur "
            "prevents a decision. Reply with exactly one letter and nothing else. "
            f"A: {options[0][1]}. B: {options[1][1]}. C: other colour. D: cannot tell.")
    return text, {"A": options[0][0], "B": options[1][0], "C": "other", "D": "unknown"}


def parse_answer(answer, mapping):
    return mapping.get(answer.strip(), "invalid")


def settle(first, second):
    if "invalid" in (first, second):
        return "invalid"
    return first if first == second else "order_disagreement"


def metrics_one(part, pair_read, baseline, first, second):
    a, b = pair_read
    if a not in ALLOWED[part] | {"other", "unknown"} or b not in ALLOWED[part] | {"other", "unknown"}:
        r.fail("Unrecognized reader state")
    final = settle(first, second)
    c = Counter(regions=1, baseline_ranked=int(baseline is not None),
                order_consistent=int(first == second and final != "invalid"),
                order_disagreement=int(final == "order_disagreement"),
                invalid=int(final == "invalid"), explicit_unknown=int(final == "unknown"),
                explicit_other=int(final == "other"),
                single_choice=int(final in {x[0] for x in OPTIONS[part]}))
    if a == b and a in ALLOWED[part]:
        c["applicable_agreement"] += 1
        c["baseline_nominal_matches"] += baseline == STATES[a]
        c["vlm_nominal_matches"] += final == STATES[a]
    elif a == b and a in {"other", "unknown"}:
        c["reader_"+a] += 1
        c["vlm_matches_reader_"+a] += final == a
        c["colour_choice_with_unresolved_state"] += final in {x[0] for x in OPTIONS[part]}
    else:
        c["reader_disagreement"] += 1
        c["colour_choice_with_unresolved_state"] += final in {x[0] for x in OPTIONS[part]}
    return c

MODEL_FILES = {'added_tokens.json': (4739, '74135b8664b56088c0006f1c8e848d79a8eba003411f72ebf1dc2ee96227be3a'),
 'chat_template.json': (516, '12462caec000542ca1bb73cd0ba25aaf320d90335fc46731fa6a8355ea34bd26'),
 'config.json': (7353, 'b70fb4bfde88df9eeebc9d8ff523733b8bf70d6c9b06c610325960e06ae9db52'),
 'generation_config.json': (136, '067a2a54e5f87162ecac6e0e911cc4665fc8f7f3324794ecbac0f76badb56636'),
 'merges.txt': (466391, '0b54e8aa4e53d5383e2e4bc635a56b43f9647f7b13832d5d9ecd8f82dac4f510'),
 'model.safetensors': (513028808, '74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e'),
 'preprocessor_config.json': (486, '6cb6e36d6fcb88ca1502c4a26750715dc3e7dedddc9a8f17b27d8d167d1457e7'),
 'processor_config.json': (68, 'e7bff42da73ae9eec9042ef20e066e11f1ee20f025358ff79131e3c0fb549b46'),
 'special_tokens_map.json': (1069, 'aa0ff906077086dfa9734a7f97f68c825877a48f9468807be65504495cdeef09'),
 'tokenizer.json': (3548256, '5ece781dc8d2b2f3e2f289ca0ae50b17cfc27dd27bfe7971bb8241e0b964331a'),
 'tokenizer_config.json': (28336, '8a68fb58021bc3df79d70f3d5fa79d2e709083872be1f6965cc9bcd12f3ba66a'),
 'vocab.json': (800662, '82b84012e3add4d01d12ba14442026e49b8cbbaead1f79ecf3d919784f82dc79')}

def compare(a):
    from io import BytesIO
    import resource  # Linux-only CPU experiment; tests use only pure counting functions.
    with v._root_fd(a.archive_root) as afd, v._root_fd(a.private_root) as fd:
        old_data = v._private_read(afd, a.old_archive, 16*1024*1024, "prior source archive")
        trait_data = v._private_read(afd, a.trait_archive, 2*1024*1024, "prior trait readings")
        v._pin(old_data, OLD_ARCHIVE, "prior source archive")
        v._pin(trait_data, TRAIT_ARCHIVE, "prior trait readings")
        with zipfile.ZipFile(BytesIO(old_data)) as old_zip, zipfile.ZipFile(BytesIO(trait_data)) as tr_zip:
            plan = read_json_member(tr_zip, "trait-comparison-plan.json", TRAIT_PLAN)
            if plan["prompts_sha256"] != trait.prompts_pin():
                r.fail("Prompt set changed")
            mapping = read_json_member(tr_zip, "trait-blind-mapping.json", plan["mapping_sha256"])
            old_result = read_json_member(tr_zip, "trait-real-private.json", OLD_RESULT, array=True)
            readings = [read_json_member(tr_zip, "finder-trait-reader-"+reader+".json",
                                         plan["reader_"+reader+"_sha256"], array=True) for reader in ("a", "b")]
            old_boxes = read_json_member(old_zip, "lote12/boxes-lote12-frozen.json", plan["boxes_sha256"])
            old_regions = read_json_member(old_zip, "lote12/regions-lote12-frozen.json", plan["regions_sha256"])
        ancillary = [a.registry, a.boxes, a.holds, a.regions]
        obj, gallery, boxes, _ = s.reviewed_gallery(fd, a.registry, a.registry_sha256,
                                                     a.boxes, a.boxes_sha256, ancillary)
        raw = v._private_read(fd, a.holds, hold.MAX_JSON, "rights hold")
        v._pin(raw, a.holds_sha256, "rights hold")
        held = hold.read_holds(raw, a.registry_sha256, obj["rows"])
        if set(held) & set(boxes):
            r.fail("Held asset still present")
        hold.require_all_linked_gallery_held(obj["rows"], held, set(boxes))
        _, rows, boxes1, regions, _ = p.reviewed_regions(fd, a.registry, a.registry_sha256,
                                                        a.boxes, a.boxes_sha256,
                                                        a.regions, a.regions_sha256, ancillary)
        if boxes1 != boxes:
            r.fail("Focal box disagreement")
        current = {row["record_id"]: row for row in rows}
        prior_boxes = {row["record_id"]: row for row in old_boxes["rows"]}
        prior_regions = {row["record_id"]: row for row in old_regions["rows"]}
        if set(mapping) != set(plan["tokens"]) or len(plan["tokens"]) != len(mapping):
            r.fail("Prior cohort mismatch")
        if not set(current) <= {x["record_id"] for x in mapping.values()}:
            r.fail("Unreviewed new region in comparison")
        results = {x["token"]: x for x in old_result}
        read = [{(x["token"], x["region"]): x["state"] for x in y} for y in readings]
        work = []
        for token in plan["tokens"]:
            x = mapping[token]
            record = x["record_id"]
            if record in held:
                continue
            if record not in current:
                r.fail("Prior non-held approved region disappeared")
            row = current[record]
            if (row["sha256"] != x["original_sha256"] or
                prior_boxes[record]["original_sha256"] != row["sha256"] or
                prior_regions[record]["original_sha256"] != row["sha256"] or
                s.union_boxes(prior_boxes[record]["readings"]) != boxes[record]):
                r.fail("Original or focal crop binding differs")
            for part in p.REGIONS:
                if list(regions[record][part]) != list(x["regions"][part]) or p.region_box(
                        prior_regions[record]["regions"][part]) != regions[record][part]:
                    r.fail("Region crop binding differs")
            focal = p.read_focal(fd, row, boxes[record])
            previous = results[token]
            if previous["result"]["prompts_sha256"] != trait.prompts_pin():
                r.fail("Prior ranking prompt binding differs")
            for i, (attribute, part, first, second) in enumerate(trait.CONTRASTS):
                im = p.crop_region(focal, regions[record][part])
                baseline = previous["result"]["character_rankings"][i]
                rank = baseline["ranking"]
                if (im is None or baseline["character_id"] != attribute or baseline["state"] != "unknown"
                    or (rank and set(rank) != {first[0], second[0]})):
                    r.fail("Prior ranking or crop invalid")
                pair_read = tuple(x[(token, part)] for x in read)
                work.append((i, attribute, part, first, second, im, pair_read, rank[0] if rank else None))

        if len(work) != 12 or len(current) != 6 or len(mapping)-len(current) != 1:
            r.fail("Frozen six-original comparison changed")
        metrics = {part: Counter() for part in p.REGIONS}
        durations = []
        # Local-only fixed model files; no remote code or pickle.
        with patch.object(socket.socket, "connect", d._network_blocked), \
             patch.object(socket.socket, "connect_ex", d._network_blocked), \
             patch.object(socket, "create_connection", d._network_blocked):
            import torch
            import transformers
            from transformers import AutoProcessor, AutoModelForVision2Seq
            torch.set_num_threads(2)
            # Verify the complete pinned snapshot before loading.
            with v._root_fd(a.model_root) as mfd:
                path = Path(a.model_root)
                for name, (size, expected) in MODEL_FILES.items():
                    data = v._private_read(mfd, name, size, "pinned model artifact")
                    v._pin(data, expected, "pinned model artifact")
                    if len(data) != size:
                        r.fail("Model artifact size mismatch")
                    del data
            if {entry.name for entry in path.iterdir()} != set(MODEL_FILES):
                r.fail("Unexpected model snapshot files")
            model = AutoModelForVision2Seq.from_pretrained(str(path), local_files_only=True,
                trust_remote_code=False, use_safetensors=True, torch_dtype=torch.float32).to("cpu").eval()
            processor = AutoProcessor.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
            for _, _, part, _, _, im, pair_read, baseline in work:
                choices = []
                for reverse in (False, True):
                    question, answer_map = prompt(part, reverse)
                    messages = [{"role":"user","content":[{"type":"image"},{"type":"text","text":question}]}]
                    template = processor.apply_chat_template(messages, add_generation_prompt=True)
                    started = time.monotonic()
                    inputs = processor(text=template, images=[im], return_tensors="pt", do_image_splitting=False)
                    with torch.inference_mode():
                        output = model.generate(**inputs, max_new_tokens=8, do_sample=False)
                    result = processor.decode(output[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True)
                    choices.append(parse_answer(result, answer_map))
                    durations.append(time.monotonic()-started)
                metrics[part].update(metrics_one(part, pair_read, baseline, *choices))
    return {"schema":"finder-acanthurus-smolvlm-trait-dev-v1", "usage":r.USAGE,
            "previously_viewed":True, "model":MODEL, "revision":REVISION, "weights_sha256":WEIGHTS,
            "prompt_sha256":hashlib.sha256(h._canonical([prompt(part, rev)[0] for part in p.REGIONS for rev in (False,True)]).encode()).hexdigest(),
            "original_trait_plan_sha256":TRAIT_PLAN, "regions_sha256":a.regions_sha256,
            "regions":len(work), "paired_originals":len(work)//2, "inferences":len(durations),
            "prior_originals_excluded_by_rights":len(mapping)-len(current),
            "metrics":{part:dict(metric) for part,metric in metrics.items()},
            "median_seconds":float(__import__("statistics").median(durations)),
            "peak_rss_kib_linux":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "runtime":{"torch":torch.__version__,"transformers":transformers.__version__},
            "identification":None,"confidence":None,"state":"unknown","training_performed":False,
            "scientific_validation":False,"independence_certified":False,"model_eligible":False,"status":"abstain"}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private-root", "model-root", "archive-root"):
        parser.add_argument("--"+name, type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256",
                 "holds", "holds-sha256", "regions", "regions-sha256",
                 "old-archive", "trait-archive"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        print(json.dumps(compare(a), sort_keys=True, indent=2, allow_nan=False))
    except (h.NasoFieldError, ValueError, OSError, TypeError, RuntimeError,
            KeyError, ImportError, Warning, zipfile.BadZipFile):
        print("VLM trait comparator blocked: invalid prior evidence, geometry, or model.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
