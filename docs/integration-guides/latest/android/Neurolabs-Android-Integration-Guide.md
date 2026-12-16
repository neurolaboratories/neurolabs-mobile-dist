# Neurolabs Android SDK - Integration Guide

## 1. Scope
This guide is for partner Android apps integrating `neurolabs-android-sdk` directly.

## 2. Release History

No public API contract has been broken since v1.1.9. New options have been
added with backwards-compatible defaults; integrations on v1.1.9 keep
working as is. Recommended defaults: strict shelf guidance with
`validationPreset = IOS_PARITY`, `liveQualityChecksEnabled = true`,
`autoCloseAfterCapture = true` for single-capture parity flows.

### v1.7.39
No removals and no changed signature. The public API only gains: `NLCatalogItem`
and `NLResolvedProduct` get `widthM`, `heightM` and `depthM` (read-only
`Double?` properties, `getWidthM()`, `getHeightM()` and `getDepthM()` from Java)
and a constructor that takes all three. The existing constructors and `copy` are
unchanged: against v1.7.38, `sdk/api/sdk.api` gains eight lines and loses none.
This release also changes what a visit may hold and how the SDK builds a submit.
The CHANGELOG entry for 1.7.39 has the detail.

Photos per visit. One session submits at most 100 photos, the server's limit (it
was 50). The capture that would be the 101st is refused before it is queued, with
the error code `VISIT_FULL` (not retryable) and the message "This visit already
has 100 photos. Submit it before taking more.", through `onError` and the failed
`onCaptureResult`, as `QUEUE_FULL` is. The SDK camera refuses it before the
shutter and shows the message; on automatic capture the host is told once per
camera session and the camera stops trying. `VISIT_FULL` is not reported to the
SDK's Sentry. The 100 photos already taken are kept and submit normally; the SDK
never drops image ids at submit. The count is what the session holds on the
device (queued photos and uploaded ones not yet submitted), so it survives a
relaunch, and a removed photo frees its place. A refused capture is reported in
the order duplicate id (ignored), `VISIT_FULL`, `STORAGE_LOW`, `QUEUE_FULL`.
`NLQueueManager.enqueueSessionPayload` queues its photos in order and throws at
the first refused one; that photo and every one after it are not queued. A submit
the host builds itself (`NLOperationsUploadClient.submitMission`) is sent as
given. The upload queue default rises from 100 to 150 photos, so a host on the
default can hold one full visit of 100 plus 50 of the next before `QUEUE_FULL`.
The dot visit limit rises from 50 to 100 photos.

Client metadata. The `device_dedup` homographies, segments, bay order, links and
tiles caps rise from 50 to 100 (seams from 49 to 99). The `client_metadata`
nominal cap rises from 64 KiB (65,536 bytes) to 98,304 bytes and the safety
margin from 2,048 to 8,192 bytes, so the effective cap is 90,112 bytes (it was
63,488). Over the effective cap, the SDK drops the tiles first, then
`device_kpis`, then the summary (`device_dedup`). The stitched realogram cap
stays 512 KiB (524,288 bytes), with the existing trimming.

Notes. The server refuses notes over 5,000 characters (UTF-16 code units). The
SDK's own submit now leaves such notes out instead of sending them; it never
truncates them, and the visit summary still goes in `client_metadata`. The check
runs once, when the submit body is built, so a retry sends the same notes. When
the summary was also left out of `client_metadata`, the submit goes without it.

Visit summary. A number that is not valid no longer reaches the submit through
the visit summary. A summary the SDK builds is not recorded when any number in it
is not finite: `NLMultiBayResult.submitNotesJSON()` returns `null`, and the submit
carries no summary from that build, no `device_dedup` and no realogram. A
homography, link or tile rect number that is not finite or has an absolute value
of 10,000,000 or more rejects only the summary (`device_dedup` is left out; the
submit still goes). A queued or host-set summary text is rejected as a whole when
it holds an unquoted word that is not a JSON literal, a token that is not a JSON
number, a number that is not finite or too large for a double, a bare number of
more than 32 characters, or when it nests deeper than 64 levels; the submit then
goes without `device_dedup`. A text that starts with a byte order mark is not a
summary and goes unchanged. A valid summary encodes exactly as before.

Catalogue dimensions. `widthM`, `heightM` and `depthM` are the product's width,
height and depth in metres, read from the catalogue fields `width`, `height` and
`depth`. A value is null unless it is a finite number above 0.
`NLProductDetailsResolver` fills them and keeps them in its cache file; a cache
file from an earlier version still loads, with null dimensions. `copy` does not
carry the dimensions over, and equality includes them. The names, units and null
rule are the same as on iOS.

Detection. The default detector `all_in_one` is never deleted from the device,
whichever detector an organisation selects. No detector is selectable but
`all_in_one` yet, so nothing changes on a device today. The minimum confidence an
organisation configures is now clamped before the on-device provider uses it: a
negative value gives the 0.35 default and a value above 1 is treated as 1.

Queue and KPI. The queue loader no longer tries to decode the SDK's own JSON
files that sit next to the queue's item records, so each is no longer logged as
"Failed to load queued item" on every start; item records still load.
`NLKPIEngine.fittingByteCap` resets `sku_rows` to `[]` only when it is an array;
no payload the SDK computes or submits changes.

Sentry. The SDK reports to a new client key of the same project. A partner that
passes its own `sentryDsn` or sets `sentryEnabled` to false is unaffected.

Apart from what is described in this entry, nothing needs action.

### v1.7.38
No removals. The public API adds `NLDetection.getModelClassName()` (a read-only
property) and the `NLDetectionLabel` constants `SRP` and `FIXTURE`; the previous
signatures, including the 7-argument `NLDetection` constructor and `copy`, are
unchanged: against v1.7.37, `sdk/api/sdk.api` gains these three lines and loses
none.

Which detector an organisation runs does not change, and r4 is never selected,
downloaded or loaded. Internally, the `all_in_one` load path now goes through the
selection seam and the detector's reload runs under its inference lock. The SDK now reads
`sdkCapture.detectorModel` from the recognition config and remembers the choice
per credential, and it carries the YOLO26n-OBB round 4 detector (`yolo26n_r4`) as
a second pin in code. `all_in_one` is still the only selectable detector and the
only one the SDK downloads and loads; a served `yolo26n_r4` or any other value
the SDK does not offer keeps `all_in_one`. iOS 1.7.38 lets an organisation select
r4; Android 1.7.38 does not yet.

Source change for Kotlin hosts: a `when` over `NLDetectionLabel` with no `else`
branch must now handle `SRP` and `FIXTURE`, or add an `else`, when you build
against 1.7.38. An app compiled against an earlier version and not rebuilt keeps
running, and the SDK in this release produces neither constant. A Java `switch`
over the enum compiles unchanged.

### v1.7.37
No new API, and one removal: the temporary `NLDotCamera` property rollback
(see the first behaviour change below). The previous signatures are unchanged
and `apiCheck` passes; `sdk.api` is the same as in v1.7.36.

The visit KPIs payload's `formula_set` moves from `kpi-p1.1` (1.7.36) to
`kpi-p1.2`. K13 on a Dot or Puzzle walk scores along the stitched shelf, and
reads not evaluable when the walk has no trusted layout. A host or backend that
reads the visit KPIs payload (`formula_set`, K13 `detail`, `sku_rows`, `kpis`)
should expect `formula_set` `kpi-p1.2`, the optional `detail` keys
`scored_bays`, `item_diffs`, `item_diffs_total` and `bay_match`, and
`truncated: true` when the payload was too big (over 32,768 bytes) to carry
them. Ignore keys you do not know.

Behaviour changes:

- The temporary `System.setProperty("NLDotCamera", "false")` rollback of v1.7.36
  is removed: the SDK no longer reads the property. A host that sets it now gets the dot camera for a `DOT` request
  on the AR camera, with no per-photo review preview, and should ask for
  `GUIDED` instead. The fallback to the plain camera when AR fails is unchanged.
- `detect` (all four overloads) throws `NLErrorException` where it threw a raw
  exception, as `detectWithMasks` and iOS do. A detector released or not loaded
  under the call (a concurrent `initialize`) is `MODEL_NOT_LOADED`, retryable
  (it was `IllegalStateException`); bytes that do not decode are `IMAGE_ERROR`,
  not retryable (they were `IllegalArgumentException`). After the SDK's own
  detector model failed to load, `detect`, `detectWithMasks` and `detectForAR`
  throw the retryable `DETECTOR_UNAVAILABLE` (they threw the non-retryable
  `MODEL_NOT_LOADED`), and `isDetectorReady` is false (it read true); read
  `modelPreparationState` for the state (`FAILED`). Until `initialize` returns, Android
  answers the non-retryable `MODEL_NOT_LOADED` where iOS answers a retryable
  one, so wait for `initialize` or for `isDetectorReady` before calling
  `detect`. A host that caught the two raw exceptions should catch
  `NLErrorException`. See "Errors from `detect`" for the full table.
- The Kotlin requirement reads "2.2 or later" (it said 2.x): the library is built
  with Kotlin 2.3 and its class metadata needs a Kotlin compiler of 2.2 or later
  to read. This is documentation only; nothing changed in the library.
- In the dot camera, before the first photo, the line says "Tilt the phone up"
  or "Tilt the phone down" while the camera points more than 33 degrees below or above
  the horizon, and goes back to "Stand in front of the shelf" at 28 degrees or less.
  The line only warns: the shutter stays on.
- An `ok` or `partial` K13 planogram row says which products break compliance.
  Its `detail` carries `scored_bays`, `item_diffs` (each product whose planned
  and observed facings differ, largest gap first, at most 100),
  `item_diffs_total` and, on a bay-per-capture session, `bay_match`. A payload
  over 32,768 bytes drops those four keys from every K13 row and sets
  `truncated: true`; if that is not enough, the SDK also removes per-item rows,
  first `sku_rows` and then item-level `kpis` rows that no Perfect Store entry
  joins, and stops at the first size that fits. Store, brand, category and
  section rows, the Perfect Store score and `actions` are never removed for
  size. A host that reads `sku_rows` or item-level rows may find fewer of them
  when `truncated` is `true`; the flag alone does not say so, since it is also
  set when only the four K13 keys were dropped, or when only the 50-action cap
  was hit. The 400-row `kpis` cap and the 500-row `sku_rows` cap do remove
  rows, whatever the byte size. A payload still over the cap
  after every step is not submitted, as before, and the visit still submits
  without `device_kpis`; your `onVisitKpis` callback still receives that payload
  (over 32,768 bytes, `truncated: true`, no row removed by the size fit beyond
  the four K13 keys; the count caps run first) with
  `NLVisitKpiResult.willSubmit` false. `willSubmit` is also false when KPIs are
  off, the SDK does not submit to Operations, or the store context is not ready
  and verified. Ignore detail keys you do not know.
- K13 and its add-facings, reduce and move actions on a Dot or Puzzle walk are
  scored along the stitched shelf, not by matching photo numbers to planned
  bays. A session without a trusted layout reports the row as not evaluable.
  `formula_set` is `kpi-p1.2`.
- System back on the capture Activity (`NLCaptureActivity`, also from Cordova and
  `openNativeCaptureUI`) does what the ✕ does. You still get
  `NLCaptureActivityResult.Cancelled`, and the result `Intent` now carries the
  `cancelled` extra set to true. A session
  opened as dot asks "Discard N photos?" first while it holds photos, also on
  the plain camera after an AR failure. An embedded camera (`NLCustomCameraView`,
  `NLCaptureScreen`) leaves back to your app, except in a session opened as dot
  that holds photos, has a photo being taken or has the discard question
  waiting.
- A second ✕ or back while a close is on its way no longer calls `onClose`
  twice. A ✕ after your app has heard `onClose` still closes and asks again, as
  on iOS.
- A capture dump records the model readiness rings in every session, not only
  after a poll changed them.
- After a start under 300 MB of available memory, the cached detector now loads
  at the next prefetch (a capture session opening, `NLDetectorModels.prefetch`)
  instead of waiting for a restart; until then `detect` throws the retryable
  `DETECTOR_UNAVAILABLE`.
- The AAR no longer carries `libnl_qdrant_ffi.so`, which nothing loaded: it is
  about 14 MB smaller (39.4 MB to 25.6 MB) and your APK carries about 35 MB less
  native code. Recognition is unchanged.
- `NLOperationsCatalogClient.lookupByCanonicalUuids` sends `limit` (the larger of
  50 and the batch size) and follows `next_cursor` while the server says there is
  more, at most 10 pages per batch of up to 100 ids. A call can now make up to 10
  requests per batch and returns rows that a full first page used to hide; the
  first row per canonical id is still the newest.

### v1.7.36
No removals. New APIs are additive and binary-compatible; the previous
signatures are unchanged and `apiCheck` passes.

New APIs (experimental unless noted): `NLMultiBayLayout.DOT` and
`NLMultiBayResult.retakeMarkedCaptureIds`; the dot camera's host fields
`photosUsedInVisit`, `captureBrands` and `onCaptureHelpRequested` on
`NLCameraConfiguration`; on the bridge, `photosUsedInVisit`, `captureBrands`
and `captureHelpEnabled` on `NLNativeCaptureConfig`,
`NeurolabsSDKCore.onCaptureHelpRequested` and
`NLNativeMultiBayResultSummary.retakeMarkedCaptureIds`; and, for debugging,
`NLSDKDebug.captureDumpDirectory` and `NLSDKDebug.captureDumpIncludesDepth`
(see "Capture dump"). `NLCameraConfiguration`, `NLNativeCaptureConfig` and
`NLNativeMultiBayResultSummary` keep their previous constructor and `copy` as
hidden overloads.

Behaviour changes:

- A session that asks for `NLCaptureMode.DOT` on the AR camera runs the dot
  camera, as on iOS, and `capture_mode_fallback` is no longer emitted. Off the
  AR camera it runs as Guided. A host with an exhaustive `when` over
  `NLMultiBayLayout` needs a branch for `DOT`. If the dot camera gives you
  trouble, `System.setProperty("NLDotCamera", "false")` in
  `Application.onCreate` brings Guided back for a `DOT` request (temporary;
  removed in v1.7.37).
- Price, promo and poster detections are no longer embedded and have no entry
  in `recognitionMatches`; row, strip, shelf and gap boxes are no longer sent
  to the recogniser. See "On-Device Recognition".
- The detector suppresses overlapping boxes across classes, as on iOS, so a
  frame may return fewer boxes.
- A photo that lands after Done gave up on it, after a host close or after
  the session ended is dropped, with no `onCapture`. Done waits up to 3 s for
  a photo still being taken. A ✕ tapped while a session is finishing or saving
  no longer closes the camera under the save.
- In the dot camera, a photo judged "No shelf found" or "Too far" is dropped:
  you hear its `onCapture`, then one `onCaptureDeleted` with source `RETAKE`,
  and `retakeMarkedCaptureIds` is always empty. The dot camera also drops its
  edge glow, shows a full-screen live preview and draws no starting sparkle
  or plane grid.
- A session that ends on its own (`autoCloseAfterCapture` on, no Done button)
  shows the "Processing your captures…" scrim from the last photo until the
  result is delivered, and ✕ and the back button do nothing meanwhile. A
  continuous walk's auto-captures no longer play the white capture flash.
- An AR session recording waits up to 4 s for the last recognition pass, so
  `onFinish` can arrive later.
- A session open across a recognition model change no longer compares
  appearance vectors made by two models.

### v1.7.35
No removals. New APIs are additive and binary-compatible; the previous
signatures are unchanged and `apiCheck` passes.

New APIs: `NLCaptureMode.DOT` (experimental, wire `"dot"`; see "Dot mode"
under Multi-Bay Capture) and `NLCameraConfiguration.showsModelReadinessRings`
with the config-only bridge key of the same name on `NLNativeCaptureConfig`
(on by default; see "Model readiness rings"). `NLCameraConfiguration` and
`NLNativeCaptureConfig` keep their previous constructor and `copy` as hidden
overloads.

Behaviour changes:

- A session that asks for `NLCaptureMode.DOT` runs as Guided and emits
  `capture_mode_fallback` once. A host with an exhaustive `when` over
  `NLCaptureMode` needs a branch for `DOT`.
- The AR camera shows two model readiness rings (detector and recogniser)
  bottom-right. Turn them off with `showsModelReadinessRings = false`.
- The AR torch switch sits bottom-left, 8 dp above the shutter row, and no
  longer covers the chips at the top.
- The SDK carries two registered embedders: the default, unchanged, and the
  distilled R3 export. Your org's snapshot names the one to download; a
  snapshot built with the default loads exactly as before.

### v1.7.34
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible; the previous signatures are unchanged and `apiCheck`
passes.

New APIs: `NeurolabsSDKCore.detectWithMasks(imageData, width, height)` (with
the error codes `MASKS_NOT_SUPPORTED` and `INSUFFICIENT_MEMORY`; see "Detection
with segmentation masks"), `NLCaptureMetadata.contractBody()`,
`CapturedImageData.captureMetadata` and `CapturedImageData.captureMetadataFilePath`
(the capture metadata contract body, and the `<image>.metadata.json` file the
SDK writes beside each capture, for a host that uploads its photos itself),
`NLFacingCount` (the one facing count of a photo) and
`NLSDKDebug.shelfReviewOrgFloorDetail` (off by default).

Behaviour changes, with no opt-in:

- `NeurolabsSDKCore.detect` (all four overloads) throws `NLErrorException` with
  `INSUFFICIENT_MEMORY` (retryable) for a frame the detector dropped for lack of
  memory, where it returned an empty list, and with a non-retryable
  `MODEL_NOT_LOADED` after the detector failed to load, where it returned two
  placeholder detections. The signatures do not change, so your code still
  compiles; a host that does not catch `NLErrorException` now sees the
  exception. Wrap the call in a catch, skip the frame on a retryable error and
  stop calling `detect` on `MODEL_NOT_LOADED`; see "Errors from `detect`".
  `detectForAR` (experimental) throws the same `MODEL_NOT_LOADED` after a failed
  load.
- The `Kpi.label` texts of `NLReviewPanel.kpis(...)` change to the seven
  confirmed names: "Fill rate", "Presence", "Slots", "Missing", "Out of stock
  (items)", "Extra" and "Gaps". "OOS" now reads "Out of stock (items)". A host
  that reads or keys tiles by label text must update it.
- The volume keys keep their volume role while photos are saving or being
  reviewed. The AR volume shutter used to consume them in states where it took
  no photo.
- The review tells the cases of a recognition pass apart ("R of N facings
  recognised", "No confident matches", "Recognition did not run") and counts a
  facing one way on every screen. A pass whose search threw now uploads its
  detections without matches, as on iOS.
- Closing the camera deletes the pending files of that session's own captures
  only, and a constrained commit deletes the full-resolution pending spill once
  the committed photo is written.

### v1.7.33
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible (the previous `NLCaptureContext` and `NLQueuedSession`
constructors and `copy` stay as hidden overloads); `apiCheck` passes.

Behaviour changes, with no opt-in: a photo upload answered 413, 422 or any
other unmapped 4xx (408 too) fails after one attempt instead of backing off
and retrying, and keeps the server's body in the error message, as on iOS; a
foreground return, a network return or a relaunch can still revive the failed
photo, one attempt each; a mission submit answered with such a status behaves
as before; the error code is still `HTTP_ERROR`, and 429 and 5xx stay
retryable. An interrupted upload's resume state is dropped when its complete
is answered 403 `submission_mismatch` or 400 `submission_not_found`, so the
next attempt runs a fresh init-resumable. The resumed complete now also sends
the init's `subsection_id`, as the fresh complete does. An owed session
blocked only by an unrelated failed photo now posts at the next upload
success.

For a host that submits to checklist missions through the SDK:
`NLCaptureContext.checklistItemId`, the extension functions
`NeurolabsSDKCore.setChecklistResults(sessionId, results, requestId)` (results
are `NLChecklistResult`) and `NeurolabsSDKCore.reopenChecklistSession(sessionId)`,
and the types `NLChecklistResult` and `NLChecklistRefusal` are new, and a final
checklist refusal shows on `NLQueuedSession.checklistRefusal`. A session
without checklist results submits the same body as 1.7.32. A host that calls
`setChecklistResults` has its results, notes and request id kept in
`session-checklists.json` in the SDK's app-private, backup-excluded queue
directory until the submit is accepted or the session is discarded; notes are
never logged. None of this is on the Cordova bridge.

### v1.7.32
No `NLConfiguration` changes, no removals and no new APIs; `apiCheck` passes.

Behaviour changes, with no opt-in: the on-device search window is now
`topK x 10` rows (it was `topK x 5`), so an organisation whose products carry
several reference images still gets `topK` distinct matches; an organisation
gets more than one reference per product only once its minimum SDK version is
1.7.32 or later, and an older SDK in that organisation skips on-device
recognition. A multi-bay walk registers each adjacent bay pair in the
background while the rep walks and matches keypoints on a wall of repeated
facings; a walk merge that overruns its 4 s budget is discarded in favour of
the per-bay sums.

### v1.7.31
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible (the previous constructor and `copy` of three classes stay
as hidden overloads); `apiCheck` passes.

New APIs: `acceptFloor` on `NLRecognitionThresholds`,
`NLResolvedRecognitionThresholds` and `NLPlanogramSession`, and
`NLReviewAnalytics.effectiveAcceptFloor`, with a `floor` parameter on the
`NLReviewAnalytics` functions that decide box states, counts and prices.

Behaviour change, with no opt-in: an organisation's catalogue accept floor is
read from `thresholds.acceptFloor` (default 0.50, range 0.50-0.95), and the
SDK's review uses it. With no value set the floor stays 0.50. A host that
builds its own review passes `NLReviewAnalytics.effectiveAcceptFloor` as the
`floor` and as `NLPlanogramSession.acceptFloor`, and to the `floor` of
`NLInspectorMatchPolicy.boxName` and `isRecognised` (existing overloads, not
new API), so its box names agree with the inspector sheet.

### v1.7.30
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible (the previous constructor and `copy` of four classes stay as
hidden overloads); `apiCheck` passes.

New APIs: `arTapToName` on `NLCameraConfiguration` and `CaptureScreenConfig`,
and as `Boolean?` on `NLNativeCaptureConfig` and `NLNativeCaptureOptions`
(section 7, "Tap a product to name it"); experimental and off by default.

Behaviour changes, with no opt-in:
- The default look is the ZIA Lens v3 design system, as on iOS 1.7.29: the AR
  capture chrome changes colour, shape and glyphs, the instruction sits in the
  middle of the screen with a level marker, the copy reads "Step left" / "Step
  right" and "Capture", and "Review shelf" with its bay pager takes the Lens
  light look. To keep the previous look, set
  `NLTheme.current = NLTheme.neutral` once at setup, before the first SDK
  screen (section 7, "Theming the SDK screens"). The WebView bridge has no
  theme field, so a WebView app opts out in its native layer; the Cordova
  plugin's `theme` option reaches Android with the plugin's 1.7.30 release.
  The standard (non-AR) camera keeps its own look.
- The bay ceiling follows the mode the session runs through every entry
  point: an Auto pick under a guided default runs your `maxBays` up to 30 (it
  ran 20); a Guided pick under a continuous default still runs 20 (section 8).
- The hold haptic re-arms only once the phone has left the latch (15° of turn
  or 18° of tilt), and the instruction plate's text grows with the system
  font scale only up to 1.35x.

### v1.7.29
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible (the previous constructor and `copy` of six classes stay as
hidden overloads); `apiCheck` passes.

New APIs: `NLCaptureMode.PUZZLE` (section 8); `NLMultiBayResult.layout`
(`NLMultiBayLayout`) and `tiles` (`NLMultiBayTile`, `NLPlaneRect`) and
`NLMergedProduct.sourceDetectionIds` (section 8); `NLARProductMarkerStyle` and
`arProductMarkers` on `NLCameraConfiguration` and `CaptureScreenConfig`
(section 7, "AR product dots"); and `layout`, `tiles` and `arProductMarkers`
on the WebView bridge types. A host with an exhaustive `when` over
`NLCaptureMode` needs a branch for `PUZZLE`.

Behaviour changes, with no opt-in: none for a guided or continuous walk. A
puzzle session (the host's default, or the rep's pick on the entry chooser)
counts each facing once across overlapping tiles, reviews as a mosaic of its
tiles and lets the rep retake a tile in place; it has no walk direction, no
stitched strip and, untrusted, no `realogram`. Product dots are off unless you
set `arProductMarkers = DOTS`. iOS 1.7.29 also takes the Lens v3 default look
and capture chrome; Android takes them in v1.7.30.

### v1.7.28
No `NLConfiguration` changes and no removals. New APIs are additive and
binary-compatible (the previous `NLValidationOptions` constructor and `copy`
stay as hidden overloads); `apiCheck` passes.

New APIs: `NLValidationIssueKind.SHELF_FRAMING_POOR` and the seven
shelf-framing parameters on `NLValidationOptions` (section 7, "Shelf framing
and Retake recommended"); the fixture API v2 methods on
`NLOperationsOutletsApi` and `NLOperationsMissionsApi`, with `errorCode` and
`currentVersion` on `NLOperationsError` and `retryAfterSeconds` on
`NLOperationsError.Server` (section 5); and
`NLJoinDegradedReason.SNAPSHOT_MISMATCH` (section 11).
`NLOperationsOutletsApi.addOutletSubsections` is deprecated; use
`addOutletFixture`. A host with an exhaustive `when` over
`NLValidationIssueKind` or `NLJoinDegradedReason` needs the new branches.
iOS 1.7.28's testing seam for injected camera frames and detections has no
Android equivalent yet.

Behaviour changes, with no opt-in:
- A still whose detections show a badly framed shelf carries a
  `SHELF_FRAMING_POOR` issue (severity ERROR) but stays acceptable, and the
  capture review reads a red "Retake recommended" for a kept photo with an
  ERROR (section 7). Turn the check off with
  `enableShelfFramingCheck = false`.
- During scheduled maintenance (a 503 with `error_code: maintenance`) a queued
  photo stays pending with `lastErrorCode` `UPLOAD_MAINTENANCE` and spends no
  retry, for up to 24 h (section 6).
- Operations client calls wait out a 503's `Retry-After` (capped at 60 s) when
  they retry (section 5).
- With `mirrorGate` set, a snapshot granted under a different id from the one
  the config announced is gated too (section 11).

### v1.7.27
No `NLConfiguration` changes, no new APIs and no removals: `sdk.api` is
unchanged.

Behaviour changes, with no opt-in:
- A guided (shutter) multi-bay walk, and any multi-bay session on the default
  camera, may plan up to 20 bays: `NLMultiBayOptions.MAX_SUPPORTED_BAYS` is 20
  (it was 8), and `sanitized()` and the capture screen clamp `maxBays` to it.
  The default stays 8 bays. A host that asked for 9–20 bays and was clamped to
  8 now gets what it asked for (section 8). A continuous AR sweep keeps its
  30. `MAX_SUPPORTED_BAYS` is a `const val`: code that reads it sees 20 only
  once it is recompiled against v1.7.27.

### v1.7.26
No `NLConfiguration` changes and no removals. New APIs are additive: `sdk.api`
only gains lines. Nothing is required.

New, all optional:
- An `NLProductCaptureCameraHost` overload with `onCameraFailure` reports why
  the product-capture camera could not run: `NLProductCaptureCameraFailure`
  with a `reason` (`PERMISSION_DENIED`, `CAMERA_IN_USE`,
  `CAMERA_UNAVAILABLE`, `CONFIGURATION_INVALID`), a `message` and
  `retryable` (section 10, "Product-capture camera failures").
- `NLRecognitionBootstrap.Configuration.mirrorGate` holds a recognition
  snapshot until your catalogue mirror has reached it, and
  `NLRecognitionBootstrap.joinDegraded` says when one activated without it
  (section 11, "Catalogue-mirror gate").

Behaviour changes, with no opt-in:
- `stopSession` waits for the session's `enqueueCapture` calls already
  running, at most 5 s, before the KPI stop run and the mission submit
  (section 12, "Queue before you stop the session").
- A long-lived operations client binds the credential when it is built. Read
  `sdk.operationsClient` again after a key, auth-provider or base change: a
  client kept from before fails every request with a retryable
  `NLOperationsError.Transport` and sends nothing.
- The background product-capture retry sends only to the SDK's current
  operations base, under the credential it was scheduled with. With a catalog
  base other than the operations base, pending uploads wait for a foreground
  `retryPendingUploads`.
- The detector says what to do: the `insufficient_storage` chip says how much
  space to free, the AR walk shows one detector message at a time and waits at
  most once per process for a loading model, and a new credential clears an
  earlier failure's wait at once.

### v1.7.25
No `NLConfiguration` changes and no removals. New APIs are additive: `sdk.api`
only gains lines. Nothing is required.

New, all optional:
- `computeVisitKpis(sessionId, context, storeContext)` computes a finished
  session's visit KPIs from its id, for hosts that have only the id, such as
  Cordova. An id the SDK holds nothing for throws the new
  `VISIT_KPIS_SESSION_UNKNOWN` (section 12, "Visit KPIs by session id").
- `NeurolabsSDKCore.defaultProductNamesEnabled` (default `true`) lets the SDK
  name the AR live labels' products when the camera has no
  `productDetailsSource`. Experimental, and the live labels stay off by
  default (section 7).

Behaviour changes, with no opt-in:
- The AR live labels run the recognition provider, as on iOS, and stop while
  the organisation's on-device recognition switch is off (section 7).
- A crop forgets the recognition of the photo as shot, and a photo that had
  a pass is recognised again on the crop (section 11).
- `priceReadings(forCaptureId)[].pairedDetectionId` pairs with the same shelf
  geometry as K16 (section 12, "KPI rules").
- An operations retry never sends a rotated credential to the old host: a
  request whose base, key or auth provider changed after its first attempt
  is aborted. A queued upload aborted this way reports the new retryable
  code `UPLOAD_CREDENTIALS_CHANGED` and uploads under the new credential.

### v1.7.24
No `NLConfiguration` changes and no removals. New APIs are additive, and
`NLCameraConfiguration`, `NLNativeCaptureConfig`, `NLNativeCaptureOptions`,
`CaptureScreenConfig` and `NLNativeMultiBayResultSummary` keep their 1.7.23
constructor and `copy` as hidden overloads, so compiled hosts still link.
Nothing is required.

New, all optional:
- `multiBayCountSource` (`NLMultiBayCountSource.AGGREGATOR`, the default, or
  `AR_TRACKLETS`) picks which count an AR multi-bay result serves.
  Experimental (section 8).
- `arLiveKPIRings` (default off) shows three live KPI rings on the AR
  multi-bay camera. Experimental (section 7).
- `computeVisitKpis(..., storeContext = NLVisitKpiHostStoreContext(...))`
  computes visit KPIs on a store context you supply, never submitted
  (section 12).
- `NLInspectorMatchPolicy.boxName(match, product)` gives the name to draw on
  a box, only at or above the recognition floor (section 11).

Behaviour changes, with no opt-in:
- With your own capture UI, a visit that spans an app kill now counts every
  photo once you call `stopSession` after the relaunch (section 12).
- K16 price-tag coverage pairs tags by shelf geometry, so it no longer reads
  about 0 % on full-resolution photos, and `add_tag` actions fall (section
  12). The compliance KPIs K9-K11 and the actions N4/N5 are unchanged, now
  pinned to shared reference rows.
- AR long walks stay inside the track budget: facings out of view are
  archived, not dropped, and the AR counts read higher on long walks. The
  AR walk waits up to 45 s for the live detector, and a continuous preset
  runs continuous; reps see the Guided / Auto chooser once more after the
  update (section 7).
- The inspector names a box only at or above the recognition floor (0.5),
  and "On this shelf" says "No catalogue matches" when nothing matched
  (sections 8 and 11).

### v1.7.23
No public API changes: `sdk.api` is unchanged since v1.7.22.

If you embed the camera (`NLCustomCameraView`, or `NLCaptureActivity` opened
from an `NLCameraConfiguration`) and set no shelf type: an absent type is no
longer read as `SHELF`, as on iOS. With no `maxCaptures`, one photo now
completes the session (it was three), the strict "too similar" reject is
off, and the shelf overlay's distance, angle and panning cues are gone. Set
`shelfType = NLShelfType.SHELF` to keep the shelf behaviour (section 7).

Behaviour changes, with no opt-in:
- Snapshot manifests must be signed. The SDK pins the backend's snapshot
  keys (the staging key only on a Neurolabs staging operations host), and a
  manifest that is unsigned, signed by another key or altered fails to load,
  so recognition stays off for that build (section 11). Every live manifest
  has been signed since 18 Oct 2026, and older SDKs ignore the signature. A
  snapshot an older SDK cached for offline use is unsigned and is not used
  offline; the next online load replaces it. An `NLCatalogSnapshotLoader`
  built with the default verifier now refuses unsigned manifests.
- With your own capture UI (`NLCustomCameraView`, or photos you queue with
  `enqueueCapture`), `stopSession` computes the visit's KPIs once and
  `device_kpis` rides the submit under the usual rules. A visit that spans
  an app kill gets a partial count (section 12, "Visit KPIs"). Set the
  context on the session you stop.
- `quality.capture_verdicts` counts a capture as `warn` when its quality
  check judged it not acceptable or flagged a warning.
- Tapping a bay on "Review shelf", or a photo on the default camera's
  "Review", shows the photo's quality summary under it.
- The AR count v2 runs in shadow behind the internal `V2` fusion profile,
  which is off; `V1` is unchanged.

### v1.7.22
No `NLConfiguration` changes and no removals. New APIs are additive, and the
1.7.21 `NLCustomCameraView` / `NLCaptureScreen` signatures stay as hidden
overloads, so compiled hosts still link. One source change:
`NLCaptureDeletionSource` gains `RETAKE`, so a `when` over it with no `else`
branch must handle the new entry.

If your app keeps photos from `onCapture`:
- A retake now reaches `onCaptureDeleted` with source `RETAKE`: drop that
  photo. A crop reaches the new `onCaptureCropReplaced` (a trailing parameter
  on `NLCustomCameraView` and `NLCaptureScreen`, or
  `NeurolabsSDKCore.onCaptureCropReplaced` for `NLCaptureActivity`) with the
  cropped photo: swap your copy of `replacedCaptureId`. Both are experimental.
- A photo your app keeps and never enqueues is not recognised (that is iOS
  only). The suspend
  `NeurolabsSDKCore.recognizeCapture(captureId, imageData, detections)`
  recognises it without queueing it (section 11).

Recognition matches: the SDK recognises a capture where it is enqueued, which
on Android mostly comes after `onCaptureComplete`. Read them with
`sdk.recognitionMatches(forCaptureId)` once the capture is enqueued;
`CapturedImageData.recognitionMatches` on the delivered captures is filled
only for a capture recognised by then. The multi-bay realogram's
`product_id` (`NLCaptureActivity` rebuilds it after its save loop) and the
visit KPIs now carry the matches.

Behaviour changes, with no opt-in:
- "Face the shelf straight on" (the shelf-row yaw leg) fires above 12° and
  clears at 9° or less (was 8° and 5°). Every org's `config_hash` in
  `guidance_config_applied` changes with this release.
- With `uploadsEnabled = false`, a credential no longer fetches
  `GET /v1/config` for the queue or posts an owed mission submit.
- A commit recognises every detection whatever `sendDetectionsMetadata` says.
- A negative `NLDetectionOptions.maxDetections` keeps no detections, as on
  iOS, instead of throwing `IllegalArgumentException`.
- The AR live "~ N products" chip counts SKU facings only, and shutter
  presses during limited ARCore tracking are not fused. Served counts are
  unchanged.

New APIs: `NLCaptureCropReplacement`, `onCaptureCropReplaced` (camera
parameter and core), `NeurolabsSDKCore.recognizeCapture(...)`, and
`NLARSessionRecording` (experimental, armed process-wide with
`NLARSessionRecording.armed`).

### v1.7.21
No `NLConfiguration` changes. New APIs are additive. One breaking removal:
`NLOnnxYoloDetector`, `NLOnnxYoloConfig` and `ModelExportInstructions` are
gone. The ONNX detector was a stub that never returned a detection; if your
app called it directly, use the SDK's built-in detection instead.

Behaviour changes, with no opt-in:
- An embedded camera (`NLCustomCameraView`, `NLCaptureScreen`) that leaves
  the composition (a navigation push, a tab switch) pauses and resumes on
  return; its photos are kept. The session ends on close, Done, a new
  `sessionId` or the Activity finishing (section 7).
- A camera that cannot start reports `onError` with the new code
  `CAMERA_UNAVAILABLE`, once per session. It is not sent to Sentry.
- `CapturedImageData.validationResult` and
  `NLNativeCaptureResult.validationResult` carry the quality verdict (null
  when nothing validated the capture).
- Image quality reads luma as Rec.601, as on iOS: a saturated colour can get
  a different verdict than on 1.7.20. No threshold changed. With both
  overlays off and no preset the camera uses `LENIENT`, as iOS does, and
  `minDetectionCount` (`FRIDGE`, or a custom value) gates captures.
- The org's quality knobs, capture-image size and guidance disables follow
  the remote config during a session; a host's own values still win.
- Photos of an SDK capture session killed before Done are held and offered
  at the next SDK capture screen ("Unsaved photos", Save or Discard), not
  uploaded on their own.

New APIs (section 12):
- Store context: `prefetchStoreContext(outletIds)`,
  `storeContextStatus(outletId)`, `setStoreContextIdentity(identity)`,
  `clearStoreContextCache()`.
- Visit KPIs: `NeurolabsSDKDelegate.onVisitKpis(result, sessionId)` (default
  no-op), `setVisitKpisEnabled(enabled)` (on by default),
  `setVisitKpiContext(sessionId, context)`,
  `computeVisitKpis(sessionId, captures, multiBay, context)`.

### v1.3.2
- Mixpanel ingestion endpoint now resolves via `NLAnalyticsDefaults.MIXPANEL_ENDPOINT_EU`
  at SDK construction; events flow into the EU region project as expected.
  The standalone `MixpanelAnalyticsTracker` class keeps the US endpoint as
  its default so partners reusing it for their own US-region projects are
  unaffected.
- `CaptureViewModel.onFinishPressed` now claims `isFinishing` synchronously,
  wraps every disk read (pending review reload, capture reload, temp-file
  cleanup) in `withContext(Dispatchers.IO)`, and offloads `spillCaptureToDisk`
  from `commitCapture` — the Done button stays responsive throughout
  multi-capture sequences and shows an inline `CircularProgressIndicator`
  while persistence is in flight.
- Embedded custom-camera demo gained an in-app settings sheet (gear icon,
  top-right of the camera). Sliders for detection thresholds, capture min /
  max, live-quality FPS; switches for every boolean knob; SharedPreferences-backed
  persistence across launches.

### v1.3.1
- Fix for an uncatchable native `SIGSEGV` in
  `com.google.ai.edge.litert.Model.nativeLoadAsset` that triggered when the
  TFLite asset was stored compressed in the APK, missing, or zero length.
  `NLLiteRTYoloDetector` now probes the asset with `AssetManager.openFd`
  first and, on failure, extracts the asset to `noBackupFilesDir` and loads
  it via the file-path overload.

### v1.3.0
- Relaxed guidance thresholds (perspective skew floor raised, angle-off
  warning relaxed) for less aggressive blocking during normal in-store
  motion. Android lint passes restored.

### v1.2.8
- Onboarding flow: same-barcode relookup is allowed after a completed
  attempt so partners can retake without restarting the session.

### v1.2.7
- Lint compatibility fix for product capture; no API change.

### v1.2.6
- Onboarding: partner-overridable operations lookup client and capture
  debug exports (frame dump for offline review).
- Demo: scrollable launcher on small devices, nav-bar inset respected on
  the product-capture back button.

### v1.2.5
- `NLNativeCaptureConfig` / `NLCustomCameraView` expose
  `showsSequenceCounterLabel` to toggle the on-screen sequence counter.

### v1.2.4
- New capture range controls: `allowManualFinish`, `minCapturesBeforeDone`,
  and `maxCaptures` plumbed through `NLNativeCaptureConfig` for bounded
  multi-capture flows with a Done button.
- iOS-camera parity work: tap-to-focus, lens-switcher hardening, tightened
  quality validation thresholds.

### v1.2.3
- `NLNativeCaptureConfig.cameraMode = AR | DEFAULT` lets partners pick
  between the ARKit/ARCore pipeline and the AVFoundation/CameraX 0.5×/1×
  lens-switcher path.
- `init` accepts `analyticsEnabled`, `sentryEnabled`, `sentryDsn` so partner
  apps can opt out of telemetry or point Sentry at their own project.
- Default validation thresholds (blur, glare, perspective) tightened.

### v1.2.2
- Internal: Android plugin integration handling refactor; no public API
  change.

### v1.2.1
- iOS camera-style UI parity polish, lens-switcher state machine
  hardening, demo Sentry auto-init disabled.

### v1.2.0
- Internal scaffolding for v1.2.x: capture range controls landed in
  v1.2.4, lens switcher in v1.2.4–v1.2.5, missions policy preset, retry +
  idempotency conformance fixture.

### v1.1.9 (baseline)
- No public API contract break.
- Default task routing config uses `taskUUID`.
- Recommended custom-camera shelf payload remains strict shelf guidance
  with `validationPreset = IOS_PARITY`.
- `liveQualityChecksEnabled` remains the key switch for pill / rotation /
  warning / error guidance behavior.
- `autoCloseAfterCapture = true` remains the recommended parity flow for
  single accepted captures.

## 3. Requirements
- `minSdk 26`
- JDK 17
- Kotlin 2.2 or later (the library is built with Kotlin 2.3; its class metadata needs a Kotlin compiler of 2.2 or later to read)

## 4. Install

```kotlin
// app/build.gradle.kts
dependencies {
    implementation(files("libs/neurolabs-android-sdk-v1.1.x.aar"))
}
```

If you consume a local `.aar`, include required runtime deps (Compose/CameraX/serialization/etc.) or use the provided integration gradle script from the Cordova plugin setup.

## 5. SDK Initialization + Warmup

```kotlin
import ai.neurolabs.sdk.core.*
import kotlinx.coroutines.launch

class MainApp : Application() {
    override fun onCreate() {
        super.onCreate()

        val config = NLConfiguration.production(
            apiKey = BuildConfig.NL_API_KEY,
            taskUUID = BuildConfig.NL_TASK_UUID,
            debugLogging = BuildConfig.DEBUG
        )

        NeurolabsSDKCore.configure(this, config)
    }
}

// e.g. in first Activity/VM
val sdk = NeurolabsSDKCore.shared ?: return
lifecycleScope.launch {
    sdk.initialize()   // the SDK's one detector, all_in_one
    sdk.waitForFullyLoaded()
}
```

**The detector is downloaded, not bundled (1.7.13+).** The SDK ships no model, so it adds about 6.5 MB to your app. Its one detector, `all_in_one` (YOLO11l-Seg at 960 px, 12 classes: SKUs, `sinc` multipacks, prices, promos, posters, gaps, every row type and `shelf_strip`), comes from the Operations API, per org, with the operations key (or auth provider) you already configure: a signed URL, a sha256-verified, resumable, cached 55.6 MB download. The SDK prefetches it at start-up, when the credential changes and when a capture session opens. The old model names (`NLBModel.tflite`, `yolo11l_seg_sam.tflite`, …) and every `NLYoloModelVariant` now mean `all_in_one`.

**The first launch needs network for detection.** Until the model is on the device, capture works without a detector: the shutter, the queue and the light/glare/contrast checks work, `waitForFullyLoaded()` returns, `modelPreparationState` stays `LOADING`, detection throws the retryable `DETECTOR_UNAVAILABLE`, and the capture screen shows "Detector downloading. You can still capture." (no boxes, no "Point at a shelf", no AR anchors). When the model lands it is swapped in mid-session. `NLDetectorModels.status(context)` gives the state and, after a failure, the failure and its code in `reason`, the same codes as iOS: `no_credentials`, `not_entitled`, `unknown_model`, `pin_mismatch`, `sha_mismatch` (an hour before the API is asked again) and `api_unavailable`, `download_failed` (60 s; `compile_failed` is iOS-only), plus `insufficient_storage` (no wait: the next capture session or `prefetch` asks again) and `load_failed` (a fresh copy that still will not load; not retried until the next launch). New operations credentials clear the wait. With no operations credential and no model on the device, the SDK does not fetch on its own and the status stays `NOT_DOWNLOADED` until a credential is set (1.7.14). To have it before the first session (on Wi-Fi, after the operations credential is set):

```kotlin
lifecycleScope.launch { NLDetectorModels.prefetch(context) }
```

**Keep the SDK's own download off cellular (1.7.16+).** By default the SDK downloads the detector on any network. Set `NLDetectorModels.prefetchPolicy = NLDetectorPrefetchNetworkPolicy.UNMETERED_ONLY` before `NeurolabsSDKCore.configure(...)` and its own downloads (start-up, credential change, a waiting `initialize`, a capture session opening) wait for an unmetered network (Wi-Fi, Ethernet; a carrier's temporarily unmetered network only with Data Saver off) and start by themselves when one becomes the default network. Meanwhile `status` is `NOT_DOWNLOADED` with `reason` `waiting_for_unmetered_network`, and the camera runs without a detector ("Detector unavailable. You can still capture."). An explicit `NLDetectorModels.prefetch(context)` ignores the policy, so call it when you do want the cellular download (for example when the rep opens the camera with no detector yet).

Allow `api.operations.neurolabs.ai` and `storage.googleapis.com` in any egress allowlist. The detector reads its input size and class order from the model, and live frames are sized to it. It costs about 2.25× the pixels per frame of a 640-px model, so check the live frame rate on your lowest-end device first.

**Fixture API v2 (1.7.28).** `sdk.operationsClient.outlets` gains
`listOutletFixtures`, `addOutletFixture`, `getFixture`,
`updateFixtureLocationNote`, `retireFixture`, `reactivateFixture`,
`replaceFixture`, `fixtureHistory`, `outletFixtureHistory`,
`listFixtureTypes` and `listFixturesUpdatedSince`;
`sdk.operationsClient.missions` gains `missionChecklist`. They return untyped
`NLJSON`.
- A fixture POST sends an `Idempotency-Key`. Pass your own UUID to reuse it
  across your own retries; without one the SDK generates one per call and
  reuses it across its internal retries only.
- These methods fail with `NLOperationsError`, as the v1 calls do. `BadRequest`
  and `Server` carry the server's `errorCode` and, on a 412, `currentVersion`;
  a 401, 403, 404 or 429 does not carry `errorCode`. A local validation
  failure is a `BadRequest` with `errorCode` `invalid_idempotency_key`,
  `invalid_if_match` or `invalid_request`, raised before anything is sent.
- `NLOperationsOutletsApi.addOutletSubsections` is deprecated in favour of
  `addOutletFixture` (unchanged, not removed).

**`Retry-After` on a 503 (1.7.28).** When an operations client call retries
a 503 that carries `Retry-After: <seconds>`, it waits at least that long,
capped at 60 s (`NLOperationsError.Server.retryAfterSeconds` carries the
header). Two retries can therefore hold one call about 120 s; cancel the
calling coroutine to stop it. A 429 keeps waiting the header's seconds,
uncapped.

## 6. Queue Management

```kotlin
val sdk = NeurolabsSDKCore.shared ?: return

// runtime queue behavior
sdk.setAutoSyncEnabled(true)
sdk.setWifiOnlyUploadsEnabled(false)
sdk.setDeletePhotosOnUploadSuccess(true)
sdk.setMaxQueueSize(200)
sdk.setUploadRetryCount(5)

// lifecycle actions
lifecycleScope.launch {
    sdk.flushQueue()
    sdk.retryFailedUploads()
}

val status = sdk.getQueueStatus()
println("pending=${status.pendingCount} failed=${status.failedCount}")
```

`retryFailedUploads()` gives failed photos a fresh cycle, except a mission refusal that cannot succeed as sent (`wrong_status`, `submission_mismatch`, `mission_not_found`, `invalid_subsection_name`, `invalid_subsection_id`, or any `not_claimed_by_*`); `flushQueue(force = true)` and `retryQueuedItems(ids)` still revive those. Since 1.7.20 a call within 60 s of the previous one does nothing, so a retry button or timer cannot reset every backoff; the SDK reports the calls hourly (`queue_manual_retry`).

**Scheduled maintenance (1.7.28).** While zia-operations is in maintenance
its writes answer `503` with `error_code: maintenance`. A queued photo that
gets this answer stays pending with `lastErrorCode == "UPLOAD_MAINTENANCE"`,
spends no retry, and is tried again after the server's `Retry-After` (2 to
60 s). Show it as waiting, not failed. After 24 h of deferral a maintenance
answer spends retries like any other failure, so a server stuck in
maintenance still ends FAILED, revivable as before. The events
`queue_upload_failed` and `upload_attempt_finished` carry
`reason: maintenance_wait` while it waits.

### Inspecting the queue at launch

After `configure()` the queue loads the records an earlier process left on disk in the background. Until that pass ends, `getQueuedItems()` can be empty or partial, and `removeQueuedItem(id)` or `clearUploadQueue()` can miss records that are still on disk. Before you inspect, withdraw or discard queued work at launch, wait for the pass:

```kotlin
import ai.neurolabs.sdk.core.awaitQueueHydrated

lifecycleScope.launch {
    sdk.awaitQueueHydrated() // the whole pass; returns at once once it has run
    sdk.getQueuedItems()
        .filter { it.sessionId == abandonedSessionId }
        .forEach { sdk.removeQueuedItem(it.id) }
}
```

- It returns once the whole pass has finished, also when the load failed (the queue then holds what it could read).
- A setter that rebuilds the queue (`setOperationsAuthApiKey`, `setOperationsBaseUrl`, `setMaxQueueSize`, `setUploadRetryCount`) starts a new pass; the call waits for the queue that is current when it returns.
- On an instance that was released (`release()`, or replaced by a `configure()` with a different configuration) it throws `IllegalStateException`. Call it on the instance `configure()` returned.

### Visits, owners and submits (1.7.15)

A host that tracks visits, or signs several users in on one device, can use these calls (see the 1.7.15 changelog entry for the full rules):

```kotlin
import ai.neurolabs.sdk.core.*

lifecycleScope.launch {
    // One queue per user and environment instead of per apiKey. Returns the new core;
    // set credentials on it. The previous owner's work stays on the device, untouched.
    val sdk = NeurolabsSDKCore.switchQueueOwner(context, config, "prod:$userId")

    // Asked once when a call is refused (409/403) because the mission's claim was lost.
    sdk.setOperationsReclaimHandler { missionId -> reclaimMission(missionId) }
    launch { sdk.submitEvents.collect { event -> /* NLSubmitEvent.Submitted / Abandoned */ } }

    sdk.openSession(sessionId)        // the orphan sweep never submits it on its own
    sdk.openOperationsSessions()      // at launch: stop or discard each open session
    sdk.queuedSessions()              // every session until its submit is confirmed
    sdk.owedSubmits()                 // submits the SDK still owes
    sdk.retryQueuedItems(listOf(id))  // retry chosen failed items only
    sdk.discardOperationsSession(sessionId) // or discardAllOperationsWork()
}
```

- Each queued photo carries `NLQueuedItem.missionId` (the session's mission, stamped at enqueue), `lastErrorCode` / `lastErrorMessage` and `bytesSent`.
- `clearUploadQueue()` drops queued items and notes and, since 1.7.20 (as on iOS), the uploaded-but-unsubmitted image ids with the submits still owed for them. It does not wait for uploads in flight; `discardAllOperationsWork` does (`discardOperationsSession` drops one visit).
- The embedded camera (`NLCustomCameraView`, `NLCaptureScreen`) takes `onCapture: ((CapturedImageData) -> Unit)?`, called once per photo as it joins the session; key copies by `captureId`.

### Kept photos and low storage (1.7.16)

The upload queue defaults to 150 photos. A host on the default can hold one full visit of 100 plus 50 of the next before `QUEUE_FULL`. Uploaded photos no longer take a `maxQueueSize` slot, in any mode. A host that keeps photos after upload (`setDeletePhotosOnUploadSuccess(false)`) or for a submit can bound them (see the 1.7.16 changelog entry for the full rules):

```kotlin
import ai.neurolabs.sdk.core.NLConfiguration

NLConfiguration.maxRetainedPhotos = 500        // default; a warning only, never refuses a capture
NLConfiguration.retainedPhotoExpiryDays = 14   // default null (off); photos kept for a submit never expire
```

- From 80% of `maxRetainedPhotos` the SDK calls `NeurolabsSDKDelegate.onRetainedPhotosHigh(retained, limit)` once per crossing. `NLQueueStatus.retainedCount` / `retainedBytes` report the kept photos.
- A new capture is refused with `NLCaptureErrorCodes.STORAGE_LOW` (retryable) when the queue's storage has under 500 MB free. It reaches the host through `onError` and the failed `onCaptureResult`, as `QUEUE_FULL` does.
- Since 1.7.20 the SDK's own camera asks the queue before it takes a photo: a photo that would be refused for `STORAGE_LOW` or `QUEUE_FULL` is not taken, the camera tells the rep why, and the host gets `onError` with no capture id (no failed `onCaptureResult`, since there is no photo).
- One session submits at most 100 photos, the server's limit. The capture that would be a session's 101st is refused before it is queued, with error code `VISIT_FULL` and the message "This visit already has 100 photos. Submit it before taking more." It reaches the host through `onError` and the failed `onCaptureResult`, as `QUEUE_FULL` does. The count covers the captures still in the queue and the photos uploaded but not yet submitted, so it survives a relaunch; a removed photo frees its place, and a submitted session starts again from zero. When a capture is refused with `VISIT_FULL`, submit the visit before taking more, or remove photos from it to free places. The 100 photos already taken are kept and submit normally. `VISIT_FULL` is a limit the rep reached, not an SDK error, so it is not reported to the SDK's error reporting.
- The SDK's own camera asks before the shutter: at 100 photos (queued, uploaded and not submitted, and the ones it still holds) the photo is not taken, the camera shows the same message (in Spanish: "Esta visita ya tiene 100 fotos. Envíala antes de tomar más."), and the host gets `onError` with `VISIT_FULL`. Automatic capture reports it once per camera session and then stops trying. After a relaunch the camera waits for the queue to load before it asks. Known limit: an enqueue on a queue manager that the SDK replaced (a re-init) before it finished loading counts only what that manager loaded, so a session already at 100 can take a 101st in that window.
- `NLQueueManager.enqueueSessionPayload` queues its captures in order and stops at the first refused one: that capture and every one after it are not queued, and the call throws (`VISIT_FULL` at the 101st).
- A host that builds its own submit (`NLOperationsMissionsApi.submitMission` with an `NLSubmitMissionRequest`, or `NLOperationsUploadClient.submitMission`) is sent as built: the server refuses more than 100 image ids or notes over 5,000 characters, so keep the request within both. `submitOperationsMission` is sent as given: the server refuses more than 100 image ids in one submit, so a host that passes its own list must keep it at 100 or fewer.
- Notes over 5,000 characters are left out of the SDK's own submit, never truncated. Notes are counted in UTF-16 code units. Whether notes are sent is decided once, when the submit body is built; a retry carries the same notes. Known limit: when the visit summary was also left out of `client_metadata` (over its size cap), the submit still goes with its photos, without the summary.

### Uploads after the app is backgrounded

The queue's WorkManager drain keeps uploading while the app's process lives, also in the background. After the process is killed, uploads resume when the host next initialises the SDK (for most apps, the next open). iOS differs: a flush there gets iOS's background grace period (about 30 s), then resumes on the next foreground.

### What reaches the backend

What the operations upload carries:
- Per capture: the JPEG (the full frame, sized by `maxImageDimension` / `imageCompressionQuality`), with its task and bay (`subsection_name`).
- Per capture, after the JPEG uploads: its capture metadata (capture contract v1, `PUT .../images/{imageId}/capture-metadata`), for captures the SDK camera took: shutter time, SDK/device/OS, camera mode, photo size, an EXIF subset (no GPS, no serial numbers), device attitude, camera intrinsics and, on the AR camera, its pose. The detector's boxes only with `sendDetectionsMetadata`. Location only with `NLConfiguration.captureGeolocation` AND a location permission your app declares (`ACCESS_FINE_LOCATION` or `ACCESS_COARSE_LOCATION`) and holds; the SDK declares none and never asks. The ARCore depth map only with `NLConfiguration.captureDepth`. Both default off. It goes up from its own retrying outbox and never holds up the photo or the submit. Your app reads the same record on `NLNativeCaptureResult.captureMetadata` and `CapturedImageData.captureMetadata`. An app that uploads the photos itself reads, with `NLCaptureMetadata.contractBody()` (UTF-8 bytes), exactly the body the SDK's queue would send for that capture. Location is in it only when the rep's recorded consent allowed it. Depth never is, as the depth reference exists only after the SDK's own depth upload. The app finds the same body as a file beside the photo at `CapturedImageData.captureMetadataFilePath` (`<image>.metadata.json`). Inside `onCapture` the file describes the photo as shot (or its crop) and equals `captureMetadata.contractBody()`. With `sendDetectionsMetadata` on, it lists the detector's boxes the photo was taken with. Copy it there with the photo. After `onCaptureComplete` it sits beside the committed photo and holds the committed record. The SDK deletes it where it deletes or moves the photo (retake, delete, crop, the teardown sweep, `releaseCapture`, `acknowledgeCaptures`, the 24-hour sweep). It does not follow a photo the SDK recovers after the process died. When the camera closes, the SDK deletes only that session's pending files, by capture id, never another session's. It is stored in the app's private storage: Android has no per-file protection class.
- Per session: the mission submit's `client_metadata.device_dedup` summary for a multi-bay session (section 8).

What stays on the device:
- The capture's detections always reach your app (`CapturedImageData.detections`, `onCapture`, the capture result); `sendDetectionsMetadata` decides only whether they are kept in the queue record and uploaded with the capture metadata.
- `enablePreviewCropping` trims only the review thumbnail, to the area the detections cover. The uploaded photo is always the full frame, as on iOS. Up to 1.7.17 Android uploaded the trimmed photo.
- AR session recordings (`.nlrec`, the AR component's recording API) are tooling for replay and calibration. They are not a capture output and are never uploaded.

## 7. Open Custom Camera (Native Capture UI)

```kotlin
import ai.neurolabs.sdk.models.*
import ai.neurolabs.sdk.ui.openNativeCaptureUI

val sessionId = UUID.randomUUID().toString()

val config = NLNativeCaptureConfig(
    guidanceMode = NLCaptureGuidanceMode.STRICT,
    validationPreset = NLValidationPreset.IOS_PARITY,
    confidenceThreshold = 0.25f,
    iouThreshold = 0.45f,
    maxCaptures = 5,
    allowManualFinish = true,
    minCapturesBeforeDone = 2,
    showsCapturedCountLabel = false,
    showAlignmentGuidance = true,
    enableValidation = true,
    autoCloseAfterCapture = true,
    showDetections = false,
    showCapturedRegions = false,
    liveQualityChecksEnabled = true,
    liveQualityTargetFps = 6
)

val options = NLNativeCaptureOptions(
    type = NLShelfType.SHELF,
    taskUUID = "<TASK_UUID_FOR_THIS_SESSION>",
    sendDetectionsMetadata = true,
    enablePreviewCropping = true,
    maxImageDimension = 1920,
    imageCompressionQuality = 0.85f
)

sdk.openNativeCaptureUI(
    context = this,
    sessionId = sessionId,
    config = config,
    options = options
)
```

Recommended capture payload notes:
- `liveQualityChecksEnabled = true` is the key for pill/rotation/warning/error guidance behavior.
- Keep `type = NLShelfType.SHELF` and `guidanceMode = NLCaptureGuidanceMode.STRICT` for full shelf guidance checks.
- Keep `showDetections = false` and `showCapturedRegions = false` to stay on the custom-camera guidance UI path.
- `guidanceMode = NLCaptureGuidanceMode.GUIDANCE` should only be used as a temporary fallback if a partner specifically needs looser Android behavior while a strict-guidance regression is being fixed.

### End-of-session review (1.7.16)

`finalReview = true` (on `NLNativeCaptureConfig` or `NLNativeCaptureOptions`, options first; or `NLCameraConfiguration.finalReview`) gives the default (non-AR) camera without a multi-bay plan one review at the end instead of a per-shot preview:

- Done, or the count where the session would end today (`maxCaptures`, the auto-close target, or the required count), opens "Review". A tap on a photo opens it with Crop, Delete and Previous / Next. Delete fires `onCaptureDeleted` with source `REVIEW`.
- Nothing is queued or uploaded before Confirm. The photos are staged on disk, so they survive the process being killed. Confirm queues the remaining photos in capture order, crops applied.
- Default `false`: every other session, and every host that does not set it, is unchanged.

### Embedded camera: shelf type (1.7.23)

`NLCustomCameraView`, and `NLCaptureActivity` opened from an
`NLCameraConfiguration`, keep an absent `shelfType` absent, as iOS does: with
no `maxCaptures` one photo completes the session, the strict "too similar"
reject is off, and the shelf overlay's distance, angle and panning cues do not
run ("Point at a shelf" still does). Set `shelfType = NLShelfType.SHELF` for
the shelf behaviour. `NLCaptureActivity` opened with an `NLNativeCaptureConfig`
still reads an absent type as a shelf.

### Embedded camera: who owns the photo files (1.7.19)

`NLCaptureActivity` / `openNativeCaptureUI` queue the photos themselves; nothing below applies to them. When you embed the camera (`NLCustomCameraView`, `NLCaptureScreen`), `onCaptureComplete` hands the session's photos to you:

- Each `CapturedImageData.imageFilePath` stays on disk after the camera leaves the composition. Read it, show it, or pass its bytes to `enqueueCapture` (which copies them into the upload queue) whenever you are ready, including after you have closed the camera.
- The files are yours from then on. Release them once you are done: `sdk.acknowledgeCaptures(sessionId)` for the whole session, or `sdk.releaseCapture(captureId)` one by one.
- Files you never release are deleted at the next SDK start or capture session once they are 24 hours old, so disk cannot leak.
- Photos the session discarded before `onCaptureComplete` (a retake, a deletion, ✕ before Done) are never delivered; the SDK deletes them.

```kotlin
NLCustomCameraView(
    sdk = sdk,
    sessionId = sessionId,
    onClose = { showCamera = false },
    onCaptureComplete = { captures ->
        showCamera = false                       // closing first is safe
        scope.launch(Dispatchers.IO) {
            captures.forEach { capture ->
                sdk.enqueueCapture(sessionId, capture.captureId, capture.resolveImageData(), capture.detections, NLCaptureContext())
            }
            sdk.acknowledgeCaptures(sessionId)   // done with the files
        }
    },
)
```

Before 1.7.19 the camera deleted these files when it left the composition, so a host that enqueued or read them after closing it lost the photos without an error.

### Embedded camera lifecycle (1.7.21)

- Leaving the composition (a navigation push, a tab switch) pauses the embedded camera: the camera closes and the session's photos stay. Coming back reopens the camera and the live checks. The session ends on close, Done, a new `sessionId`, or the Activity finishing.
- A configuration change (dark mode, font scale, multi-window, a fold) rebinds the camera to the recreated Activity, so the preview stays live.
- A camera that cannot start raises `onError` with `NLCaptureErrorCodes.CAMERA_UNAVAILABLE` once per session and tells the rep "The camera could not start. Another app may be using it."
- `CapturedImageData.validationResult` (`isAcceptable`, `overallScore`, `issues`) carries the quality verdict; null when nothing validated the capture. A strict failure never reaches `onCapture`.
- The SDK unbinds only its own CameraX use cases, so a camera your app runs (a barcode scanner, say) keeps running.

### Shelf framing and Retake recommended (1.7.28)

A still whose detections show the shelf badly framed carries one
`NLValidationIssue` of kind `SHELF_FRAMING_POOR`, severity ERROR. It fires
when the product boxes cover under 20% of the frame, when ten or more boxes
leave over 35% of the frame empty below the lowest, when the rows are rolled
8 degrees or more or converge 15 degrees or more, or, in the SDK cameras,
when the live shelf yaw read 12 degrees or more just before the shutter. The
SDK cameras judge the detector's last live run, at most 1.5 s old;
`NLImageProcessor.process(detect = true)` judges its own detections. Without
a fresh run or a ready detector it never fires.

- It never refuses the photo: `isAcceptable`, the score and the metrics are
  unchanged, so strict mode keeps it too.
- The capture review reads "Retake recommended" in red for a kept photo with
  an ERROR issue (it read "Acceptable - minor warnings"), and the toast names
  the issue ("Shelf not well framed, retake").
- Tune or turn it off on `NLValidationOptions`: `enableShelfFramingCheck`
  (true; false in `MINIMAL`), `shelfFramingMinAreaShare` (0.20),
  `shelfFramingMaxFloorShare` (0.35), `shelfFramingMinBoxesForFloor` (10),
  `shelfFramingMaxRollDegrees` (8.0), `shelfFramingMaxConvergenceDegrees`
  (15.0), `shelfFramingMaxLiveYawDegrees` (12.0).
- Custom copy: the template key `shelfFramingPoor` in `issueLabels` and
  `bannerMessages`. iOS has the same rule; it judges the still's own
  detections rather than the last live run.

### Offline chip (1.7.17)

The default and AR camera show a small chip while the upload queue sees no network: "Offline · uploads queued" (or "Offline" with nothing queued), and "Waiting for Wi-Fi · uploads queued" while Wi-Fi-only uploads hold photos on a metered network. It hides while the network is unknown and when the host uploads the photos itself (`uploadsEnabled = false`). It is informational only and never gates the shutter. On by default; turn it off with `NLCameraConfiguration(showsOfflineIndicator = false)`, or on the bridge with `showsOfflineIndicator` (`Boolean?`) on `NLNativeCaptureOptions` / `NLNativeCaptureConfig` (options, then config, then `true`).

### Model readiness rings (MR-1a, from v1.7.35)

The AR camera shows two small rings in its bottom-right corner, 8 dp above the shutter row. They tell the rep whether the product detector (D) and the product recogniser (E) are on the phone. A ring fills as its model downloads, pulses while the model is prepared, and hides 2 s after the model is ready. A ring that cannot get its model (for example `not_entitled` or `insufficient_storage`) turns red and stays until the SDK retries. TalkBack reads each ring's state. The rings are on the AR camera only; the standard camera keeps its detector chip. They never mirror with `leftHandedLayout` or a right-to-left layout, take no touches, and send nothing off the device. On by default; turn them off with `NLCameraConfiguration(showsModelReadinessRings = false)`, or on the bridge with `showsModelReadinessRings` (`Boolean?`) on `NLNativeCaptureConfig` (absent reads as `true`; config only, `NLNativeCaptureOptions` does not carry it). Same option and behaviour as iOS.

### AR boxes the live labels have not matched (1.7.17)

Under `arBoxStyle = NLARBoxStyle.HIGHLIGHT`, with `arLiveLabels` on and a ready recognition provider, a stable box that has been looked at and has no product name latched on it (no match, or every look below 0.6) is drawn in `arBoxUnmatchedColor` (`#RRGGBB`, default `#FACC15`) instead of `arBoxHighlightColor`. A box not looked at yet keeps the highlight colour. The key is on `NLCameraConfiguration` and, as `String?`, on `NLNativeCaptureConfig` / `NLNativeCaptureOptions` (options, then config, then the default). Nothing changes while `arLiveLabels` is off.

With recognition off there are no product names or unmatched colour, and a box is told apart from its neighbours by its position, not by which product it is: two identical facings that touch can be harder to keep apart. From 1.7.18 appearance helps there; see the next subsection.

### AR box identity with recognition off (1.7.18)

With on-device recognition off, the AR overlay tells touching boxes apart by appearance as well as position. `CaptureScreenConfig.arAppearanceWithoutRecognition` (default `true`; `Boolean?` of the same name on `NLNativeCaptureConfig` / `NLNativeCaptureOptions`, options, then config, then `true`) uses the same ConvNeXt model as recognition, downloaded for appearance only through `GET /v1/device-models` for an org Operations grants it to (on-device recognition on, or the org's `ar_appearance_embedder` flag), and a colour histogram until the model is on the device, if it cannot be fetched, or for any other org. `NLDetectorModels.prefetchPolicy` applies to the download. Only the AR camera starts it; the default camera never does.

### Full-resolution AR stills (1.7.18, experimental)

`arHighResolutionStills = true` (on `CaptureScreenConfig` and `NLCameraConfiguration`; `Boolean?` on the bridge types, then `false`) takes each AR photo as a JPEG still of up to 4032 px through ARCore's Shared Camera, beside tracking, instead of ARCore's CPU image (about 2.1 MP). The org's `sdkCapture.arHighResolutionStills = false` vetoes it. It needs API 29+ and a Shared Camera session the phone accepts; anything else, and any failure at capture time, keeps the CPU image for that photo, so a capture never fails because of it. Two failed stills in a row switch it off for the session. Off by default until the device spike passes.

Names for the live labels come from `NLCameraConfiguration.productDetailsSource` (an `NLProductDetailsResolver`). It is in-process only, never in the bridge's JSON: it reaches `NLCustomCameraView(cameraConfiguration = …)` and `NLCaptureActivity.open` / `createIntent(context, sessionId, cameraConfiguration)`. (iOS sets the same source on `NeurolabsSDKCore.productDetailsSource` for `openNativeCaptureUI`.)

### Live labels: the recognition provider and default names (1.7.25, experimental)

`arLiveLabels` stays off by default and experimental.

- **Which provider labels.** The live labels run the SDK's recognition provider (the one `NLRecognitionBootstrap.start` installs, or yours from `setRecognitionProvider`), and stop while the organisation's on-device recognition switch is off. They never use the AR appearance fallback (the colour histogram or the appearance-only embedder), which cannot name a product. So with no recognition provider there are no labels and no box turns `arBoxUnmatchedColor`. A provider that recognises but cannot embed still labels. This is iOS's rule; before 1.7.25 Android ran the labels on the appearance provider.
- **Names without a `productDetailsSource`.** When the camera configuration has no `productDetailsSource`, the SDK names the matched catalog UUIDs itself, for the live labels and "On this shelf":
  - It asks `GET /v1/catalog-items?canonical_uuids=` on the operations host, at most 100 UUIDs a request, with the SDK's own operations credential (the API key, or your `setOperationsAuthProvider` bearer). The request never leaves the operations origin; a redirect to another host drops the credential.
  - It keeps the names on the device: names only (no brand, image URL or barcode), in `noBackupFilesDir/nl-product-names/`, one file per organisation credential, named by a salted hash of the operations host and the API key (or, with an auth provider, the identity you pass to `setStoreContextIdentity`). With an auth provider and no identity, names stay in memory for that credential only.
  - A name is used for 7 days, then asked again. Offline, the last known name is used for up to 30 days. A product with no name shows no label text; the SDK never guesses. At most 5,000 names a credential, least recently used first out.
  - "On this shelf" gets names only from this source; brands read "Unknown brand" unless your own source supplies them.
- **Your source wins.** A `productDetailsSource` you set is always used instead. To turn the default off (no requests, nothing kept), set `sdk.defaultProductNamesEnabled = false` before opening the camera (it is read when the camera opens) (Java: `NLDefaultProductNamesKt.setDefaultProductNamesEnabled(sdk, false)`). iOS: `NeurolabsSDKCore.defaultProductNamesEnabled`.

### Tap a product to name it (1.7.30, experimental)

`NLCameraConfiguration(arTapToName = true)` (also `CaptureScreenConfig.arTapToName`;
`Boolean?` of the same name on `NLNativeCaptureConfig` / `NLNativeCaptureOptions`,
options, then config, then `false`) lets a rep tap a settled product dot or box
on the AR camera to see a small card naming it, from a close look at that
product. It is off by default and experimental, and nothing runs per frame: the
look happens once, on the tap, and without a tap the camera does no extra work.
With the flag off a tap does nothing.

The card, placed once where the rep tapped, says one of:

- the name and "NN% match";
- "Not sure: X or Y" with "Step closer", when two catalogue items are too close
  to call;
- "Not recognised", with the closest item when it is below the review floor of
  0.5;
- "The product is out of view", when the product left the picture while the look
  was pending;
- "Could not get a close look", when the look takes longer than its budgets.

It needs a ready recognition provider and stops while the organisation's
on-device recognition switch is off, on a critically hot phone, and while a
shutter's photo is on its way. Price tags, promos and posters are never named.
A tap away from the products closes the card and does nothing else (Android has
no AR tap-to-focus). The behaviour ships in the same release as the flag; same
name and bridge key as iOS `NLCameraConfiguration.arTapToName`.

### AR walks: detector, track budget and the mode chooser (1.7.24)

- **The walk waits for the detector.** On an AR multi-bay session with live
  detection, capture (auto and manual) is held under "Getting ready...
  Loading the product detector" until the live detector has loaded, for 45 s
  at most. After that, or at once when the detector cannot load, the walk
  goes on with "Detector unavailable. You can still capture."
- **Long walks stay inside the track budget.** A settled facing whose whole
  footprint is out of view is archived, not kept live, and comes back under
  its old id when the camera returns. Price tags, promos and posters get at
  most 64 of the 256 live tracks. Archived facings still count: under `V1`
  the finish counts them next to the live anchors, so `ar_anchor_counts`
  reads higher on long walks than in 1.7.23. The live "~ N products" chip
  reads higher too, because births are no longer refused and more facings
  turn solid. A facing seen square on turns solid after one press.
- **A continuous preset runs continuous.** A Guided / Auto pick from the
  chooser applies only while the host asks for the capture mode it was made
  under. A pick stored by an earlier version applies to nothing, so reps see
  the chooser once more after the update.
- No API change.

### Live KPI rings (1.7.24, experimental)

`arLiveKPIRings = true` (on `NLCameraConfiguration` and `CaptureScreenConfig`;
`Boolean?` on `NLNativeCaptureConfig` / `NLNativeCaptureOptions`, options,
then config, then `false`) shows three small rings under the AR multi-bay
camera's status chip: the SKU facings counted so far, filled by the share that
has settled; the gaps seen in the captured bays; and price tags per facing, as
a percentage. They are estimates from what the overlay already tracks, at
about 2 Hz; no KPI engine runs while capturing. They hide while the guidance
dock is amber or red and during a review, and TalkBack reads them as one
element.

### AR product dots (1.7.29, experimental)

`arProductMarkers = NLARProductMarkerStyle.DOTS` (on `NLCameraConfiguration`
and `CaptureScreenConfig`; `BOXES` is the default) draws one small dot per
product at its centre on the AR camera instead of a box. A product still
settling is a faint small white dot, a settled one a larger white dot, one
inside a photo already taken turns orange with a dark hairline, and one the
live labels looked at but could not name (`arLiveLabels`) is a hollow ring;
each state differs in size or shape, not only in colour. At most the 64 dots
nearest the screen centre are drawn. Dots replace the boxes (`arBoxStyle` has
no effect with dots); coverage, counts and the live labels are unchanged. New
dots and dots turning orange pop in; with animations off (the system's
animator duration scale at 0) they appear at once, and when the phone runs hot
(thermal status severe or worse) the pop is dropped.

On the bridge the key is `arProductMarkers` (`"boxes"` or `"dots"`, the iOS
values) on `NLNativeCaptureConfig` and `NLNativeCaptureOptions`: options, then
config, then boxes. An unknown or non-string value is ignored and falls
through to the next level instead of failing the config. Same name and values
as iOS `NLCameraConfiguration.arProductMarkers`.

### Capture dump (debug, experimental, from v1.7.36)

A debug tool for collecting photos with depth and camera pose. Set
`NLSDKDebug.captureDumpDirectory` to a folder your app owns before the camera
opens; every AR photo then writes one folder there. Leave it `null` in
production builds: nothing is written and nothing changes. Set
`NLSDKDebug.captureDumpIncludesDepth = false` to keep the dot camera's session
exactly as in production; its folders then have no depth files. The folders
hold unblurred photos: choosing the location, how long they are kept and who
can read them is the host's job. The SDK never deletes a complete folder. A
folder without `capture.json` is incomplete and should be skipped. The format
is the one the iOS SDK writes (`nl-capture-dump/1`); the Android differences
are: `platform` is `"android"`; depth comes from ARCore (motion, or a depth
sensor), in metres, with 0 meaning no estimate; confidence is 0 to 255 and
exists for the raw plane only; depth planes belong to the video frame;
`photo.jpg` is the camera's own JPEG. Experimental: the camera-axis convention
has not been confirmed against iOS on a phone, and depth from motion has not
been measured for range or noise.

On Android, a dot dump's `blur` and the still's exposure are written only while a session recording also runs; `device_motion` is always null; and a photo that never reaches the session (a strict similar-shot reject, or a dot photo with no verdict) writes no folder.

### Theming the SDK screens (1.7.30)

`ai.neurolabs.sdk.ui.theme.NLTheme` holds the SDK's design tokens (ARGB
colours, dp radii and spacing, the `NLTypeRole` type ramp in sp); its default
is the ZIA Lens v3 design system, with Geist, Geist Mono and Plus Jakarta Sans
used only when your app ships them as font resources (`geist_regular`, …,
`plus_jakarta_sans_bold`). `NLTheme.neutral` is the look from before Lens v3:
the LNS-102 camera look on the AR capture chrome and the dark review. Assign a
new theme to `NLTheme.current` once at setup (for example
`NLTheme.current = NLTheme.neutral.copy { tint = myColor }`) and never mutate
`current` in place. A reassignment takes effect for SDK screens presented
after it; a screen already showing is not recomposed by it (as on iOS, where
`NLTheme.current` is not observed either).

`NLTheme` arrived in v1.7.29, when no screen read it. From v1.7.30 the AR
screens do. The AR capture chrome draws the Lens v3 look by default: the
`surfaceCamera` plate, the one orange CTA with ink text, orange progress and
in-position, Lucide line glyphs and the theme's faces; under `NLTheme.neutral`
it keeps the LNS-102 camera (the `#101215` plate, cyan progress, green ready,
the white capsule Done and the previous radii). "Review shelf" (walk and
puzzle) and the bay pager it opens draw Lens's light "Review the photos" page
by default (Ghost White ground, surface cards, ink text, Submit as the one
orange button, outlined secondary buttons); under `NLTheme.neutral` they keep
the dark review. The standard (non-AR) camera and its final review keep their
own look either way.

**Fonts come from the host.** The SDK ships no font files. It looks up font
resources in your app by these exact names and uses a face only if it finds it
(otherwise the system face stands in): `geist_regular`, `geist_medium`,
`geist_semibold`, `geist_bold` (Geist 400/500/600/700), `geist_mono_regular`,
`geist_mono_medium`, `geist_mono_semibold` (Geist Mono 400/500/600) and
`plus_jakarta_sans_bold` (Plus Jakarta Sans 700). Put the `.ttf` files in
`res/font/` under those names. The demo app does exactly this: see
`demo/src/main/res/font/`, with the families' SIL OFL 1.1 licences in
`demo/src/main/assets/fonts/`. Keep each family's licence with the fonts you
ship.

## 8. Multi-Bay Capture (Long Shelves)

Multi-bay capture handles shelves too long for a single photo: the user side-steps along the shelf and captures one overlapping photo per bay, the SDK guides the side-step, dedups the overlap on device, and reports merged product counts across bays in a single session result.

Enable it by setting `multiBay` on the capture config (`null` = feature off, the default):

```kotlin
import ai.neurolabs.sdk.models.*
import ai.neurolabs.sdk.multibay.NLMultiBayOptions
import ai.neurolabs.sdk.ui.openNativeCaptureUI

val config = NLNativeCaptureConfig(
    guidanceMode = NLCaptureGuidanceMode.STRICT,
    multiBay = NLMultiBayOptions(
        minBays = 2,                   // minimum bays before the session can finish (default 1)
        maxBays = 4,                   // maximum bays per session (default 8; cap 20, or 30 for a continuous AR sweep)
        targetOverlapFraction = 0.30,  // fraction of the previous bay kept visible (default 0.30)
        minDetectionConfidence = 0.5,  // confidence floor for merge/count participation (default 0.5)
        onDeviceDedup = true,          // run overlap dedup at session finish (default true)
        generatePreview = true,        // compose the display-only stitched preview (default true)
        previewMaxDimension = 2048     // preview long-edge cap (default 2048, clamped 512..4096)
    )
)

sdk.openNativeCaptureUI(
    context = this,
    sessionId = sessionId,
    config = config
)
```

The same `multiBay` field exists on `NLCameraConfiguration` for the custom-camera config path, and on the WebView/Cordova bridge payload (camelCase field names identical across iOS, Android, and Cordova; absent fields take the defaults above).

The bay cap follows the mode the session runs, whatever the host's default `captureMode` and whatever the rep picks on the entry chooser (from v1.7.30). On the AR camera a Guided session may plan up to `NLMultiBayOptions.MAX_SUPPORTED_BAYS` (20 from v1.7.27; 8 before), and an Auto (`NLCaptureMode.CONTINUOUS`) or Puzzle (`NLCaptureMode.PUZZLE`, from v1.7.29) session up to `NLMultiBayOptions.MAX_SUPPORTED_CONTINUOUS_BAYS` (30). The standard (default) camera is 20 for every mode, and so is an Auto or Puzzle session that falls back to CameraX. The entry gate resolves your request for the picked mode: an Auto pick under a guided default runs the `maxBays` you asked for, up to 30, and a Guided pick under a continuous default runs 20. Before v1.7.30 an Auto pick under a guided default kept the guided 20. A value outside the cap is clamped and logged when the camera opens. From v1.7.17 the WebView bridge resolves `maxBays` the same way; in v1.7.16 it clamped to 8 on every mode. Cordova's `NLCaptureActivity` launch already followed the mode in v1.7.16.

**Long guided walks (v1.7.27).** A guided (shutter) walk, and any session on the default camera, may plan up to `NLMultiBayOptions.MAX_SUPPORTED_BAYS` (20; 8 before v1.7.27); the default stays 8. A 10 m shelf is about 10–14 bays. The cost of a long walk does not grow with the ceiling: past 8 bays the finish-time dedup decodes each bay smaller so its working set stays at the 8-bay budget, and the AR "Review shelf" pages through segments of up to 8 bays (20 → 7 + 7 + 6), as for a long continuous sweep. `previewImageData` is still the one panorama, so past 8 bays treat it as a thumbnail (about 205 px a bay at 20). The bridge resolves the same 20. Hosts that asked for 9–20 bays on a guided or default-camera session were clamped to 8 and now get that many: check your plan if you relied on the clamp. `MAX_SUPPORTED_BAYS` is a `const val`, inlined where you read it: recompile against v1.7.27 to see 20.

```kotlin
val options = NLMultiBayOptions(minBays = 2, maxBays = 20) // guided: up to 20
```

### Dot mode (`NLCaptureMode.DOT`, experimental; the mode from v1.7.35, on by default from v1.7.36)

`NLCaptureMode.DOT` (wire name `"dot"`) is the dot camera, as on iOS. It is experimental: expect changes in any release. On `NLNativeCameraMode.AR` with ARCore running, a session that asks for `DOT` runs it. The first photo sets a shelf plane, and each photo's detections become dots on it, one per facing, counted once across photos. A session takes at most 20 photos, fewer when the visit has used most of its 100: set `photosUsedInVisit` to the photos it has already used. There is no SDK review screen: Done returns the result straight away, with `NLMultiBayResult.layout == NLMultiBayLayout.DOT` (the submit summary and the bridge payload still say `"puzzle"` until the backend reads the dot layout). A photo the detector judges "No shelf found" or "Too far" is dropped: the card and the warning haptic still show, and the photo leaves the session, its count, the thumbnail stack and Done's result, and its files are deleted from the phone. You hear its `onCapture` first and then one `onCaptureDeleted` with source `NLCaptureDeletionSource.RETAKE`; drop the photo from your own list, as for any retake. A photo taken while the detector is still warming up is kept, unmarked, so `NLMultiBayResult.retakeMarkedCaptureIds` is always empty in a dot session (the field is kept for compatibility). The dot camera draws no yellow or red edge glow, no starting sparkle and no plane grid, and its live preview covers the screen at the camera frame's aspect, centred, with its sides clipped (the photo is still the whole frame). On the AR camera, Done is always shown, whatever `allowManualFinish` and `showsSequenceCounterLabel` say, and the session never ends on its photo count. A dot session asks ARCore for its Shared Camera for the stills, even when `arHighResolutionStills` is off.

The submit supports 100 homographies, segments, bay-order entries, links and tiles, and 99 seams.
`client_metadata` is capped at 98,304 bytes, with an 8,192-byte safety margin: the effective cap is
90,112 bytes. Over it, the SDK drops the tiles first, then `device_kpis`, then the summary (`device_dedup`).
A homography, link or tile rect number that is not finite or has an absolute value of 10,000,000 or more
rejects only the summary: the submit still goes with the key and `device_kpis` if they fit, and
the notes only when they are 5,000 characters or fewer (longer notes are left out, so a rejected summary over that size is sent nowhere and the submit still succeeds).
The stitched realogram stays capped at 512 KiB (524,288 bytes) and trims slots to fit.

Host fields on `NLCameraConfiguration`: `photosUsedInVisit` (default 0), `captureBrands` (the brand names shown at the top, empty by default) and `onCaptureHelpRequested` (set it and the camera shows a "?" button that calls it; present your own help; in-process only). On the WebView bridge, `NLNativeCaptureConfig` carries `photosUsedInVisit`, `captureBrands` and `captureHelpEnabled`, `NeurolabsSDKCore.onCaptureHelpRequested` is called with the session id when the rep taps "?", and `NLNativeMultiBayResultSummary.retakeMarkedCaptureIds` is present for a dot result only, and always empty today. The Cordova plugin does not send the keys yet. The entry chooser never offers `DOT` or replaces it. A host with an exhaustive `when` over `NLCaptureMode` or `NLMultiBayLayout` needs a branch for `DOT`.

Where it does not run as dot: on the default camera it runs as Guided under your own Done rule, and when the AR camera falls back to CameraX (a phone without ARCore, or ARCore failing to start) it runs as Guided with Done still shown. Neither case emits an event: v1.7.35 ran every `DOT` request as Guided and emitted `capture_mode_fallback` once, and that event is removed.


### "Review shelf" for long sweeps and "On this shelf" (1.7.17)

- Past 8 bays the AR flow's review shows the shelf as pages of consecutive bays (9 → 5 + 4, 30 → 8 + 8 + 7 + 7), each stitched when the rep turns to it, with Previous / Next and a swipe. Up to 8 bays nothing changes, and `NLMultiBayResult.previewImageData` is still the one panorama.
- The same review lists the walk's facings by brand, with each brand's share of the recognised products, and by SKU. A facing counts as recognised at a match of 0.6 or more. It needs on-device recognition (section 11). Names come from your `productDetailsSource`, else from the SDK's default names (1.7.25, names only, so brands read "Unknown brand"); without recognition it shows the product total only.
- No API change.

Reading merged results:
- Activity Result / bridge: `NLNativeCaptureResultPayload.multiBay` (`NLNativeMultiBayResultSummary?`, null unless the session ran multi-bay) carries `countsByLabel: Map<String, Int>`, `baysCount`, `dedupTrusted`, and `previewImageFileUri`. A puzzle session adds `layout` (`"puzzle"`) and `tiles` (`[{captureId, rect: [minU, maxU, minV, maxV] | null, trusted}]`, `rect` in metres on the shelf plane), set together and both absent for a walk (v1.7.29). The summary also carries the optional `realogram` (`NLStitchedRealogram` with camelCase keys: `version`, `coordinateSpace`, `sdkVersion`, `bays`, `shelves[{shelfIndex, rows[{rowIndex, slots[{slotIndex, xMin, yMin, xMax, yMax, bayIndex, detectorClass, trackId, productId, stackIndex, score}]}]}]`, `truncated`, `omittedProductCount`) and `segments` (`[{fromBay, toBay, trusted, countsByLabel}]`), each left out when the SDK built none. The realogram never crosses Binder: the WebView bridge carries it inline, while the Activity result carries `realogramFileUri` instead, a `file://` URI to `<cacheDir>/neurolabs/realogram-<sessionId>.json` holding the same JSON. Read it, then delete it; the SDK deletes any left older than 24 h at init.
- Bridge: `arAppearanceWithoutRecognition` (`Boolean?`) on `NLNativeCaptureOptions` / `NLNativeCaptureConfig` resolves options, then config, then `true`, into `CaptureScreenConfig.arAppearanceWithoutRecognition`. `arHighResolutionStills` (`Boolean?`) resolves the same way, then `false`.
- Compose: `NLCaptureScreen` / `NLCustomCameraView` accept an `onMultiBayResult: ((NLMultiBayResult) -> Unit)?` callback delivering the full result — `bays: List<NLBaySummary>`, `mergedProducts: List<NLMergedProduct>` (one entry per physical product instance after cross-bay dedup), `countsByLabel`, the stitched preview (`previewImageData`), and `dedupTrusted`.
- `NLMergedProduct.sourceDetectionIds` (`Map<String, List<String>>`, capture id to the ids of that capture's detections merged into the product, the representative's own included) holds the same ids as the recognition result's `detections[].detectionId`, so you can map per-photo recognition onto unique facings. Additive.
- `NLMultiBayResult.layout` (`NLMultiBayLayout`: `WALK` or `PUZZLE`) says how the session's photos sit on the shelf, and `tiles` (`List<NLMultiBayTile>`: `captureId`, `rect`, `trusted`) lists a puzzle session's photos with where each landed on the shelf plane (`NLPlaneRect`, metres; null when it could not be placed). A walk reads `WALK` with no tiles. A trusted puzzle's `realogram` lays the tiles where the plane put them, stacked rows above each other. Additive.
- Use `NLMultiBayResult.productCount` for a product tally — it sums only `sku_single` + `sku_multipack`; `countsByLabel` also carries price/promo/poster buckets, so summing every label over-counts products.
- `countsByLabel` (`counts_by_label` on the wire) is keyed by detector class (`sku_single`, `sku_multipack`, price tag, promo, poster), not by product or SKU. Shelf, row and slot positions are in `NLMultiBayResult.realogram` (`NLStitchedRealogram`).

Meaning of `dedupTrusted`:
- `true` — counts and `mergedProducts` are on-device deduped: each physical product instance is counted once across overlapping bays.
- `false` — an adjacent-pair alignment broke, the dedup timed out, or `onDeviceDedup` was disabled; counts are then the per-bay sum (an upper bound), not a deduped count.

### Segments and the stitched realogram (1.7.18)

- A broken link between two adjacent bays no longer leaves every later bay unmerged: it starts a new segment, and the dedup runs inside each run of linked bays. `NLMultiBayResult.segments` (`NLDedupSegment`: `fromBay`, `toBay`, `trusted`, `countsByLabel`) lists them. `dedupTrusted` is still true only for one trusted segment. When every segment is trusted and they tile the walk, the submit sends `client_metadata.device_dedup` v2 (`version: 2`, `segments`); otherwise v1. "Review shelf" marks each broken link.
- `NLMultiBayResult.realogram` (`NLStitchedRealogram`) groups the walk's merged products into shelves, rows and slots in the first bay's frame, by geometry alone, so it exists with recognition off. SDK-managed flows send it as the mission submit's top-level `realogram`; a custom capture UI's `submitNotesJSON()` never carries it. Older backends ignore it.

### Registration, retakes and the shelf's bay order (1.7.19)

- Adjacent bays register with a full homography (rotation, scale and perspective), as on iOS, so a rep who turns, steps in or tilts between bays keeps the link. `ref_homographies` keep their shape. Registration has a 1.5 s share of the merge's 4 s timeout: on a slow phone a long walk breaks its last links instead of losing the whole merge, and "Review shelf" marks such a break "Bay N not linked — split here to keep up".
- A link that broke because the photos did not register is marked "Couldn't link bay N — retake it to join", with "Retake bay N". The camera opens with a "Retaking bay N" banner; the next photo replaces bay N in place (same bay index) and the review merges again. A retake is offered only while the session still holds the bay: a bay already handed to the upload queue cannot be replaced.
- A walk that folds back across a broken link (the next bay revisits an earlier one, within 0.75 m by AR position) is registered to that earlier bay, so its products count once. CameraX walks, which have no AR positions, make no attempt.
- A split walk's `device_dedup` v2 also sends `seams` (one per break, with the device's bound on products counted on both sides) and, with them, `links`. Every multi-bay submit whose bays have their spatial inputs sends `bay_order`, v1 or v2 (the bays left to right on the shelf; bay indexes everywhere else keep their capture order). The bays reach the merge and the submit in capture order (before 1.7.19, parallel commits could shuffle them).

Upload semantics:
- Each bay photo uploads as a normal capture through the operations queue (resumable mission flow, one image per capture).
- On `stopSession` the mission submit attaches a compact merge summary (`{bays, counts_by_label, dedup_trusted, ref_homographies, sdk_version}`) as structured `client_metadata.device_dedup` plus, transitionally, a `notes` duplicate for older backends. The backend stores the summary and serves `counts_by_label` only when `dedup_trusted` is true. It does not re-dedup from `ref_homographies` today.
- SDK-managed capture flows record that summary automatically. Only hosts presenting their own custom capture UI must pass `NLMultiBayResult.submitNotesJSON()` to `sdk.setMultiBaySubmitNotes(notes, sessionId)` before `stopSession`.

Config-only mode:
- There is no partner-facing in-camera mode toggle. The Single ↔ Multi-bay capture-mode chip and sheet are internal demo/debug chrome gated behind `NLSDKDebug.internalCameraToolsEnabled` (default `false`; never enable it in partner builds). Partners control the mode purely via configuration: `multiBay` set = multi-bay session, `multiBay = null` = single-bay session — programmatic `multiBay` configuration is unaffected by the gate.
- The Neurolabs demo app enables that chrome only in local debug builds; Firebase/release demo builds default to single-bay exactly like partner builds. The multi-bay feature itself is fully available in all builds via configuration — only the demo defaults changed.

### Count source and "On this shelf" (1.7.24)

- `multiBayCountSource` (experimental; on `NLCameraConfiguration` and
  `CaptureScreenConfig`, and as a nullable field on `NLNativeCaptureConfig` /
  `NLNativeCaptureOptions`, options, then config, then `AGGREGATOR`) picks the
  count an AR multi-bay result serves. `AGGREGATOR`, the default, changes
  nothing. `AR_TRACKLETS` on the AR camera serves the AR tracklet count:
  `countsByLabel`, `productCount` and the new `perBayCountsByLabel` hold every
  facing counted once by world identity. The aggregator always runs:
  `NLMultiBayResult.aggregatorCountsByLabel` / `aggregatorProductCount` hold
  its counts, and `countSource` says which served. The result falls back to
  the aggregator when there is no AR count, or when the AR count has no SKU
  facing and the aggregator has some.
- The submit keeps the aggregator's `counts_by_label` in both modes. Under
  `AR_TRACKLETS`, `ar_anchor_counts` adds `count_source: "ar_tracklets"`, and
  `NLNativeMultiBayResultSummary` adds `countSource` and
  `aggregatorCountsByLabel`. On the bridge an unknown value reads as absent
  (wire names `aggregator`, `ar_tracklets`).
- When recognition ran and matched no facing at or above the floor, "On this
  shelf" ends with "No catalogue matches", "0 of N facings recognised" and "The
  catalogue may not cover the products in this store." While the merge still
  counts, it says "Counting products...".

## 9. Post-Processing Hooks
Use Activity Result API and process captures when camera returns.

```kotlin
private val captureLauncher = registerForActivityResult(
    NLCaptureActivity.Contract()
) { result ->
    when (result) {
        is NLCaptureActivityResult.Success -> {
            // capture metadata is in result.payload
            val count = result.payload.captures.size
            Log.d("NLB", "camera returned with $count captures")
        }
        is NLCaptureActivityResult.Cancelled -> {
            Log.d("NLB", "camera cancelled")
        }
        is NLCaptureActivityResult.Error -> {
            Log.e("NLB", "camera error: ${result.error.message}")
        }
    }
}
```

## 10. Delegate/Event Callbacks

```kotlin
sdk.delegate = object : NeurolabsSDKDelegate {
    override fun onCaptureResult(result: NLNativeCaptureResult, captureId: String, sessionId: String) {}
    override fun onError(error: NLError, sessionId: String?, messageId: String?) {}
    override fun onQueueStatusChange(status: NLQueueStatus) {}
    override fun onLoadingProgress(progress: NLLoadingProgress) {}
    override fun onQueueItemEnqueued(item: NLQueuedItem) {}
    override fun onUploadSucceeded(item: NLQueuedItem) {}
    override fun onUploadFailed(item: NLQueuedItem, error: NLError) {}
}
```

### Product-capture camera failures (1.7.26)

`NLProductCaptureCameraHost` has an overload with `onCameraFailure`. Use it to learn why the camera could not run, instead of showing a black card. The overload without it keeps its signature and runs the same checks with a no-op callback: it does not bind without the `CAMERA` permission, and it binds when the permission is granted later.

```kotlin
var hostKey by remember { mutableIntStateOf(0) }
var failure by remember { mutableStateOf<NLProductCaptureCameraFailure?>(null) }

key(hostKey) {
    NLProductCaptureCameraHost(
        scanningEnabled = true,
        videoModeActive = false,
        videoConfig = NLProductCaptureVideoConfig(),
        onVideoProgress = { _, _ -> },
        onVideoReady = { _, _, _, _, _ -> },
        onVideoError = {},
        onCameraFailure = { failure = it },
        onBarcodeScanned = { scan -> /* ... */ },
    )
}

failure?.let { current ->
    // Show your own copy by current.reason.
    if (current.retryable) {
        Button(onClick = { failure = null; hostKey++ }) { Text("Try again") }
    }
}
```

| `reason` | When | `retryable` |
|---|---|---|
| `PERMISSION_DENIED` | No `CAMERA` permission (the SDK does not bind without it; ask for it first), or a device policy disables the camera. | no: send the user to Settings |
| `CAMERA_IN_USE` | Another app holds the camera, or too many cameras are open, and the camera has not opened within 10 s while CameraX retried. | yes |
| `CAMERA_UNAVAILABLE` | No back camera, or the camera hardware or session failed. | yes |
| `CONFIGURATION_INVALID` | CameraX refused the setup: the lifecycle had ended, your own CameraX use cases or `CameraXConfig` conflict with the SDK's, or the device cannot stream the combination. | no: fix the integration |

- The callback runs on the main thread. Each reason is reported once until the camera opens again.
- A busy camera (`CAMERA_IN_USE`, or another error CameraX retries) is reported only if the camera has not opened within 10 s. Any other error is reported at once.
- Ask for the `CAMERA` permission yourself. Without it the SDK does not bind and reports `PERMISSION_DENIED`; once the permission is granted and the activity resumes, it binds.
- `NLProductCaptureFlow` puts the failure's `message` in its state's `message`.
- To try again, recreate the host (a new `key`). Leaving composition unbinds exactly what that host bound.
- `message` is fixed English copy for logs. It never carries an exception's text.
- None of these failures is sent to the SDK's Sentry project: each is a device, user or integration condition.
- A recording that fails still reports through `onVideoError` only.

## 11. On-Device Recognition (v1.7.1)

Per-account, config-gated: your operations API key resolves YOUR org's
recognition config and vector dataset — enabling an account is a backend
flip, no app change. Every stage degrades gracefully; capture is never
blocked by recognition.

```kotlin
import ai.neurolabs.sdk.recognition.NLRecognitionBootstrap

val bootstrap = NLRecognitionBootstrap(
    context,
    NLRecognitionBootstrap.Configuration(
        operationsApiKey = "<your operations key>",
        operationsBaseUrl = "https://api.operations.neurolabs.ai/v1",
    ),
)
bootstrap.start(sdk, applicationScope) // safe to call again; see below
// bootstrap.status (StateFlow) → "provider: ready (N items)" etc.
// bootstrap.statusSummary → also says when the chain was built offline
```

**Offline.** Every build that completes online saves the recognition config
and the snapshot's signed manifest for that operations key (the file is named
by a one-way fingerprint of the key; the key is never stored). When a later
build cannot reach the Operations API (no signal, a timeout, a captive portal,
a 5xx), it builds from that record for up to the org's offline expiry after
the last full sync (`offline_ttl_days` in the recognition config, 1 to 30 days;
else `bootstrap.offlineCacheTTL`, 7 days; records saved before 1.7.19 read as
7 days), as long as the embedder and every snapshot shard
are still on the device and pass their sha256 checks. `bootstrap.offlineSnapshotDate`
is then the time of that sync, and `statusSummary` reads
`provider: ready (offline, 42 items, snapshot from 2026-10-01)`. A 401 or 403
still switches recognition off and forgets the record.

**Signed manifests (v1.7.23).** Every manifest, online or from the offline
record, must carry a valid signature from a key the SDK pins; otherwise the
load fails with `NLCatalogSnapshotLoader.IntegrityException` and recognition
stays off for that build. The staging key is trusted only on a Neurolabs
staging operations host. An offline record an older SDK saved is unsigned,
so it is not used; the next online build replaces it.

**Short-lived tokens.** If your bearer is a session token rather than a fixed
key, build the configuration with your `NLOperationsAuthProvider` and a stable
identity for the rep or org instead:

```kotlin
NLRecognitionBootstrap.Configuration(
    authProvider = myAuthProvider, // e.g. NLRefreshableAuthProvider { exchangeSessionToken() }
    offlineIdentity = repId,       // stable across tokens; must not be blank
    operationsBaseUrl = "https://api.operations.neurolabs.ai/v1",
)
```

Every request takes the provider's current token. A 401 drops it and the
request is made once more with a fresh one; only a second 401 switches
recognition off and forgets the record. The offline record is named after a
one-way hash of `offlineIdentity` (never stored as is), so a record saved under
yesterday's token serves today's, and a cold start with no network (and so no
token) still builds from it. A provider that cannot give a token counts as
offline. A blank identity throws `IllegalArgumentException`. `copy()` on this
configuration returns an API-key configuration: build a new one instead.

**Retries.** A build that ended unavailable is not final: calling `start` again
builds again once 60 s have passed after a network-type failure, or 1 h after
a definitive one (disabled, refused, mismatched). After a network-type failure
the bootstrap also rebuilds by itself when the device's network comes back (at
most 5 times per instance). A later ready build injects its provider into the
SDK like the first.

The embedder `.tflite` (DINOv3 ConvNeXt-Tiny) downloads through the Operations
API (`GET /v1/device-models/dinov3-convnext-tiny-android-tflite-v1`, sha256 and
size pinned in the SDK) once recognition-config has enabled recognition for your
org, and is cached, so later launches need no network. The SDK also carries the
distilled R3 export (`dinov3-convnext-tiny-distilled-r3-android-tflite-v1`): your
org's snapshot names the model it was built with, and that one is downloaded.
These are the only embedders the SDK runs: a model your app ships as an asset is never used. When the model
cannot be had, recognition is off with the reason, for example
`embedder unavailable (not_entitled)`. The release AAR carries the
Qdrant Edge native libraries; the default index remains the built-in
brute-force this release.

Tap-to-product-card: captures expose per-detection matches via
`sdk.recognitionMatches(forCaptureId:)`; pair the SDK's
`DetectionOverlay(onDetectionTap = ...)` with
`NLDetectionInspectorSheet(detection, match, resolver, onDismiss)` and an
`NLProductDetailsResolver` built over `NLOperationsCatalogClient`.
Offline or unresolved products fall back to a UUID + similarity row.
From 1.7.36 price, promo and poster detections carry no entry in
`recognitionMatches(forCaptureId:)`: the on-device provider no longer embeds them.

Inspector floor (v1.7.24): `NLDetectionInspectorSheet` names a box only when
its match is at or above `NLReviewAnalytics.RECOGNITION_FLOOR` (0.5). Below
it, the sheet keeps the detection's class and says "Not recognised", with the
closest catalogue item and its score as a percentage. If you draw names on
boxes yourself (`DetectionOverlay(detectionLabels = ...)`), take them from
`NLInspectorMatchPolicy.boxName(match, product)`, which applies the same
floor; `NLInspectorMatchPolicy.isRecognised(match)` is the test alone.
From v1.7.31 the sheet uses the organisation's floor; pass
`NLReviewAnalytics.effectiveAcceptFloor` as the `floor` of
`NLInspectorMatchPolicy.boxName` and `isRecognised` so your own box names agree
with it (their `floor` defaults to 0.5).

Matches on the captures (v1.7.22): the SDK recognises a capture where it is
enqueued, mostly after `onCaptureComplete` (the `NLCaptureActivity` save loop,
or your own `enqueueCapture` call), so read the matches with
`sdk.recognitionMatches(forCaptureId:)` once the capture is enqueued. A
delivered capture's `CapturedImageData.recognitionMatches` is filled only when
it was recognised before delivery. The multi-bay realogram (rebuilt after
`NLCaptureActivity`'s save loop) and the visit KPIs read the stored matches.
To recognise a photo outside the camera (one you stored
yourself), call the suspend
`sdk.recognizeCapture(captureId, imageData, detections)`. It returns the
matches and keeps them for `recognitionMatches(forCaptureId:)`; null means
recognition did not run (no provider, the kill switch on, a provider not
ready, or an image that does not decode), and an empty map means it ran and
matched nothing. Nothing is queued or uploaded.

**Catalogue-mirror gate (1.7.26).** If your app keeps a catalogue mirror
from the change feed, tell the bootstrap where it is, so a recognised product
is never missing from it:

```kotlin
import ai.neurolabs.sdk.recognition.NLMirrorGateConfiguration
import ai.neurolabs.sdk.recognition.NLMirrorStatus

val configuration = NLRecognitionBootstrap.Configuration(
    operationsApiKey = "<your operations key>",
    operationsBaseUrl = "https://api.operations.neurolabs.ai/v1",
)
configuration.mirrorGate = NLMirrorGateConfiguration(
    provider = { NLMirrorStatus(mirror.cursor, mirror.consecutiveFailures) },
)
val bootstrap = NLRecognitionBootstrap(context, configuration)
bootstrap.onJoinDegradedChange = { reason -> /* null: back to normal */ }
```

Set it before building the bootstrap. The provider reports the active
account's mirror, on a background thread, and must not throw. A fresh
snapshot stamped with a feed position your mirror has not reached is held:
the bootstrap keeps serving the last good build. The hold ends when the
mirror reaches the stamp, or after 7 days or 5 consecutive mirror failures
(`NLMirrorGatePolicy`); the snapshot then activates and `joinDegraded` says
why (`MIRROR_TIMEOUT`, `MIRROR_FAILURES`, or `NO_PRIOR_SNAPSHOT` when there
was no earlier build to serve, or `SNAPSHOT_MISMATCH` (1.7.28) when the
snapshot downloaded is not the one the config announced and one more config
fetch did not reconcile them). That extra fetch is read like the first one:
if it says recognition is off, is refused (401/403), or needs a newer SDK,
the build stops with the same reason and nothing activates (a refusal also
deletes the offline cache). While it is set, resolve a recognised item
missing from your mirror through `canonical_uuids`. Call `close()` on
sign-out. Without `mirrorGate` nothing changes.

**A crop and its recognition (1.7.25).** A crop keeps the capture id. Once the
camera has reported the crop (`onCaptureCropReplaced`, bound or not), the core
forgets the uncropped photo's `recognitionMatches`, `unknownEmbeddings` and
`priceReadings`. A photo that already had a recognition pass is recognised
again on the crop's bytes and detections, off the main thread. A photo no
pass ran for is left alone, and its pass sees the crop. No API change.

## 12. Notes

### Store context for visit KPIs (1.7.21)

A visit's KPIs need the outlet's store context (targets, assortment, planograms and the org's metric definitions). The SDK fetches, verifies and caches it per credential for the org's offline TTL (default 7 days). Outlet ids are Operations outlet UUIDs. The calls are extensions on `NeurolabsSDKCore` (`import ai.neurolabs.sdk.core.*`).

```kotlin
val result = sdk.prefetchStoreContext(routeOutletIds)  // never throws; result.refreshFailure is a code
val status = sdk.storeContextStatus(outletId)           // cache only, no network
sdk.setStoreContextIdentity(currentUser.id)  // only with setOperationsAuthProvider; hashed, never stored or sent
sdk.clearStoreContextCache()                  // sign-out
```

`status.state` is `READY`, `EXPIRED` or `MISSING`, and `status.reason` is a stable code (`not_assigned` means the outlet id is not your org's; treat an unknown code as missing). `device_kpis` are submitted only for a context that is ready and `isSignatureVerified`; the SDK pins the production key `store-context-v1` and requires signatures. The staging key `store-context-v2` is trusted only on a Neurolabs staging operations host. The full code list is in the README ("Store Context (visit KPIs)").

### Visit KPIs (1.7.21)

After an SDK-managed session (`NLCaptureActivity`, the bridge, Cordova) finishes with at least one capture, the SDK computes the visit's KPIs on the device and calls `NeurolabsSDKDelegate.onVisitKpis(result, sessionId)` (default no-op). On by default; `setVisitKpisEnabled(false)` turns it off.

With your own capture UI (`NLCustomCameraView`, or photos you queue with `enqueueCapture`), `stopSession(sessionId)` computes them once instead (1.7.23), from the photos queued for that session, under the same rules. Set the context on the session you stop. Since 1.7.24 what the run needs is recorded on disk, so a visit that spans an app kill counts every photo, with its recognition matches, once you call `stopSession` after the relaunch. A session the SDK submits on its own after a relaunch, with no `stopSession`, goes without `device_kpis`.

**Queue before you stop the session.** If you launch `enqueueCapture` in a coroutine from a per-photo callback and call `stopSession` when the camera finishes, the stop can come before the last enqueue returns. Since 1.7.26 the SDK covers this: `stopSession` waits for the session's `enqueueCapture` calls already running when it is called, up to 5 s, before the KPI run and the mission submit. On the bound it logs and goes on without them; it cancels nothing. An `enqueueCapture` you start after `stopSession` is not waited for, and on 1.7.25 and earlier the SDK does not wait at all. Awaiting your own enqueues (join their jobs, bounded) before `stopSession` is still recommended, as the demo's `DemoPendingEnqueues` does.

```kotlin
sdk.setVisitKpiContext(sessionId, NLVisitKpiContext(outletId, sectionsByCaptureId = emptyMap(), sectionsByBayIndex = emptyMap()))
// before the session finishes; refreshes the store context
val result = sdk.computeVisitKpis(sessionId, captures, multiBayResult, context)  // your own capture UI; read-only
val preview = sdk.computeVisitKpis(sessionId, captures, multiBayResult, context,  // a store context you supply:
    storeContext = NLVisitKpiHostStoreContext(storePartJson = storePart, orgPartJson = orgPart))
```

`computeVisitKpis(sessionId, captures, multiBay, context, storeContext)` (1.7.24) runs the same engine on a store part (`nl.store_context` v1) and org part (`nl.store_context_org` v1) you pass as JSON, for previews, demos and tests. Their shape is checked, never a signature, so the result is never submitted; a part that fails a check throws `VISIT_KPIS_STORE_CONTEXT_INVALID`.

#### Visit KPIs by session id (1.7.25)

`computeVisitKpis(sessionId, context, storeContext)` runs the same pull when you have only the session id, as a Cordova host does:

```kotlin
val preview = sdk.computeVisitKpis(sessionId, context = null,  // null: the context you set for it
    storeContext = NLVisitKpiHostStoreContext(storePartJson = storePart, orgPartJson = orgPart))
```

- The session must have been finished by a camera the SDK runs (`NLCaptureActivity`, the Cordova plugin) in this process, with at least one photo; a cancelled session counts. The SDK holds the newest 8 such sessions in memory: detections, sizes, times, recognition matches, the multi-bay result and its dedup setting. It keeps no pixels and writes nothing to disk.
- For a session you queued yourself (`enqueueCapture`), it reads the photos queued for it, until its `stopSession` run has taken them.
- The result is the one `computeVisitKpis(sessionId, captures, multiBay, context, storeContext)` gives for the same session, and is never submitted. The one difference: it uses the camera's `onDeviceDedup`, where the captures-based call takes it as on, so a walk captured with on-device dedup off gives a different result.
- A null `context` uses the one you set with `setVisitKpiContext`, even after `stopSession`.
- An id the SDK holds nothing for (another process, no photo, or 8 newer sessions since) throws `VISIT_KPIS_SESSION_UNKNOWN`. `VISIT_KPIS_DISABLED` and `VISIT_KPIS_STORE_CONTEXT_INVALID` come first.

`NLVisitKpiResult` carries the canonical `nl.visit_kpis` v1 JSON (`payloadJson`), `isProvisional` (always true on the device: label it "Provisional"), `storeContext` (`Used(offline)`, `Missing`, `Expired`), `perfectStoreScoreBp`, `actionCount` and `willSubmit`. Without a store context, show gaps and price-tag presence only, as "Needs store targets". The payload rides the mission submit as `client_metadata.device_kpis` only when the store context was ready and signature-verified and the payload passes the backend's checks; a `400 invalid_device_kpis` makes the SDK resubmit once without it. A payload over 32,768 bytes is trimmed first (see v1.7.37 in the release history); one still over the cap after every step reaches your callback with `willSubmit` false and is not submitted. Details are in the README ("Visit KPIs").

### KPI rules (1.7.24)

- **K16 price-tag coverage.** A visit's `tag_paired` now comes from shelf
  geometry, measured in the facing's own size, not from the recognition price
  matcher's 100 px reach. A `price` or `promo` tag pairs one stack-0 facing:
  the tag's centre must sit between a quarter of the facing's height above
  its bottom and 1.5 of the tag's own heights below it, within half the
  facing's width; the nearest facing wins. A tag under a gap tags no product,
  and peg or hanging tags pair nothing. On three 19 Oct field captures 160 of
  163 tags paired, where none did before, so K16 rises and `add_tag` actions
  fall on full-resolution photos. zia-operations and iOS run the same rule.
  The recognition payload's `priceMatches` keep the matcher's rule.
  From 1.7.25 `priceReadings(forCaptureId)[].pairedDetectionId` uses the
  same pairing, so a host's price and K16 name the same product.
- **Compliance KPIs.** The brand block (K9), shelf position (K10) and
  adjacency (K11) KPIs, and the reposition (N4) and restore-block /
  fix-adjacency (N5) actions, are pinned byte for byte to zia-operations'
  58 shared layout rows. The engine already matched them, so nothing
  changes.

### Detection with segmentation masks

`detectWithMasks` runs the SDK's detector on an encoded image and returns each
detection with its instance mask. It is the same call as iOS
`detectWithMasks(imageData:width:height:)`, with the same inputs, result and
error code. It is an extension on `NeurolabsSDKCore`
(`import ai.neurolabs.sdk.core.detectWithMasks`).

```kotlin
val results: List<NLDetectionWithMask> = sdk.detectWithMasks(jpegBytes, width, height)
for (item in results) {
    val box = item.detection.bbox  // normalised [0, 1], top-left origin, as detect() returns it
    val mask = item.maskData       // item.maskWidth * item.maskHeight bytes, row-major
    val on = (mask[0].toInt() and 0xFF) == 255  // on is 0xFF.toByte() (-1 signed), off is 0
}
```

- `width` and `height` are the image's stored pixel size. Each mask is that
  size after the image's EXIF orientation, so an orientation of 5 to 8 swaps
  them, and the mask lines up with the detection's box.
- A pixel is on where the mask's sigmoid is above 0.5 inside the detection's
  box. A box that crosses the frame edge is cropped with its full, unclamped
  extent, as on iOS. The mask is computed at the model's prototype resolution
  and scaled to the image, nearest neighbour.
- Thresholds: confidence 0.35, IoU 0.45 (`NLDetectionOptions.DEFAULT`), the
  same as `detect` and as iOS; the capture screen's own thresholds never change
  them.
- Image decoding, inference and mask decoding run on `Dispatchers.Default`.
  Cancelling the calling coroutine stops between masks: the call throws
  `CancellationException`, not an `NLErrorException`. A frame with no
  detections returns an empty list.
- **Memory.** Each mask is `width × height` bytes, so a call needs
  `detections × width × height` bytes: 4032 × 3024 is about 12.2 MB a mask,
  20 masks about 244 MB. The masks are nearest-neighbour upscales of a
  160 × 160 (640 model) or 240 × 240 (960 model) prototype grid, so an image
  above about 1280 px on its long side adds bytes, not detail. Send a long
  side of at most 1280 px. Before the first mask the call checks that the
  masks take at most half the free heap, and throws `INSUFFICIENT_MEMORY` if
  not. When free memory is unknown (0 or less) the check passes.

Errors are thrown as `NLErrorException`; read `error.errorCode`:

| Code | When | Retryable |
|---|---|---|
| `MASKS_NOT_SUPPORTED` | The running model has no mask head, on every call | No |
| `INSUFFICIENT_MEMORY` | The masks would take more than half the free heap (the message gives the arithmetic: send a smaller image; when free memory is unknown, 0 or less, the check passes), or the detector dropped the frame for lack of memory (try again) | Yes |
| `DETECTOR_UNAVAILABLE` | The downloaded detector is not on the device yet, including while the SDK downloads it again after it would not load, and after the SDK's own model failed to load (as on iOS) | Yes |
| `MODEL_NOT_LOADED` | During a concurrent `initialize`, while the old detector is released and the new one is not in yet | Yes |
| `MODEL_NOT_LOADED` | Before `initialize`, or after a model you bundle in your app failed to load ("The detector failed to load") | No |
| `IMAGE_ERROR` | The bytes do not decode as an image | No |
| `INVALID_ARGUMENT` | `width` or `height` is negative, or `width * height` is over `Int.MAX_VALUE` | No |

The checks run in this order, and when more than one condition holds the first is reported: a released instance (`IllegalStateException`), then the arguments (`INVALID_ARGUMENT`), then whether the detector can produce masks at all (`MASKS_NOT_SUPPORTED` for a detector with no mask support), then its state (`DETECTOR_UNAVAILABLE`, `MODEL_NOT_LOADED`), then the image bytes (`IMAGE_ERROR`), then the inference (`MASKS_NOT_SUPPORTED` for a model without a mask head, `INSUFFICIENT_MEMORY`).

After `release()` on this instance, `detectWithMasks` throws
`IllegalStateException`, as the SDK's other calls do on a released instance; a
retry cannot succeed, so call `NeurolabsSDK.configure(...)` for a fresh instance.

After the detector failed to load during `initialize`, `detect` and `detectWithMasks` both say whose model failed, as iOS does: the SDK's own model throws the retryable `DETECTOR_UNAVAILABLE`, and a model you bundle in your app throws the non-retryable `MODEL_NOT_LOADED` ("The detector failed to load"); neither returns placeholder results. `isDetectorReady` reads false in that state, as on iOS; read `modelPreparationState` (`FAILED`) for the state.

`MASKS_NOT_SUPPORTED` is not a client-configuration code
(`isClientConfiguration` is false), as on iOS.
`INSUFFICIENT_MEMORY` is one (`isClientConfiguration` is true), like
`STORAGE_LOW`: a device condition you cure with a smaller image.

### Errors from `detect`

`NeurolabsSDKCore.detect` (all four overloads: bytes or `Bitmap`, with or
without `NLDetectionOptions`) never answers with made-up data. An empty list
means the frame ran and found nothing. Anything else is an error, thrown as
`NLErrorException`; read `error.errorCode`:

| Code | When | Retryable |
|---|---|---|
| `DETECTOR_UNAVAILABLE` | The downloaded detector is not on the device yet, including while the SDK downloads it again after it would not load, and after the SDK's own model failed to load (as on iOS) | Yes |
| `MODEL_NOT_LOADED` | Until `initialize` returns: before any `initialize`, and while it loads a model already on the device or one you bundle ("Detector not initialized"). While the SDK's model is not on the device yet, the answer is `DETECTOR_UNAVAILABLE` instead. iOS answers a retryable `MODEL_NOT_LOADED` while its model loads; on Android, wait for `initialize` to return or for `isDetectorReady` before calling `detect`, and do not treat this answer as a failed load | No |
| `DETECTOR_UNAVAILABLE` | The warm-up gate held back the load of the SDK's model, already on the device, because memory was low at start-up. The model loads at the next prefetch, for example when a capture session opens | Yes |
| `MODEL_NOT_LOADED` | The warm-up gate skipped the load because the app crashed while loading the model shortly before, or skipped the load of a model you bundle ("Detector not initialized"). The detector stays unloaded until the next `initialize` | No |
| `MODEL_NOT_LOADED` | A model you bundle in your app failed to load during `initialize` ("The detector failed to load"). It is checked before the image is decoded | No |
| `MODEL_NOT_LOADED` | During a concurrent `initialize`, while the old detector is released ("Detector released") or the new one is not loaded yet ("Detector not initialized") | Yes |
| `INSUFFICIENT_MEMORY` | The detector dropped the frame for lack of memory ("The detector dropped the frame for lack of memory; try again."). A frame that ran is never reported this way | Yes |
| `IMAGE_ERROR` | The bytes do not decode as an image ("Failed to prepare image"), as on iOS | No |

The detector's state is reported before the image: bytes that do not decode,
sent while the detector cannot run, throw the state's error, not `IMAGE_ERROR`.
Before 1.7.37 (DET-ERR) two of these were raw exceptions: bytes that did not
decode threw `IllegalArgumentException`, and a detector released under the call
threw `IllegalStateException`. After `release()` on this instance, `detect`
throws `IllegalStateException`, as the SDK's other calls do on a released
instance, and a cancellation passes through unchanged. Running out of memory
while the image is decoded is not caught: the `OutOfMemoryError` reaches your
code, so a smaller image is still the first defence. `INSUFFICIENT_MEMORY` is a
client-configuration code (`isClientConfiguration` is true); `MODEL_NOT_LOADED`
and `IMAGE_ERROR` are not.

What to do (since 1.7.34, `detect` used to return an empty list for a dropped
frame and two placeholder detections after a failed load):

- Wrap the call in a catch for `NLErrorException`.
- When `error.retryable` is true, skip the frame and carry on with a later
  frame or a smaller image. Never retry in a tight loop.
- On the non-retryable `MODEL_NOT_LOADED`, stop calling `detect` and show the
  load failure. While `initialize` has not returned yet, wait for it (or for
  `isDetectorReady`) instead: that answer is not a failed load.

`detectForAR` (experimental) throws the same error after a failed load
(`DETECTOR_UNAVAILABLE` for the SDK's model, `MODEL_NOT_LOADED` for yours). A frame it drops for lack of memory is an empty output, as
in the live camera loop; it does not throw.

The live camera loop, capture, `detectShelf`, a detector you build yourself and
`NLImageProcessor.process` are unchanged.

### Telemetry and privacy (Sentry)

The SDK reports errors to the Neurolabs Sentry project under this policy,
the same on Android, iOS and Cordova:

- **Only the SDK's own errors.** The SDK reports the errors it captures
  itself. It never calls `SentryAndroid.init` or `Sentry.init`: its client is
  private, so no uncaught-exception handler, ANR, network, session or
  lifecycle integration is installed in your app, a crash or ANR in your own
  code is never sent, and your own Sentry setup is untouched.
- **No credentials or personal data.** `isSendDefaultPii` is off. Messages
  are scrubbed before they are sent: a URL keeps only its scheme, host and
  path, so a signed URL's credentials never leave the device. Since 1.7.20
  an error that came from a server response carries only the HTTP status and
  the server's `error_code`, never the response body.
- **Opt out** with `sentryEnabled = false` (or `analyticsEnabled = false`) on
  `NLConfiguration`. Nothing is sent from a unit or instrumented test run.

### Other notes

- Per-session upload routing is supported with `options.taskUUID`.
- `autoCloseAfterCapture=true` closes after Save from preview/review flow.
- Use `allowManualFinish = true` with `minCapturesBeforeDone` and `maxCaptures` when you want "at least X, up to Y" capture sequences.
- Set `showsCapturedCountLabel = false` to hide the `N captured` chip in the top bar.
- For partner apps, avoid passing base64 images across process boundaries.
