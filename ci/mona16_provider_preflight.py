#!/usr/bin/env python3
"""Validate real Android 16 QA providers. Read-only; no device or recovery edits."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

LOCK = json.loads((Path(__file__).resolve().parent / "mona16-provider-lock.json").read_text())
R = LOCK["aosp_release_tag"]
REMOTE = LOCK["aosp_fetch"]
PROVIDERS = LOCK["projects"]
BP_LOCK = LOCK["required_blueprints"]

def require(condition, reason):
    if not condition:
        raise SystemExit(reason)

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

def provider_rows(manifest_path):
    root = ET.parse(manifest_path).getroot()
    require(root.tag == "manifest", "Not a repo manifest")
    default = root.find("default")
    remotes = {r.get("name"): r for r in root.findall("remote")}
    rows = {}
    for p in root.findall("project"):
        path = p.get("path", p.get("name"))
        if path in PROVIDERS:
            require(path not in rows, "Duplicate provider path: " + path)
            name = p.get("name")
            remote_name = p.get("remote") or (default.get("remote") if default is not None else None)
            remote = remotes.get(remote_name)
            require(remote is not None, "Unknown remote for " + path)
            revision = p.get("revision") or remote.get("revision") or (default.get("revision") if default is not None else None)
            fetch = (remote.get("fetch") or "").rstrip("/")
            expected = PROVIDERS[path]
            require(name == expected["name"], "Provider repository mismatch: " + path)
            require(fetch == REMOTE, "Provider remote mismatch: " + path)
            require(revision in (R, expected["commit"]), "Provider revision mismatch: " + path + ": " + str(revision))
            rows[path] = p
    return root, rows

def generate_overlay(base_manifest, output):
    """Emit only missing paths; fail rather than shadow a mismatched existing source."""
    manifest, have = provider_rows(base_manifest)
    remote_name = "mona-qa-aosp-r1"
    used = {r.get("name"): (r.get("fetch") or "").rstrip("/") for r in manifest.findall("remote")}
    require(remote_name not in used or used[remote_name] == REMOTE, "QA remote already exists with unexpected URL")
    overlay = ET.Element("manifest")
    missing = [p for p in PROVIDERS if p not in have]
    if missing and remote_name not in used:
        ET.SubElement(overlay, "remote", name=remote_name, fetch=REMOTE)
    for path in missing:
        p = PROVIDERS[path]
        ET.SubElement(overlay, "project", path=path, name=p["name"], remote=remote_name, revision=R, groups=p["groups"])
    ET.indent(overlay, space="  ")
    output.parent.mkdir(parents=True, exist_ok=True)
    require(not output.exists(), "Refusing to overwrite existing manifest overlay: " + str(output))
    ET.ElementTree(overlay).write(output, encoding="utf-8", xml_declaration=True)
    print(f"Provider overlay: already present {len(have)}, restored {len(missing)}. No source files modified.")

def verify_checkout(android, manifest_path):
    manifest_pin = git(android / ".repo/manifests", "rev-parse", "HEAD")
    require(manifest_pin == LOCK["twrp_manifest_commit"], "TWRP upstream manifest pin drifted; inspect before retry")
    _, rows = provider_rows(manifest_path)
    require(set(rows) == set(PROVIDERS), "Missing provider project(s): " + ", ".join(sorted(set(PROVIDERS)-set(rows))))
    for path, p in PROVIDERS.items():
        checkout = android / path
        require(checkout.is_dir(), "Provider checkout missing: " + path)
        actual = git(checkout, "rev-parse", "HEAD")
        require(actual == p["commit"], f"Tag pin mismatch: {path}: {actual}")
    for relative, evidence in BP_LOCK.items():
        source = android / relative
        require(source.is_file(), "Real Blueprint missing: " + relative)
        data = source.read_bytes()
        require(hashlib.sha256(data).hexdigest() == evidence["sha256"], "Blueprint bytes differ from tagged AOSP: " + relative)
        for module in evidence["modules"]:
            require(re.search(rb'(?m)^\s*name:\s*"' + re.escape(module.encode()) + rb'"\s*,', data), "Missing real module declaration: " + module)
    print(f"Verified {len(PROVIDERS)} AOSP project HEADs and {sum(len(v['modules']) for v in BP_LOCK.values())} real Blueprint modules. No compile or hardware verification yet.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    gen = subs.add_parser("generate")
    gen.add_argument("--base-manifest", type=Path, required=True)
    gen.add_argument("--output", type=Path, required=True)
    check = subs.add_parser("check")
    check.add_argument("--android-root", type=Path, required=True)
    check.add_argument("--effective-manifest", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "generate":
        generate_overlay(args.base_manifest, args.output)
    else:
        verify_checkout(args.android_root, args.effective_manifest)
