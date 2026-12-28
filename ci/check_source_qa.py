#!/usr/bin/env python3
"""Fail closed if a source-only QA tree is altered to contain blobs or change security assumptions."""
import argparse
from pathlib import Path
import re
import subprocess
def require(ok,msg):
    if not ok: raise SystemExit(msg)
def check(root):
    board=(root/'BoardConfig.mk').read_text()
    product=(root/'device.mk').read_text()
    values={
        'BOARD_AVB_ENABLE':'true','BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE':'true',
        'BOARD_BOOTIMG_HEADER_VERSION':'4','BOARD_RECOVERYIMAGE_PARTITION_SIZE':'134217728',
        'TW_INCLUDE_CRYPTO':'false','TW_INCLUDE_CRYPTO_FBE':'false','TW_INCLUDE_FBE_METADATA_DECRYPT':'false',
        'TW_NO_HAPTICS':'true','TW_Y_OFFSET':'0','TW_H_OFFSET':'0'
    }
    for k,v in values.items():
        require(re.search(r'(?m)^'+re.escape(k)+r'\s*:=\s*'+re.escape(v)+r'\s*$',board),f'Unexpected source-only board value {k}')
    require(re.search(r'(?m)^PRODUCT_SHIPPING_API_LEVEL\s*:=\s*35\s*$',product),'Shipping API is not 35')
    choices=(root/'AndroidProducts.mk').read_text()
    for choice in ('eng','userdebug','user'):
        require('twrp_mona-bp2a-'+choice in choices, 'Missing BP2A variant '+choice)
    for file in ('recovery.fstab','twrp.fstab','recovery/root/system/etc/twrp.fstab'):
        contents=(root/file).read_text()
        rows=[l for l in contents.splitlines() if l.strip() and not l.lstrip().startswith('#')]
        require(not any(re.search(r'(?<!\S)/(?:data|metadata)(?=\s|$)',l) for l in rows),'Boot-only QA must not mount userdata or metadata: '+file)
    for p in (root/'recovery/root').rglob('*'):
        require(not p.is_symlink(),f'Unexpected prebuilt symlink {p}')
        if p.is_file():
            data=p.read_bytes()
            require(b'\x00' not in data and not data.startswith(b'\x7fELF'), f'Binary content in source-only recovery tree: {p}')
    files=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).split(b'\0')
    for path in files:
        if not path:continue
        s=path.decode()
        require(not s.endswith(('.ko','.so','.img','.bin','.mbn','.pem','.pk8','.zip')),f'Blob or credential file tracked in QA: {s}')
    print('PASS: source-only stock-compatible layout; no blobs, userdata mounting or changed crypto/AVB gates.')
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    check(args.parse_args().root)
