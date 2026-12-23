# Standalone roamd QA

This fork preserves upstream Ground-Zerro history and Apache-2.0 licensing. The `dev/standalone-roamd` branch is not an installable release.

## First fixes

- GH upstream #19: an IP-literal HTTPS endpoint must be registered with an IP SAN, not a DNS SAN. Existing installations are not forcibly re-enrolled. The confirmed working configuration on WBR3000UAX and RE3000 remains untouched.
- GH upstream #16: architecture storage was 24 bytes including the terminating NUL. The exact valid identifier `arm_cortex-a7_neon-vfpv4` contains 24 characters. Increase the buffer and reject truncation or invalid characters. Reject truncated feed URLs rather than attempting an unrelated path.
- OpenWrt 25.12.7 SDK for mediatek/filogic is the initial build target. Verify downloaded SDK SHA-256 against the official published manifest before unpacking and reject an architecture mismatch.

- Failed RPC setup: release any allocated HTTPS context and client, cancel any pending completion and reject allocation failure instead of silently sending an empty payload. Test injected failing stages on the host.
- Mesh instructions: remove the fixed white background and red foreground responsible for unreadable dark-theme enrollment text. Use inherited theme colors. Static UI verification only, until a browser test on supported LuCI themes.

- Package downloads now require a successfully loaded CA/pinned certificate, never follow HTTP downgrades, and reject incomplete/oversized responses. The service explicitly depends on the system CA bundle. The new release pipeline signs each APK and the APK index, verifies them before artifact upload, and requires trusted packages for node/self installation. The controller copies only the already-installed public fork key by SSH and verifies the SHA-256. Hardware validation and the published feed are still release gates.

## Tests

`python3 qa/test-regressions.py` compiles the actual extracted parsing/URL functions and tests all architecture identifiers from the upstream target tables. It also reproduces IP/DNS SAN validation using an ephemeral OpenSSL certificate. This is a host regression harness, not a replacement for full OpenWrt integration or hardware testing.

`python3 qa/test-rpc-ui.py` fault-injects the real RPC startup function and verifies the enrollment box uses theme-inherited colors.

`python3 qa/test-package-trust.py` covers missing and invalid trust anchors, safe HTTPS redirects, and sticky fetch errors.

`RELEASE=25.12.7 JOBS=3 ./build.sh aarch64_cortex-a53` builds the three packages using the official SDK. Do not install on production devices until package, migration, and rollback tests pass. No fork installation/automatic publication until own signing keys and independently verified feeds are prepared.
