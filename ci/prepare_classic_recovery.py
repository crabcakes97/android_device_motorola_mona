#!/usr/bin/env python3
"""Apply narrow audited guards and DRM cleanup to the pinned classic TWRP source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PIN = "0315dbb53c47a0532546b7056f6af71b4dc0ddab"

def require(condition, reason):
    if not condition:
        raise SystemExit(reason)

def patch_source(root):
    expected = json.loads((Path(__file__).resolve().parent / "classic-source-lock.json").read_text())
    pending = {}
    # Validate all original pinned file bytes before modifying anything.
    for name, sha in expected.items():
        p = root / name
        require(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == sha,
                "Classic source changed: " + str(p))
        pending[name] = p.read_text()
    def patch(name, expr, replacement):
        edited, count = re.subn(expr, lambda _: replacement, pending[name], flags=re.MULTILINE|re.DOTALL)
        require(count == 1, f"Unexpected patch anchor count for {name}: {count}")
        pending[name] = edited
    # Retain normal stock verified boot. Do not expose TWRP's disable-AVB action.
    patch('partitionmanager.cpp', r'^static bool DoDisableAvb2\(.*?^bool TWPartitionManager::DisableAvb2\(const bool display_info\) \{.*?^\}', 'bool TWPartitionManager::DisableAvb2(const bool /*display_info*/) { return false; }')
    patch('gui/action.cpp', r'^[ \t]*ADD_ACTION\(disableAVB2\);\n', '')
    # Prevent changing real stock build/security properties.
    patch('twrp.cpp', r'^#if defined\(TW_INCLUDE_LIBRESETPROP\)\n.*?^#endif // defined\(TW_INCLUDE_LIBRESETPROP\)\n', '// Keep stock build dates and properties unchanged in QA.\n')
    # Refuse repack operations that change verity or force-encryption.
    patch('twrpRepacker.cpp', r'^[ \t]*if \(Repack_Options.Disable_Verity\)\n[^\n]*\n[ \t]*if \(Repack_Options.Disable_Force_Encrypt\)\n[^\n]*\n', '\tif (Repack_Options.Disable_Verity || Repack_Options.Disable_Force_Encrypt) {\n\t\tLOGERR("Refusing security-changing repack options\\n");\n\t\treturn false;\n\t}\n')
    # Correct the actual allocation / cleanup bug in the previously pinned classic renderer.
    gfx = 'twrpminui/graphics_drm.cpp'
    a = '    uint32_t handles[4], pitches[4], offsets[4];'
    require(pending[gfx].count(a)==1, "Unexpected DRM array anchor")
    pending[gfx] = pending[gfx].replace(a, '    uint32_t handles[4] = {}, pitches[4] = {}, offsets[4] = {};')
    a = '    drm_destroy_surface(drm_surfaces[0]);\n    drm_destroy_surface(drm_surfaces[1]);\n    drmModeFreeResources(res);\n    close(drm_fd);\n    return nullptr;'
    b = '    drm_destroy_surface(drm_surfaces[0]);\n    drm_destroy_surface(drm_surfaces[1]);\n    drm_surfaces[0] = nullptr;\n    drm_surfaces[1] = nullptr;\n    drmModeFreeCrtc(main_monitor_crtc);\n    main_monitor_crtc = nullptr;\n    drmModeFreeConnector(main_monitor_connector);\n    main_monitor_connector = nullptr;\n    close(drm_fd);\n    drm_fd = -1;\n    return nullptr;'
    require(pending[gfx].count(a)==1, "Unexpected DRM cleanup anchor")
    pending[gfx] = pending[gfx].replace(a,b)
    require('gui_start();' in pending['twrp.cpp'], "Classic GUI entry missing")
    require('ADD_ACTION(disableAVB2)' not in pending['gui/action.cpp'], "AVB2 action still exposed")
    for name,data in pending.items():
        (root/name).write_text(data)
    # Port the previously hardware-tested 12.1 Mona force feedback implementation.
    ff_path = root / "twrpminui/force_feedback.cpp"
    require(hashlib.sha256(ff_path.read_bytes()).hexdigest() == "3c0057c512bccd6689d0f0fb11a8d2c233d28973279845607f518efee6276006", "Mona FF preimage changed")
    ff_path.write_text((Path(__file__).resolve().parent / "mona-force-feedback.cpp").read_text())
    print("Mona FF_CONSTANT: exact Qualcomm device, bounded pulse, retained effect.")
    print("Pinned classic source: authentication/verified-boot guards and DRM cleanup applied.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recovery_root',type=Path)
    args=parser.parse_args()
    actual=subprocess.check_output(['git','-C',str(args.recovery_root),'rev-parse','HEAD'],text=True).strip()
    require(actual==PIN, "Classic recovery revision differs from lock")
    require(subprocess.check_output(['git','-C',str(args.recovery_root),'status','--porcelain'],text=True).strip()=='',
            "Recovery source already locally modified; refusing to rewrite.")
    patch_source(args.recovery_root)
if __name__ == '__main__':
    main()
