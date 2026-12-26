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
| [AltSign #68](https://github.com/rileytestut/AltSign/pull/68) | New client-app identification fields for an initial -20970 rejection. Its description says Mac/iPhone compilation and live verification are still needed. Our reproduced attempt passed initial sign-in and reached code entry, so this is not the observed failure; deferred. |
| [AltSign #53](https://github.com/rileytestut/AltSign/pull/53) | Bounded retries for unstructured 5xx responses, with regression tests and reported recovery on another setup. Potential fallback. Its diff is against older authentication code and changes the User-Agent to an Xcode identity, so it needs a careful port rather than a blind cherry-pick onto today's provider-identity/resynchronization flow. Not applied. |
| [AltSign #57](https://github.com/rileytestut/AltSign/pull/57) | Draft cooldown / rate-limit coordination. Its stated timing policy is provisional, and our captured failure contains no HTTP 429. Not applied. |

## Current candidate and validation

- Source: `fix/apple-29004-pr1920`, with PR #1920, PR #1894, Mac adaptations, current upstream AltSign, build compatibility fixes, and authentication-stage diagnostics.
- Both final Release builds passed (physical-device iOS, universal macOS); compilation signing disabled. Same build-only deployment overrides and temporary/restored libcurl repacking as described in `PR1920-VALIDATION.md`.
- Five checks of the production Mac conversion method passed: legacy Mac profile, `macOS` label, non-Mac profile, missing OS segment, and already-correct profile. They check preservation of provider metadata and all supplied anisette fields.
- All nine existing mocked identity-retry checks passed again.
- The Mac artifact was ad hoc signed and passed strict recursive signature verification, then launched. `/Applications/AltServer.app` remains unchanged.
- IPA integrity checked with `unzip -t`.
- Apple's acceptance of this revised profile and installation/refresh on the user's phone are **not yet verified**.

Current artifacts:

- `Build-fork-pr1920/Artifacts/AltServer-PR1894-1920.app` — running Mac candidate.
- `Build-fork-pr1920/Artifacts/AltStore-PR1894-1920-unsigned.ipa` — matching iPhone candidate, to be signed using Option → Sideload .ipa in the running AltServer.

The original PR1920-only and intermediate diagnostics artifacts are retained for comparison. Their names distinguish them from this current candidate. This is a reported compatibility workaround under test, not a confirmed official fix or a diagnosis of an Apple outage.
