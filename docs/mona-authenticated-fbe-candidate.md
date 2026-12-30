# Mona Android 16 authenticated FBE and haptics candidate

Base: experimental #47 (inherits #46, which Kyle physically confirmed boots with touch and CPU temperature). Retains normal module loading and existing verified-boot guards.

- Enable native TWRP FBE and metadata decryption compilation and restore the two Mona 12.1 reference fstab entries, without the formattable fs_mgr flag.
- Enable haptics and port our 12.1 force-feedback approach to the pinned Android 16 helper: exact qcom-hv-haptics device, FF_CONSTANT, bounded pulse, retained file descriptor and effect, no forced module loading.
- No Android 15 crypto binaries, property spoofing, credential bypass, AVB disabling, data formatting, fake providers or kernel ABI overrides.
- The previous FBE layout is a candidate, not a verified match to the exact Android 16 firmware. Native KeyMint/Gatekeeper and vendor compatibility must be confirmed before any userdata test. This is experimental CI/source QA; a successful compile does not demonstrate decryption, battery, or haptics on hardware. Stop on authentication or metadata errors; do not format data.
