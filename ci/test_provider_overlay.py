#!/usr/bin/env python3
"""Unit-style fixture tests, no real checkout / network / device required."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
LOCK=json.loads((HERE/"mona16-provider-lock.json").read_text())
PROVIDERS=LOCK["projects"]
NEW=set(LOCK["latest_three"]+LOCK["proven_transitive"])

def fixture(directory, name, existing, drift=""):
    root=ET.Element("manifest")
    ET.SubElement(root,"remote",name="aosp",fetch=LOCK["aosp_fetch"])
    ET.SubElement(root,"default",remote="aosp",revision=LOCK["aosp_release_tag"])
    for path in sorted(existing):
        e=ET.SubElement(root,"project",path=path,name=PROVIDERS[path]["name"])
        if path==drift:e.set("revision","refs/tags/android-14.0.0_r1")
    f=directory/(name+".xml")
    ET.ElementTree(root).write(f,encoding="utf-8",xml_declaration=True)
    return f
def test(directory, name, existing, expected, drift=""):
    f=fixture(directory,name,existing,drift)
    o=directory/(name+"-overlay.xml")
    r=subprocess.run([sys.executable,str(HERE/"mona16_provider_preflight.py"),"generate","--base-manifest",str(f),"--output",str(o)],capture_output=True,text=True)
    if drift:
        assert r.returncode != 0 and not o.exists() and "Provider revision mismatch" in r.stderr
    else:
        assert r.returncode==0, r.stderr
        overlay=ET.parse(o).getroot()
        assert {e.get("path") for e in overlay.findall("project")} == expected
    print("PASS",name)
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    test(d,"minimal",set(),set(PROVIDERS))
    test(d,"prior12",set(PROVIDERS)-NEW, NEW)
    test(d,"all-present",set(PROVIDERS),set())
    test(d,"revision-drift",set(PROVIDERS)-NEW,set(),"system/bpf")
print("4/4 source-only overlay fixture checks passed; no full Soong or recoveryimage build.")
