# Authentication PR and issue review — 2026-12-26

Reviewed the current open PR lists for AltStore (55 PRs) and AltSign (15 PRs), relevant diffs, and linked issue discussions. Several reports share HTTP 503 but describe different failing stages. None establishes a universal fix for this account.

## What the live attempt established

The running PR1920 Mac test server logged an initial `-29004`, replaced the identity once, and continued through several HTTP 200 exchanges. A later GrandSlam request returned HTTP 503 after the user entered the six-digit verification code. The original capture does not label the precise GrandSlam operation; the new build logs allowlisted operation names and numeric statuses, and marks successful code verification. It does not log credentials, tokens, request bodies, account details, or raw response bodies.

The selected provider's public `/v3/client_info` returns a `MacBookPro13,3` / `Mac OS X;10.12.6;16G29` profile and `akd/1.0 CFNetwork/811.5.4 Darwin/16.7.0`. Thus the missing-Darwin User-Agent defect is already addressed for this Mac path. The local clock was less than one second from both Apple's website and GSA HTTP Date headers at measurement time; a request without credentials returned HTTP 401 from GSA. This is a clock check, not a successful account-authentication test.

## Relevant findings

| PR / issue | Finding and decision |
| --- | --- |
| [AltStore #1920](https://github.com/altstoreio/AltStore/pull/1920) | Addresses identity refusals before verification. Already applied, with a separate Mac adaptation. The live log confirms that adaptation executed and got past one refusal. It does not handle this later HTTP 503. |
| [AltStore #1842](https://github.com/altstoreio/AltStore/issues/1842) | Closest reported symptom: HTTP 503 after entering a verification code. Comments discuss headers, clock resynchronization, network changes, and later fixes. Those are different hypotheses and account/environment-specific reports, not proof of the cause here. |
| [AltStore #1864, latest corrective comment](https://github.com/altstoreio/AltStore/pull/1864#issuecomment-7680630882) | Earlier reports confirmed success from identifying as the host Mac. The December 13 follow-up says the full model replacement began failing with -22410 and recommends retaining the provider's model and User-Agent, changing only the OS. Did not apply the PR as-is. |
| [AltStore #1894](https://github.com/altstoreio/AltStore/pull/1894) | Implements that narrower recipe for iPhone AltStore, including provider User-Agent selection. Its author reports real-device sign-in and refresh success. Applied the net PR patch cleanly and mirrored the OS-only rewrite at Mac anisette-to-authentication conversion. Provider-native provisioning, cached client info, model, identity and User-Agent remain unchanged. |
| [AltStore #1903](https://github.com/altstoreio/AltStore/issues/1903) / [#1904](https://github.com/altstoreio/AltStore/issues/1904) | #1903's follow-up reports the OS-only recipe working for Mac installation and iPhone refresh. #1904 and the #1864 follow-up warn that a full unrelated model override may introduce a different error. |
| [AltStore #1851](https://github.com/altstoreio/AltStore/pull/1851) / [AltSign #66](https://github.com/rileytestut/AltSign/pull/66) | #1851's provider User-Agent assignment is included by #1894. Merged AltSign #66 is already present in our dependency. Applying those same fixes again would not explain the Mac failure. |
| [AltSign #65](https://github.com/rileytestut/AltSign/pull/65) | Adds clock-skew advice, not a sign-in protocol fix. Clock check here found under one second of difference; no system clock changes were made. |
| [AltSign #68](https://github.com/rileytestut/AltSign/pull/68) | Initially deferred because the first reproduction reached code entry. The next live attempt with the OS-profile correction returned -20970, matching linked issue #1922. Applied its exact four-field change as AltSign commit `874b77e` (original `eb591ecc`). Both local Mac/iOS builds now pass; live account authentication remains unverified. |
| [AltSign #53](https://github.com/rileytestut/AltSign/pull/53) | Bounded retries for unstructured 5xx responses, with regression tests and reported recovery on another setup. Potential fallback. Its diff is against older authentication code and changes the User-Agent to an Xcode identity, so it needs a careful port rather than a blind cherry-pick onto today's provider-identity/resynchronization flow. Not applied. |
| [AltSign #57](https://github.com/rileytestut/AltSign/pull/57) | Draft cooldown / rate-limit coordination. Its stated timing policy is provisional, and our captured failure contains no HTTP 429. Not applied. |

## Current candidate and validation

- Source: `fix/apple-29004-pr1920`, with PR #1920, PR #1894, AltSign PR #68, Mac adaptations, current upstream AltSign, build compatibility fixes, and authentication-stage diagnostics.
- Both final Release builds passed (physical-device iOS, universal macOS); compilation signing disabled. Same build-only deployment overrides and temporary/restored libcurl repacking as described in `PR1920-VALIDATION.md`.
- Five checks of the production Mac conversion method passed: legacy Mac profile, `macOS` label, non-Mac profile, missing OS segment, and already-correct profile. They check preservation of provider metadata and all supplied anisette fields.
- All nine existing mocked identity-retry checks passed again.
- The Mac artifact was ad hoc signed and passed strict recursive signature verification, then launched. `/Applications/AltServer.app` remains unchanged.
- IPA integrity checked with `unzip -t`.
- Apple's acceptance of this revised profile and installation/refresh on the user's phone are **not yet verified**.

Current artifacts:

- `Build-fork-pr1920/Artifacts/AltServer-Auth-HTTPDiagnostics.app` — current Mac diagnostic build; authentication behavior retained.
- `Build-fork-pr1920/Artifacts/AltStore-AuthFix-MigrationFixed-unsigned.ipa` — current iPhone candidate with PR #1783, to be signed using Option → Sideload .ipa in the running AltServer.

The original PR1920-only and intermediate diagnostics artifacts are retained for comparison. Their names distinguish them from this current candidate. This is a reported compatibility workaround under test, not a confirmed official fix or a diagnosis of an Apple outage.

## Follow-up: -20970

The user-reported next attempt returned `Apple.APIError -20970` rather than HTTP 503. [AltSign PR #68](https://github.com/rileytestut/AltSign/pull/68) and [AltStore issue #1922](https://github.com/altstoreio/AltStore/issues/1922) describe missing client-app identification producing that same message even with valid credentials. This report does not prove that every -20970 has that cause.

The exact PR adds `capp = Xcode` to the client dictionary, `X-Apple-Client-App-Name = Xcode` to GrandSlam and 2FA requests, and `X-Apple-I-Client-Bundle-Id = com.apple.dt.Xcode` to GrandSlam requests. It applied cleanly onto the existing fixes. Both final Release builds passed, and the ad hoc Mac signature was verified. The new Mac app process was confirmed running from the PR68 artifact path. The earlier failed-install alert prevented a normal quit; the old process was stopped before launching the new app. No account credentials were entered by the agent.

The previous stage-log stream did not capture the new operation labels; no precise-stage claim is made from that empty capture. The compiled binaries contain the diagnostic labels, but their delivery through macOS logging remains unverified. Live Apple sign-in with PR #68 still requires a user retry.

## Launch crash: confirmed missing OpenSSL framework

The user then reported the installed IPA terminating on launch. Five AltStore crash reports were retrieved from the user's iPhone without erasing the reports on the device. All five identify `DYLD`, `Library missing`, and `Library not loaded: @rpath/OpenSSL.framework/OpenSSL`, referenced by AltStoreCore. This is a confirmed packaging defect in our supplied IPA, rather than a new Apple authentication error. The earlier linker compatibility change removed explicit XCFramework handling; SwiftPM still linked AltStoreCore against OpenSSL but did not embed its transitive dynamic dependency into the iPhone app.

Corrected the project to embed the already-processed `OpenSSL.framework` from `BUILT_PRODUCTS_DIR` in AltStore's Embed Frameworks phase, with CodeSignOnCopy and RemoveHeadersOnCopy. Processing remains owned by SwiftPM, avoiding the earlier duplicate-XCFramework tasks. A fresh Mac build confirms its direct package dependency already embeds OpenSSL automatically.

Validation:

- Moved aside the previous built iPhone app, then rebuilt it successfully to ensure no stale framework could mask the defect. The new build log explicitly copies OpenSSL into the app. Its binary is arm64, platform IOS, minimum OS 12.0.
- Added `Scripts/validate_bundle_dependencies.py`. The original delivered IPA fails its check with exactly the missing OpenSSL dependency. A freshly packaged and freshly extracted corrected IPA passes: 6 Mach-O binaries, 10 bundled dependency references, required architectures present. ZIP integrity also passes.
- Moved aside the previous built Mac app and rebuilt successfully; its new bundle passes the same check: 10 Mach-O binaries and 14 bundled dependency references.
- The local build helper now runs the validator after successful Xcode builds. Future handoffs should also validate the final IPA after fresh extraction, as performed here.
- New iPhone artifact: `Build-fork-pr1920/Artifacts/AltStore-AuthFix-PR68-LaunchFixed-unsigned.ipa`. The earlier IPAs remain known-broken artifacts for comparison and should not be installed. All authentication PR changes are retained.
- The corrected archive still requires AltServer signing and an in-place reinstall. Successful physical-device launch of this replacement is not yet verified. No app data was deleted.

## Exact startup error and PR1783 migration guard

The full launch console and user screenshot agree:

```text
NSCocoaErrorDomain Code=512
The file “Apps” couldn’t be saved in the folder “Application Support”.
Underlying: NSPOSIXErrorDomain Code=22 “Invalid argument”
```

Both original and replacement item URLs resolve to the same private `Library/Application Support/Apps/` directory. The console logs `Failed to migrate database to app group` and `Failed to start DatabaseManager`. A subsequent abort stack includes `DatabaseManager.purgeLoggedErrors` saving through a persistent store coordinator that never successfully opened. These are captured observations; the crash's coordinator symbol alone does not establish database corruption.

Found an exact existing fix: [AltStore PR #1783](https://github.com/altstoreio/AltStore/pull/1783), opened September 5, 2026, last updated November 24, still open at review. It checks actual shared-container availability as well as Info.plist metadata before migration, and avoids replacing Apps with itself. Applied the exact commit `ad0dbb2c` as `cd0bed89`, retaining the authentication patches.

Five local file-fixture checks of the production method pass. The unpatched upstream method fails the same regression check by changing/removing the existing database fixture when no shared container is available. The fixture uses local disposable files, not user/device data. Normal folder migration between different destinations also passes; full Core Data schema migration across real app versions is not covered. The new physical-device iOS Release build passes and the final IPA passes ZIP integrity, fresh-extraction runtime dependency resolution, and architecture checks.

Before a new device test, the current phone app's Library directory was copied to `/Users/kai/Desktop/AltStore-Recovery-20261226-190025/Library` (13 files, 8,725,251 bytes). The initial whole-container pull stopped at protected container metadata; the separate Library copy succeeded. This is a local Library backup, not a full device/keychain backup or a guarantee of recovering state from before the failing migrations. No source/device files were deleted during backup.

Latest artifact: `Build-fork-pr1920/Artifacts/AltStore-AuthFix-MigrationFixed-unsigned.ipa`. It includes PR #1783 as well as PR #1920, PR #1894, AltSign #68, and the OpenSSL embedding correction. In-place installation and successful launch on the phone still require verification.

PR numbering is repository-local: AltSign #68 was opened December 25, 2026 at 22:22 UTC; AltStore #1920 was opened the same day at 08:45 UTC. AltStore #1894 is older (December 7; updated December 13). Age alone neither establishes nor rules out applicability; #1783 matches the extracted startup error and current source exactly.

## Latest installation attempt: initial complete-stage HTTP 503

The next screenshot identifies `AuthenticationStage = complete`, `HTTPStatusCode = 503`, during Mac AltServer installation of the migration-fixed IPA. The user confirmed that this attempt failed **before any verification-code prompt**. This is different from the earlier after-code reproduction. Installation stopped before the new phone IPA could be installed; it does not establish whether the migration fix launches successfully.

CFNetwork metadata for this attempt shows the first GrandSlam exchange returning HTTP 200 on connection 19, followed by HTTP 503 on connection 20. The screenshot identifies the latter as `complete`. This establishes separate connections for these two requests; it does not identify why Apple returned 503. No HTTP 429 or structured Apple error was recovered from the existing logs. The selected authentication code includes AltSign PR #68. A fresh upstream fetch found no newer commits on official AltStore classic or AltSign notarized. The AltSign PR #68 head also remains unchanged.

**The Mac authentication failure remains unresolved.** No additional authentication behavior, profile rewrite, identity retry policy, or request replay was introduced for this attempt. A diagnostics-only Mac build now attaches response MIME type, byte count, public server Date, and numeric Apple status fields if the failing body parses as an Apple status plist. It does not expose request bodies, response bodies, credentials, cookies, or tokens. This is for classification of the next failure, not a claimed fix.

The Mac Release build and bundle-dependency check passed (10 binaries / 14 bundled dependency references). Its artifact was ad hoc signed, verified, and launched as `AltServer-Auth-HTTPDiagnostics.app`, with stdout/stderr directed to `Validation/http-diagnostics-console.log`. The phone IPA remains `AltStore-AuthFix-MigrationFixed-unsigned.ipa`; another iPhone build is not needed to diagnose this Mac error.

## December 26, 19:16 CET — HTML response confirmed

The Mac console showed `init HTTP=200 ec=0 hsc=200` followed by `complete HTTP=503`. The error panel reported 190 bytes of text/html and a server date of 18:16:46 GMT. There was no structured Apple status in the panel. This establishes the response type only. An outage, throttling and credential failure remain unproven.

AltSign d92bc74 adapts [PR #53](https://github.com/rileytestut/AltSign/pull/53) to the current provider identity and resync handling. On an unstructured HTML 503 without Retry-After at complete, it repeats the same request in a fresh session after one second and then two seconds. It allows three attempts total with a 20-second scheduling budget and sets the request timeout to the remaining budget. A timeout is not a hard wall-clock limit. A persistent failure reports RequestAttempts. This may repeat a POST that the service already processed. There is no guarantee that the server will accept it. No code submissions are repeated. Structured protocol responses are handled first.

Run `python3 Dependencies/AltSign/Tests/GrandSlamTransport/test_transport.py` for the 21 loopback scenarios. They passed, including transient recovery and persistent 503 termination. Five migration tests passed. Release builds and bundle dependency checks passed for macOS (10 binaries, 14 references) and extracted iOS (6 binaries, 10 references). The new pair is `AltServer-CompleteRecovery.app` and `AltStore-CompleteRecovery-unsigned.ipa` under `Build-fork-pr1920/Artifacts`. Apple sign-in, device installation, launch and refresh still require live verification.
