"""Offline look-up of previously mentioned fish research sources.

Source-level review leads only: a mention is not a completed audit, and a
matching DOI/page is not a photo match, a licence or an independent group.
Do not use this tool to collect images or to resolve access restrictions.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit, urlunsplit


DOI = re.compile(r"(?<![A-Za-z0-9])10\.[0-9]{4,9}/[-._;()/+:A-Z0-9]+", re.I | re.ASCII)
URL = re.compile(r"https?://[^\s<>\"'`]+", re.I)
URL_START = re.compile(r"https?://", re.I)
PATTERNS = ("ACANTHURUS*.md", "NASO*.md", "BR_COASTAL*.md", "SOURCE_PHOTO*.md",
            "reports/SUP-ACANTHURUS*.md", "reports/SUP-NASO*.md",
            "reviews/SUP-ACANTHURUS*.md", "reviews/SUP-NASO*.md")


def trim_markup(s):
    # Typical prose/Markdown closing punctuation, preserving balanced DOI
    # parentheses and all URL path/query values otherwise.
    s = s.rstrip(".,;")
    while s.endswith(")") and s.count(")") > s.count("("):
        s = s[:-1].rstrip(".,;")
    while s.endswith("]") and s.count("]") > s.count("["):
        s = s[:-1].rstrip(".,;")
    return s


def doi_key(value):
    value = trim_markup(value)
    return value.lower() if DOI.fullmatch(value) else None


def normalized_url(value):
    """Ignore only fragment, which is a locator inside the same document."""
    try:
        u = urlsplit(trim_markup(value))
        if (u.scheme.lower() not in ("http", "https") or not u.hostname
                or u.username is not None or u.password is not None
                or u.port is not None):
            return None
        return urlunsplit((u.scheme.lower(), u.hostname.lower(), u.path or "/",
                           u.query, ""))
    except ValueError:
        return None


def keys_from_url(value):
    url = normalized_url(value)
    if url is None:
        return set()
    keys = {("url", url)}
    u = urlsplit(url)
    if u.hostname in ("doi.org", "dx.doi.org") and not u.query:
        try:
            candidate = unquote(u.path[1:], errors="strict")
        except UnicodeError:
            return keys
        if doi := doi_key(candidate):
            keys.add(("doi", doi))
    return keys


def source_tokens(line):
    """Yield URL tokens and intervening prose without swallowing Markdown labels.

    A destination preceded by ]( ends at its first unbalanced closing
    parenthesis; balanced parentheses within the destination are retained.
    A bare URL is unchanged, including a valid path/query colon. Never strip
    a generic colon or remove the URL's query to make two sources match.
    """
    cursor = 0
    for start in URL_START.finditer(line):
        if start.start() < cursor:
            continue
        match = URL.match(line, start.start())
        if match is None:
            continue
        end = match.end()
        if line[max(0, start.start()-2):start.start()] == "](":
            depth = 0
            for i in range(start.end(), end):
                if line[i] == "(":
                    depth += 1
                elif line[i] == ")":
                    if depth == 0:
                        end = i
                        break
                    depth -= 1
        yield False, line[cursor:start.start()]
        yield True, line[start.start():end]
        cursor = end
    yield False, line[cursor:]


def source_keys(line):
    keys = set()
    # URLs and standalone DOI mentions both contribute. Process DOI tokens
    # only inside the extracted URL or separate prose, so the Markdown
    # delimiter and following punctuation never become part of a DOI.
    for is_url, token in source_tokens(line):
        if is_url:
            keys.update(keys_from_url(token))
            normalized = normalized_url(token)
            if normalized and urlsplit(normalized).hostname in ("doi.org", "dx.doi.org"):
                # Resolver URLs already use the full decoded DOI path above.
                # Raw regex scanning can incorrectly index a prefix before a
                # percent-encoded parentheses or append a query parameter.
                continue
        for m in DOI.finditer(token):
            if key := doi_key(m.group()):
                keys.add(("doi", key))
    return keys


def query_keys(query):
    q = query.strip()
    if q.lower().startswith(("https://", "http://")):
        keys = keys_from_url(q)
        if not keys:
            raise ValueError("Invalid source URL")
        # For DOI resolver URLs, only the entire DOI is the DOI lookup.
        return keys
    if q.lower().startswith("doi:"):
        q = q[4:].strip()
    if key := doi_key(q):
        return {("doi", key)}
    raise ValueError("Provide an exact DOI or a source URL")


def documents(root):
    if not root.is_dir():
        raise ValueError("Missing public documentation directory")
    files = sorted({p for pattern in PATTERNS for p in root.glob(pattern)
                    if p.is_file() and not p.is_symlink()})
    if not files:
        raise ValueError("No pilot research documents found")
    return files


def private_counts(wanted, private_root, registry, registry_sha256):
    # Lazy import preserves the dependency-free public lookup. Reuse the
    # private manifest's guarded root, bounded parser and independent pin;
    # never inspect the photo files or use the manifest audit/annotations.
    try:
        from finder_audit.naso_field_views import _root_fd
        from finder_audit.source_photo_registry import read_input, REGISTRY
        with _root_fd(private_root) as fd:
            rows = read_input(fd, registry, registry_sha256, REGISTRY)["rows"]
        counts = [0] * len(wanted)
        for row in rows:
            keys = set()
            for value in (row["source_page"], row["document_url"],
                          row["asset_url"], row["taxon"]["reference"]):
                if value is not None:
                    keys.update(source_keys(value))
            for i, query in enumerate(wanted):
                counts[i] += bool(keys & query)
        return counts
    except Exception:
        # A parser/OS error may contain private values or paths. Never expose
        # the original exception or traceback, including on pin failure.
        raise ValueError("Private manifest lookup failed (check dependencies, root, schema and SHA-256 pin)") from None


def lookup(root, queries, *, private_root=None, registry=None, registry_sha256=None):
    if not 1 <= len(queries) <= 100:
        raise ValueError("Expected 1–100 source queries")
    wanted = [query_keys(q) for q in queries]
    supplied = tuple(value is not None for value in (private_root, registry, registry_sha256))
    if any(supplied) and not all(supplied):
        raise ValueError("Private lookup requires all three private manifest flags")
    private = private_counts(wanted, private_root, registry, registry_sha256) if all(supplied) else None
    index, literal = defaultdict(set), defaultdict(set)
    files = documents(root)
    for path in files:
        label = path.relative_to(root).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            location = (label, number)
            for key in source_keys(line):
                index[key].add(location)
            for i, q in enumerate(queries):
                if q in line:
                    literal[i].add(location)
    results = []
    for i, (query, keys) in enumerate(zip(queries, wanted)):
        locations = set().union(*(index.get(k, set()) for k in keys))
        results.append({"query":query, "literal_mentions":sorted(literal[i]),
                        "normalized_source_mentions":sorted(locations),
                        "review_lead":bool(locations) or (private is not None and private[i] > 0)})
        if private is not None:
            results[-1].update(private_registry_records=private[i],
                               private_registry_review_lead=private[i] > 0)
    return {"schema":"finder-fish-research-source-lookup-v2",
            "documents_scanned":len(files), "unique_source_keys":len(index),
            "source_review_lead_only":True, "source_accessed":False,
            "media_identity_certified":False, "licence_certified":False,
            "independent_group_certified":False, "results":results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs-root", type=Path, required=True)
    parser.add_argument("--query", action="append", required=True)
    parser.add_argument("--private-root", type=Path)
    parser.add_argument("--registry")
    parser.add_argument("--registry-sha256")
    args = parser.parse_args(argv)
    try:
        result = lookup(args.docs_root, args.query, private_root=args.private_root,
                        registry=args.registry, registry_sha256=args.registry_sha256)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
