# AltStore -29004 test build — 2026-12-26

**Current candidate:** see [AUTH-PR-REVIEW.md](AUTH-PR-REVIEW.md). Earlier IPAs described here are known to lack OpenSSL and terminate at launch; use the LaunchFixed IPA documented in that review. The first live attempt progressed past -29004 but failed with HTTP 503 after code entry. A later build adds PR #1894 and the Mac OS-profile adaptation from the updated #1864 discussion. The artifacts below describe the initial build.

## Source and fork synchronization

- Official AltStore `classic`: `96adc5d8`.
- `eutudb23/AltStore:classic` was fast-forwarded by 78 commits and now matches official `classic`.
- The previous local checkout was 2 commits behind official `classic`. Its state is retained as `backup/before-pr1920-20261226`; the previous working branch and earlier backups remain available.
- Official AltSign `notarized`: `c1619b5`. `eutudb23/AltSign:notarized` was fast-forwarded by 21 commits to match it.
- Other top-level submodule revisions match those pinned by official AltStore `classic`; they were not advanced independently.
- The existing uncommitted `.gitignore` edit is preserved.

## Test branch changes

Branch: `fix/apple-29004-pr1920`.

1. PR [#1920](https://github.com/altstoreio/AltStore/pull/1920), original commit `5a7d2fac`, applied as `a9191e7a`. This changes **iPhone AltStore with Remote AltServer enabled**, replacing rejected anisette identities up to 10 times. It does not retry `-29003` or failures after requesting a verification code. The PR remains open; it is not an official released fix.
2. AltSign updated to current official `notarized`, including its newer SMS 2FA, default User-Agent, and repeated verification-prompt fixes.
3. Separate Mac AltServer installation adaptation: `011cb770`. On macOS 27+, `Apple.APIError -29004` before a verification prompt clears only the matching rejected remote identity and fetches another, with 10 replacements maximum. The final rejected identity is also cleared on exhaustion. Other failures propagate immediately.
4. Current-Xcode build compatibility: `39609fce`. AltSign `build/xcode27-openssl-linking` commit `64c3b6e` declares OpenSSL dependencies for `ldid` and `CAltSign`. The main project delegates OpenSSL processing/embedding to SwiftPM and removes unused dynamic AltSign product declarations from AltServer and AltJIT, which already use the static product. The official fork branches remain exact upstream copies.

The screenshot reports **-29004**, not -29003. PR #1920 explicitly excludes Mac AltServer sign-in; the separate adaptation is needed to exercise its recovery approach on the reported Mac installation path. Related Mac reports: [#1916](https://github.com/altstoreio/AltStore/issues/1916), [#1919](https://github.com/altstoreio/AltStore/issues/1919). The installed server's preferred anisette URL was `https://ani2.stikstore.app`; it was not manually changed or reset.

## Validation performed

- Release build of iPhone AltStore: **passed**, for generic physical iOS devices, signing disabled.
- Universal Release build of Mac AltServer: **passed**, signing disabled during compilation.
- Packaged Mac test app: ad hoc signed; `codesign --verify --deep --strict` passed. Launched successfully from its test artifact path, replacing the running process from `/Applications/AltServer.app`. The installed app bundle was not overwritten.
- Nine isolated Swift checks: **passed**. The production Mac authentication method and identity-discard method were extracted, with Apple API, Keychain storage, provisioning, and verification UI mocked. Checks covered accepted identity reuse, successful replacement, 10-replacement exhaustion and final invalidation, no retry after verification request, no retry for -29003, no retry for another error domain, propagation of provisioning failure, preservation of a newer cached identity, and malformed identity data.
- IPA ZIP integrity: checked with `unzip -t`.
- `git diff --check`: passed.
- **Apple account sign-in, device installation and iPhone refresh remain unverified.** Neither build success nor the mocked checks establishes Apple's acceptance of a newly provisioned identity.

Build-only settings: iOS deployment target 17.4 and macOS deployment target 13.0, because the current Xcode 27.3 SDK rejects some older dependency targets. The bundled iOS arm64 libcurl archive was temporarily repacked with current object alignment to satisfy the linker, then the original tracked universal archive was restored byte for byte. Static analysis was disabled for the final builds; no clean analyzer result is claimed. Xcode also reports mismatched installed CoreDevice/CoreSimulator components; simulator/device-debugger support was not validated.

SwiftPM dependency declarations were checked against [current SwiftPM documentation](https://github.com/swiftlang/swift-package-manager/blob/main/Sources/PackageManagerDocs/Documentation.docc/Dependencies/AddingDependencies.md) using Context7.

## Artifacts and testing

Generated output is under ignored, disposable `Build-fork-pr1920/`:

- `Artifacts/AltServer-PR1920.app`: runnable Mac test server.
- `Artifacts/AltStore-PR1920-unsigned.ipa`: iPhone test app; requires signing/sideloading with AltServer.
- `Validation/`: final build logs, test harness, and `build.py` for reproducing iOS/macOS builds with the local compatibility overrides.

The official source currently retains version labels AltServer 1.8.2 / AltStore 2.3.1 even though the installed distributed AltServer was 1.8.7 (106). Identify this test build by its artifact path and branch, rather than those labels. Installing an offered official update replaces this patch.

To test the Mac fix, retry the same Install AltStore action from the running test server and complete Apple authentication. To install the patched iPhone app as well, hold Option while clicking AltServer, choose Sideload .ipa, and select `AltStore-PR1920-unsigned.ipa`. The PR's iPhone retry applies when using Remote AltServer; ordinary Mac-assisted iPhone refresh does not gain that retry from this PR.

To return to the installed Mac release, quit the test server and open `/Applications/AltServer.app`. This changes the running binary; account/anisette caches may have changed if live sign-in was attempted.
