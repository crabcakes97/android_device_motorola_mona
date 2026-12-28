#!/usr/bin/env python3
"""Validate a built, dedicated kernel-less Mona recovery image; no writes or signing."""
import argparse, hashlib, struct
from pathlib import Path
def validate(path):
    size=path.stat().st_size
    with path.open('rb') as f:
        header=f.read(4096)
    if len(header)!=4096 or header[:8]!=b'ANDROID!':
        raise ValueError('Missing Android boot header')
    kernel,ramdisk,_,header_size=struct.unpack_from('<4I',header,8)
    version,=struct.unpack_from('<I',header,40)
    if kernel!=0 or version!=4 or header_size!=1584:
        raise ValueError(f'Unexpected kernel/header format: {kernel}/{version}/{header_size}')
    if ramdisk<=0 or 4096+ramdisk>size or size>128*1024*1024:
        raise ValueError(f'Invalid or oversized 128 MiB recovery ramdisk/image: {ramdisk}/{size}')
    return size,ramdisk
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    image=p.parse_args().image
    size,ramdisk=validate(image)
    with image.open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    print(f'PASS header v4; kernel-less; size {size}; ramdisk {ramdisk}; SHA-256 {sha}')
