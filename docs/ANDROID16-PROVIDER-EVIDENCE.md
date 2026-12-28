# Mona Android 16 TWRP — verified provider restoration QA (private)

**Source-only. Not a recovery image, not a release, not for flashing.** This package does not change any device-tree, recovery crypto, AVB, signing, haptics, kernel, or proprietary firmware settings. Keep the booted Android 12.1 fallback untouched. A new Android 16 QA branch must be explicitly chosen before using this in CI.

## Current remote status

On December 27, 2026, the GitHub branch `mona-fullscreen-haptics-qa` was absent in both the public branches API and the connected GitHub app. Prior failed run `52027940939` returned 404, and its previous head `36af06101fde0c9a1b8d0cdd1281bec9184dcdcd` was unavailable as a repository commit. The current repository Actions listing showed only completed 12.1 runs `52012433511` and `51948977549`, and the working 12.1 branch `mona-12.1-fullscreen-haptics-qa` remains at `c52a6c18bda51d760ab4ba60be26a5bb5efcb6f0`. This package deliberately does not recreate or push the absent branch.

## Exact cause and upstream evidence

The [TWRP-Test Android 16 manifest](https://github.com/TWRP-Test/platform_manifest_twrp_aosp/tree/814b553116ceedde197f70389cff9661d81d8337) default is `aosp` + `refs/tags/android-16.0.0_r1`. It includes `twrp-default.xml`, which in turn includes the [minimal-pruning file](https://github.com/TWRP-Test/platform_manifest_twrp_aosp/blob/814b553116ceedde197f70389cff9661d81d8337/remove-minimal.xml). The latter explicitly removes:

- `external/mesa3d`, line 238
- `external/pigweed`, line 274
- `frameworks/libs/native_bridge_support`, line 367

All three projects exist, with the same path and real repository name, in the [official AOSP release manifest](https://android.googlesource.com/platform/manifest/+/refs/tags/android-16.0.0_r1/default.xml). Exact tagged source Blueprint provider declarations were read, not synthesized:

| Required module (prior log summary) | Tagged source path |
|---|---|
| `pw_rpc_defaults` | [Pigweed pw_rpc/Android.bp line 111](https://android.googlesource.com/platform/external/pigweed/+/refs/tags/android-16.0.0_r1/pw_rpc/Android.bp#111) |
| `pw_rpc_generate_nanopb_proto` | [Pigweed pw_rpc/Android.bp line 230](https://android.googlesource.com/platform/external/pigweed/+/refs/tags/android-16.0.0_r1/pw_rpc/Android.bp#230) |
| `pw_rpc_generate_nanopb_rpc_header` | [Pigweed pw_rpc/Android.bp line 304](https://android.googlesource.com/platform/external/pigweed/+/refs/tags/android-16.0.0_r1/pw_rpc/Android.bp#304) |
| `pw_rpc_nanopb_defaults` | [Pigweed pw_rpc/nanopb/Android.bp line 69](https://android.googlesource.com/platform/external/pigweed/+/refs/tags/android-16.0.0_r1/pw_rpc/nanopb/Android.bp#69) |
| `pw_rpc_raw_defaults` | [Pigweed pw_rpc/raw/Android.bp line 62](https://android.googlesource.com/platform/external/pigweed/+/refs/tags/android-16.0.0_r1/pw_rpc/raw/Android.bp#62) |
| `mesa_platform_virtgpu_defaults` | [Mesa src/gfxstream/guest/platform/Android.bp line 88](https://android.googlesource.com/platform/external/mesa3d/+/refs/tags/android-16.0.0_r1/src/gfxstream/guest/platform/Android.bp#88) |
| `native_bridge_proxy_libc_defaults` | [Native bridge android_api/libc/Android.bp line 163](https://android.googlesource.com/platform/frameworks/libs/native_bridge_support/+/refs/tags/android-16.0.0_r1/android_api/libc/Android.bp#163) |

A targeted scan of the restored Mesa's real build definitions found two more direct dependency providers pruned by the same TWRP manifest. Restore these as part of the update rather than waiting for another avoidable missing-module failure:

- [Mesa llvmpipe library](https://android.googlesource.com/platform/external/mesa3d/+/refs/tags/android-16.0.0_r1/src/gallium/drivers/llvmpipe/Android.bp#107), auxiliary and lavapipe use `libLLVM16_swiftshader`, provided by [SwiftShader third_party/llvm-16.0/Android.bp#1542](https://android.googlesource.com/platform/external/swiftshader/+/refs/tags/android-16.0.0_r1/third_party/llvm-16.0/Android.bp#1542). `external/swiftshader` was removed at line 322.
- Mesa’s [Android guest build definition](https://android.googlesource.com/platform/external/mesa3d/+/refs/tags/android-16.0.0_r1/src/gfxstream/guest/android/Android.bp#64) references `minigbm_headers`; [minigbm Android.bp#114](https://android.googlesource.com/platform/external/minigbm/+/refs/tags/android-16.0.0_r1/Android.bp#114) provides it. `external/minigbm` was removed at line 240.

The provider lock records every underlying peeled commit from `git ls-remote` at the release tag and exact SHA-256 of each verified module definition. The 12 older restorations are retained; the complete manifest restores all 17 projects; the incremental one describes the 5 newly identified entries. Existing providers are not duplicated when using the generator.

Native bridge depends on real `libberberis_*` headers and Bionic private headers; `frameworks/libs/binary_translation` is still included in the pinned manifest. Pigweed's Fuchsia header modules are present within its own `third_party/Android.bp` and `external/nanopb-c` plus protobuf are not pruned. Mesa uses `libdrm` which is likewise not pruned. Host-only graph dependencies may still surface; the complete Android build graph is not claimed closed.

### CI integration after choosing an authorized Android 16 QA branch

Use the existing *source-only* Android 16 QA workflow and pinned TWRP manifest (not the known-booting 12.1 branch; don't alter crypto flags, signing or partition validation). Place `mona16_provider_preflight.py` and `mona16-provider-lock.json` together in a source-only CI tools directory; prefer generating the local manifest rather than blindly applying the static XML.

After the workflow's pinned `repo init` and other normal local-manifest setup, before `repo sync`, export its currently effective manifest:
```sh
repo manifest -o "$RUNNER_TEMP/mona16-base-manifest.xml"
python3 "$GITHUB_WORKSPACE/mona-device/ci/mona16_provider_preflight.py" generate \
    --base-manifest "$RUNNER_TEMP/mona16-base-manifest.xml" \
    --output .repo/local_manifests/90-mona-android16-providers.xml
# Use the existing source sync procedure next; do not remove branch/authentication checks.
```

After source sync and before Soong (from the Android source root):
```sh
repo manifest -r -o "$RUNNER_TEMP/mona16-resolved-manifest.xml"
python3 "$GITHUB_WORKSPACE/mona-device/ci/mona16_provider_preflight.py" check \
    --android-root "$PWD" \
    --effective-manifest "$RUNNER_TEMP/mona16-resolved-manifest.xml"
```

The verifier refuses a mismatched manifest pin, repo/remote/revision, source checkout commit, or Blueprint SHA; no missing defaults are faked. If pins drift, examine the source and regenerate evidence rather than disabling the guard. The normal Android 16 build must then select the source-configured BP2A lunch variant and complete Soong and recoveryimage with existing validated boot format. Preserve all normal authenticated data-decryption and verified-boot protections. Build success, QEMU and physical behavior remain separately unverified. Do not flash anything based on this package.

## Checks actually performed

- Live public GitHub branch/Actions discovery, prior branch absence.
- Manifest branch resolved to exact commit; all three downloaded TWRP manifest files byte-identical to their commit-pinned copies.
- All 17 named projects verified present in official AOSP manifest, removed by TWRP's minimal-pruning overlay, and resolved to real source commits at the exact tag.
- Nine named real module declarations verified and SHA-256 locked. No substitute libraries.
- 126 of 128 Blueprint files in three restored projects were inspected as source; two unrelated Native Bridge BP fetches throttled (429). Whole dependency closure and Soong compile not proved.
- 4/4 generator fixture checks passed (empty provider baseline, previous 12 providers, complete overlay, wrong release pin rejected). Checked actual upstream flattened TWRP fixture as well.

No public branch changes, image creation, flashing, or runtime crypto changes were made.
