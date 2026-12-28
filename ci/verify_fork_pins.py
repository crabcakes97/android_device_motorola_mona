#!/usr/bin/env python3
"""Read-only verification of the exact upstream fork and exceptional tag revisions."""
import json, subprocess, argparse
from pathlib import Path
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("android_root",type=Path)
    args=parser.parse_args()
    lock=json.loads((Path(__file__).resolve().parent/"twrp-fork-lock.json").read_text())
    for path,entry in lock.items():
        actual=subprocess.check_output(["git","-C",str(args.android_root/path),"rev-parse","HEAD"],text=True).strip()
        if actual!=entry["commit"]:
            raise SystemExit(f"Fork checkout pin mismatch for {path}: {actual}")
    print(f"Verified {len(lock)} exact non-default fork/tag source commits.")
if __name__=="__main__":main()
