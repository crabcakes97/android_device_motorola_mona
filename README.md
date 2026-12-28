# CRONCH Labs Mona Android 16 TWRP — isolated source-only QA

Experimental classic TWRP-Test Android 16 build for the Motorola Moto G Stylus 5G 2025 (Mona, XT2517-1). **Not a release or approved hardware image. Do not flash.** The tested Android 12.1 branches are independent and must remain unchanged.

## Verified provenance and scope

- Original Sammyz public device-tree reference: commit `c2413847398cbc34bcbdcd09213603bbe1b67e54` on the current fork's Android 12.1 base, preserving its full Git history.
- Recovered CRONCH native-Android-16 source precursor: repository backup branch `mona-twrp-qa` commit `964c12616729591f0ede9db15f0d52a1294a5bde`. This is the dated pre-haptics native-16 source backup, **not** the missing final historical CI run commit. The prior public native-16 QA run #52027940939 at `36af06101fde0c9a1b8d0cdd1281bec9184dcdcd` was reverified. A new isolated QA branch is proposed; no remote refs are modified.
- Pinned TWRP-Test manifest: `814b553116ceedde197f70389cff9661d81d8337` on `twrp-16.0`. Default AOSP source: `android-16.0.0_r1`. Pinned classic pre-GUI2 recovery: `0315dbb53c47a0532546b7056f6af71b4dc0ddab`. Other TWRP/Lineage fork HEADs are captured in `ci/twrp-fork-lock.json`, not floating during the build.
- Provider repair: `ci/mona16-provider-lock.json` records the real matching AOSP commits and exact Blueprint bytes for the previously missing Pigweed, Mesa, and Native Bridge defaults, eleven additional real transitive provider projects (SwiftShader, minigbm, crosvm, libepoxy, virglrenderer, Wayland, Wayland protocols, Vulkan headers, Emboss, virtio-media, and v4l2r), and the earlier 12 source restores. The generator restores only missing providers; it refuses mismatched revisions. No fake module, no security bypass.
- Source tree works with stock product shipping API **35**, dedicated kernel-less recovery header v4, maximum image size 128 MiB. The stock kernel, boot and vendor_boot are not replaced.
- Keep the recovered native Android 16 boot-only validation gate: no userdata/metadata mounting and no claimed decryption. The 12.1 build that boots had signal-6 data decryption failure; resolving authenticated native decryption requires matching stock service integration and device logs, not force-encryption bypass.
- Full-screen offsets zero, haptics remain disabled. The known local touch-input manifest and verifier are retained, but **no proprietary input files** are included or redistributed in source-only CI. Physical touch and vibration are not claimed.

## QA flow

The only automatic workflow trigger is an explicitly created and authorized `mona-android16-provider-qa` branch; default variant **eng**. The product exposes all three lunch targets:

- `twrp_mona-bp2a-eng`
- `twrp_mona-bp2a-userdebug`
- `twrp_mona-bp2a-user`

Workflow_dispatch exposes the three choices where the workflow is registered by GitHub; a branch-only workflow that does not exist on the default branch may not be available for manual dispatch. A push to this uniquely scoped QA branch can start eng without editing the default/12.1 branches. No public release step, no repository write credentials in the runner.

The workflow verifies the source-only tree before platform sync, exact manifest/project pins and genuine module definitions after sync, and existing stock verified-boot and authenticated protection guards before compiling. It runs the selected lunch, strict Soong dependencies, bounded Go memory, a manifest-wide prune/namespace inventory, an explicit `m nothing` dependency graph preflight, and then `mka recoveryimage -j2`. Neither static inventory nor provider pin checks establish full graph closure. Successful compilation and header/size/checksum validation are separate from QEMU or phone boot tests. Failed builds upload bounded diagnostics only, never a recovery image. No custom/OEM signing claim; normal upstream Android/TWRP build signing paths remain in effect.

## Credits

Original Mona recovery source: [Sammyz](https://github.com/sammyz/android_device_motorola_mona) and SavedByLight; credits also retained for AOSP, TeamWin, SebaUbuntu, Qualcomm/Linux Foundation and upstream contributors. This source-only adaptation preserves original source notices and the separate boot-control notice. All private stock firmware blobs, vendor services, credentials, and historical Android 12.1-specific patches are excluded from this active Android 16 QA source snapshot. No existing working branch or upstream history is removed.
