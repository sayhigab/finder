"""Compare official MNRJ exports against GBIF without releasing record IDs.

Source-specific catalog linkage only. No media, new taxonomic labels or visual
training eligibility are inferred from lot counts or a historic synonym.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

PLAN = json.loads(Path(__file__).with_name("plan.json").read_text())


def pinned_inputs(source):
    out = {}
    for name, pin in PLAN["files"].items():
        with (source / name).open("rb") as stream:
            data = stream.read(pin["bytes"] + 1)
        if len(data) != pin["bytes"] or sha256(data).hexdigest() != pin["sha256"]:
            raise ValueError("Pinned source mismatch: " + name)
        out[name] = data
    return out


def table(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def indexed(rows, id_field, prefix=""):
    """Use only exact source-defined identifiers, never generic numeric suffixes."""
    result = {}
    for row in rows:
        ident = row[id_field]
        if not isinstance(ident, str) or not ident.startswith(prefix):
            raise ValueError("Unexpected catalog prefix")
        ident = ident[len(prefix):]
        if not re.fullmatch(r"[0-9]+", ident) or ident in result:
            raise ValueError("Noncanonical or duplicate catalog identifier")
        result[ident] = row
    return result


def direct_index(csv_rows, dwc_rows, historical_rows):
    direct_csv = indexed(csv_rows, "mnrj", "MNRJ ")
    direct_dwc = indexed(dwc_rows, "catalogNumber")
    historical = indexed(historical_rows, "catalogNumber")
    if direct_csv.keys() != direct_dwc.keys() or direct_dwc.keys() & historical.keys():
        raise ValueError("Inconsistent or duplicated direct export identities")
    for row in dwc_rows + historical_rows:
        if (row["institutionCode"], row["collectionCode"], row["basisOfRecord"]) != (
            "MNRJ", "Ichthyology", "PreservedSpecimen"
        ):
            raise ValueError("Unexpected direct collection identity")
    for ident, row in direct_csv.items():
        if row["genus"] != "Acanthurus" or row["family"] != "Acanthuridae":
            raise ValueError("Unexpected genus/family in direct CSV")
        other = direct_dwc[ident]
        if (row["genus"] + " " + row["species"], row["country"]) != (
            other["scientificName"], other["country"]
        ):
            raise ValueError("Direct export taxon or country discrepancy")
    if any(r["genus"] != "Teuthis" for r in historical_rows):
        raise ValueError("Unexpected historical query result")
    return direct_csv, direct_dwc, historical


def gbif_index(payload, species):
    if payload["count"] != len(payload["results"]) or not payload["endOfRecords"]:
        raise ValueError("Incomplete GBIF snapshot")
    for row in payload["results"]:
        if (row.get("datasetKey"), row.get("institutionCode"), row.get("collectionCode"),
            row.get("countryCode"), row.get("basisOfRecord"), row.get("species")) != (
            PLAN["source_gbif_dataset"], "MNRJ", "MNRJ_Ictiologia", "BR",
            "PRESERVED_SPECIMEN", "Acanthurus " + species
        ):
            raise ValueError("Unexpected GBIF record identity")
    return indexed(payload["results"], "catalogNumber")


def compare(direct_csv, direct_dwc, historical, gbif, species):
    literal = "Acanthurus " + species
    exact = {k for k, r in direct_dwc.items()
             if r["scientificName"] == literal and r["country"] == "Brasil"}
    known = direct_dwc | historical
    common = set(gbif) & exact
    old = {k for k in gbif if k in historical and species == "bahianus"
           and historical[k]["scientificName"] == "Teuthis bahianus"
           and historical[k]["country"] == "Brasil"
           and gbif[k].get("scientificName", "").startswith("Teuthis bahianus ")}
    mismatched = (set(gbif) & set(known)) - common - old
    years = [int(direct_dwc[k]["year"]) for k in exact if direct_dwc[k]["year"].isdigit()]
    rows = [direct_csv[k] for k in exact]
    return {
        "direct_literal_br_lots": len(exact), "gbif_br_records": len(gbif),
        "exact_catalog_literal_country_agreement": len(common),
        "historical_name_catalog_correspondences_not_relabelled": len(old),
        "catalog_name_or_country_discrepancies": len(mismatched),
        "gbif_not_in_either_direct_export": len(set(gbif) - set(known)),
        "direct_literal_br_not_in_species_gbif_query": len(exact - set(gbif)),
        "direct_ethanol_positive_lots": sum(int(r["alc"]) > 0 for r in rows),
        "direct_ethanol_specimen_count_field_sum": sum(int(r["alc"]) for r in rows),
        "direct_skeleton_specimen_count_field_sum": sum(int(r["esq"]) for r in rows),
        "direct_year_present": len(years), "direct_year_range": [min(years), max(years)] if years else None,
        "direct_year_2024_or_later": sum(y >= 2024 for y in years),
        "direct_notes_with_photo_or_url_marker": sum(
            bool(re.search(r"foto|photograph|imagem|image|https?://", r["notes"]+" "+r["locality_notes"], re.I))
            for r in rows
        ),
        "gbif_records_with_media": sum(bool(r.get("media")) for r in gbif.values()),
        "eligible_new_photos": 0,
    }


def run(source):
    data = pinned_inputs(source)
    raw = table(data["mnrj-acanthurus.csv"])
    dwc = table(data["mnrj-acanthurus-dwc.csv"])
    hist = table(data["mnrj-teuthis-dwc.csv"])
    csv_index, dwc_index, hist_index = direct_index(raw, dwc, hist)
    results = {}
    for species in PLAN["gbif_query"]["taxon_keys"]:
        g = gbif_index(json.loads(data["mnrj-gbif-"+species+".json"]), species)
        results[species] = compare(csv_index, dwc_index, hist_index, g, species)
    dv = json.loads(data["ciufpb.json"])["data"]["latestVersion"]
    return {
        "schema": PLAN["schema"],
        "direct_acanthurus_rows": len(raw),
        "direct_acanthurus_species_literals": dict(Counter(r["species"] for r in raw)),
        "direct_acanthurus_country_totals": dict(Counter(r["country"] or "missing" for r in raw)),
        "direct_teuthis_rows": len(hist),
        "direct_teuthis_species_literals": dict(Counter(r["scientificName"] for r in hist)),
        "direct_dwc_has_media_column": any("media" in k.lower() for k in dwc[0]),
        "direct_csv_has_media_column": any("media" in k.lower() for k in raw[0]),
        "direct_media_rights_certified": False,
        "direct_dwc_and_csv_identifiers_names_country_agree": True,
        "per_target": results,
        "ciufpb_dataverse": {
            "version": f'{dv["versionNumber"]}.{dv["versionMinorNumber"]}',
            "release": dv["releaseTime"],
            "dataset_license": dv["license"]["name"],
            "file_count": len(dv["files"]),
            "file_extensions": dict(Counter(Path(f["dataFile"]["filename"]).suffix for f in dv["files"])),
            "pixels_downloaded": False,
        },
        "pilot_photos_admitted": 0, "biological_independence_certified": False,
        "training_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source), indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
