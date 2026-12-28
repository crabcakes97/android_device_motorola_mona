#!/usr/bin/env python3
"""Keep the existing hosted-runner Go memory limits visible to the pinned Soong subprocess."""
import argparse, hashlib
from pathlib import Path
def edit(p):
    data=p.read_bytes()
    expected=(Path(__file__).resolve().parent/'soong-ui.sha256').read_text().strip()
    if hashlib.sha256(data).hexdigest()!=expected:
        raise SystemExit("Pinned Soong UI source differs; refuse automatic memory passthrough edit.")
    src=data.decode('utf-8')
    anchor="invocationEnv := make(map[string]string)"
    if src.count(anchor)!=1:
        raise SystemExit("Soong invocation changed; review memory passthrough")
    patch='\n\tfor _, key := range []string{"GOGC", "GOMEMLIMIT", "GOMAXPROCS"} {\n\t\tif value := os.Getenv(key); value != "" {\n\t\t\tinvocationEnv[key] = value\n\t\t}\n\t}'
    p.write_text(src.replace(anchor,anchor+patch))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('soong_ui_go',type=Path)
    edit(parser.parse_args().soong_ui_go)
