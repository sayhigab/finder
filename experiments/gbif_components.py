"""Reproduce joint split component diagnostics from the pinned GBIF archive."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

from finder_audit.camtrap_dp import audit_camtrap_dp
from gbif_camtrap_preflight import ARCHIVE_SHA, assignment, materialize


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def independent_check(deployments, media, plan=None):
    """Independent graph traversal with typed identity vertices."""
    graph = defaultdict(set)
    for row in deployments:
        vertex = ("deployment", row["deploymentID"])
        graph[vertex]
        for field in ("locationID", "cameraID"):
            if row[field]:
                identity = (field, row[field])
                graph[vertex].add(identity)
                graph[identity].add(vertex)
    seen = set()
    groups = []
    for vertex in graph:
        if vertex in seen:
            continue
        stack = [vertex]
        seen.add(vertex)
        group = set()
        while stack:
            key = stack.pop()
            if key[0] == "deployment":
                group.add(key[1])
            for neighbor in graph[key] - seen:
                seen.add(neighbor)
                stack.append(neighbor)
        groups.append(group)

    by_deployment = Counter(row["deploymentID"] for row in media)
    by_image = Counter(row["deploymentID"] for row in media
                       if row["fileMediatype"].startswith("image/"))
    missing = {row["deploymentID"] for row in deployments
               if not row["locationID"] or not row["cameraID"]}

    def support(group, index):
        return sum(index[k] for k in group)

    media_sizes = [support(g, by_deployment) for g in groups]
    image_sizes = [support(g, by_image) for g in groups]
    incomplete = [g for g in groups if g & missing]
    summary = {
        "link_fields": ["locationID", "cameraID"],
        "component_count": len(groups),
        "components_with_media": sum(n > 0 for n in media_sizes),
        "components_with_images": sum(n > 0 for n in image_sizes),
        "largest_component_deployments": max(map(len, groups), default=0),
        "largest_component_media": max(media_sizes, default=0),
        "largest_component_images": max(image_sizes, default=0),
        "largest_component_media_fraction": max(media_sizes)/sum(media_sizes) if sum(media_sizes) else None,
        "largest_component_image_fraction": max(image_sizes)/sum(image_sizes) if sum(image_sizes) else None,
        "deployments_missing_location_or_device_id": len(missing),
        "components_with_incomplete_identity": len(incomplete),
        "media_in_components_with_incomplete_identity": sum(support(g, by_deployment) for g in incomplete),
        "images_in_components_with_incomplete_identity": sum(support(g, by_image) for g in incomplete),
        "split_plan": None,
    }
    if plan is not None:
        split = {row["deploymentID"]: row["split"] for row in plan}
        crossing = [g for g in groups if len({split[k] for k in g}) > 1]
        summary["split_plan"] = {
            "cross_split_components": len(crossing),
            "deployments_in_cross_split_components": sum(map(len, crossing)),
            "media_in_cross_split_components": sum(support(g, by_deployment) for g in crossing),
            "images_in_cross_split_components": sum(support(g, by_image) for g in crossing),
        }
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--work", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    package = materialize(args.archive, args.work)
    deployments = read(args.work/"deployments.csv")
    media = read(args.work/"media.csv")
    report = audit_camtrap_dp(package)
    observed = report["location_device_components"]
    if observed != independent_check(deployments, media):
        raise ValueError("Component summary differs from independent graph traversal")
    result = {"archive_sha256": ARCHIVE_SHA,
              "scope": "same_publisher_metadata_followup_not_independent_dataset",
              "source_sha256": report["source_sha256"], "components": observed,
              "independent_algorithm_agreement": True}
    for kind in ("deployment", "location"):
        path = args.work/f"{kind}-split-private.csv"
        assignment(deployments, kind, path)
        report = audit_camtrap_dp(package, path)
        observed = report["location_device_components"]
        if observed != independent_check(deployments, media, read(path)):
            raise ValueError("Split summary differs from independent graph traversal")
        result[kind+"_assignment"] = {
            "plan_sha256": report["source_sha256"]["splits"],
            "component_overlap": observed["split_plan"],
        }
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
