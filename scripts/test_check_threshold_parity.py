#!/usr/bin/env python3
"""Self-test for check_threshold_parity.py. Stdlib only, no other checkout needed:

    python3 -m unittest scripts/test_check_threshold_parity.py -v

It builds a small pair of fake SDK source trees in a temporary folder, runs the
real comparison script against them and checks the exit code. That keeps the
script's parsing and comparing logic covered on every pull request without
needing the two SDK repositories.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_threshold_parity.py"

# Values that agree on both platforms, plus the deviations the script allows.
DEFAULTS = {
    "noShelfGracePeriod": ("1.5", "5.0"),  # allowed deviation
    "angleOffWarningThresholdDegrees": ("20.0", "12.0"),  # allowed deviation
    "directionalPerspectiveThreshold": ("0.9", "0.2"),  # allowed deviation
    "guidanceDebounceInterval": ("0.5", "0.5"),
    "guidanceMessageCooldown": ("2.0", "2.0"),
    "blurScoreThreshold": ("0.25", "0.25"),
    "motionBlurRatioThreshold": ("0.3", "0.3"),
}


def write(root: Path, relative: str, body: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def build_trees(base: Path, overrides: dict[str, tuple[str, str]] | None = None, *, drop_ios: str | None = None, drop_android: str | None = None) -> tuple[Path, Path]:
    values = {**DEFAULTS, **(overrides or {})}
    android, ios = base / "android", base / "ios"
    a = {k: v[0] for k, v in values.items()}
    i = {k: v[1] for k, v in values.items()}

    android_engine_lines = [
        f"    private val noShelfGracePeriod = {a['noShelfGracePeriod']}",
        f"    val angleOffWarningThresholdDegrees = {a['angleOffWarningThresholdDegrees']}",
        f"    val directionalPerspectiveThreshold = {a['directionalPerspectiveThreshold']}",
        f"    val guidanceDebounceInterval = {a['guidanceDebounceInterval']}",
        f"    val guidanceMessageCooldown = {a['guidanceMessageCooldown']}",
    ]
    if drop_android:
        android_engine_lines = [line for line in android_engine_lines if drop_android not in line]
    write(android, "sdk/src/main/kotlin/ai/neurolabs/sdk/ui/NLCustomGuidanceEngineAndroid.kt", "\n".join(android_engine_lines))
    write(android, "sdk/src/main/kotlin/ai/neurolabs/sdk/ui/NLCustomGuidanceEvaluator.kt", "\n".join([
        f"    const val LIVE_BLUR_SCORE_THRESHOLD = {a['blurScoreThreshold']}",
        f"    const val LIVE_MOTION_BLUR_RATIO_THRESHOLD = {a['motionBlurRatioThreshold']}",
    ]))

    engine_lines = [
        f"    private let noShelfGracePeriod: TimeInterval = {i['noShelfGracePeriod']}",
        f"    private let angleOffWarningThresholdDegrees: Double = {i['angleOffWarningThresholdDegrees']}",
        f"    private let guidanceDebounceInterval: TimeInterval = {i['guidanceDebounceInterval']}",
        f"    private var guidanceMessageCooldown: TimeInterval {{ {i['guidanceMessageCooldown']} }}",
        f"        return blurScore < {i['blurScoreThreshold']} || motionBlurRatio < {i['motionBlurRatioThreshold']}",
    ]
    if drop_ios:
        engine_lines = [line for line in engine_lines if drop_ios not in line]
    write(ios, "Sources/SDK/CaptureUI/NLCustomGuidanceEngine.swift", "\n".join(engine_lines))
    write(ios, "Sources/SDK/CaptureUI/NLCameraConfiguration.swift",
          f"        livePerspectiveSkewWarningThreshold: Double = {i['directionalPerspectiveThreshold']},")
    return android, ios


def run_guard(android: Path, ios: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--android-root", str(android), "--ios-root", str(ios)],
        capture_output=True, text=True,
    )


class ThresholdParityTests(unittest.TestCase):
    def check(self, overrides=None, **kwargs) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            android, ios = build_trees(Path(tmp), overrides, **kwargs)
            return run_guard(android, ios)

    def test_matching_trees_pass(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK: every threshold matches", result.stdout)

    def test_planted_drift_fails_and_names_the_key(self):
        result = self.check({"blurScoreThreshold": ("0.25", "0.15")})
        self.assertEqual(result.returncode, 1)
        self.assertIn("[drift] `blurScoreThreshold`: android=0.25, ios=0.15", result.stderr)

    def test_drift_on_each_strict_key_fails(self):
        for key in ("guidanceDebounceInterval", "guidanceMessageCooldown", "motionBlurRatioThreshold"):
            with self.subTest(key=key):
                result = self.check({key: ("0.4", "0.6")})
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"[drift] `{key}`", result.stderr)

    def test_registered_deviation_is_not_a_failure(self):
        result = self.check({"noShelfGracePeriod": ("1.5", "9.0")})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tiny_difference_within_tolerance_passes(self):
        result = self.check({"blurScoreThreshold": ("0.25", "0.2500001")})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_difference_just_above_tolerance_fails_and_names_the_key(self):
        result = self.check({"blurScoreThreshold": ("0.25", "0.250002")})
        self.assertEqual(result.returncode, 1)
        self.assertIn("[drift] `blurScoreThreshold`", result.stderr)

    def test_platform_only_key_absent_on_android_passes(self):
        result = self.check(drop_android="directionalPerspectiveThreshold")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_key_not_on_allow_list_absent_on_android_fails(self):
        result = self.check(drop_android="guidanceDebounceInterval")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Could not locate `guidanceDebounceInterval`", result.stderr)

    def test_missing_value_on_one_platform_fails(self):
        result = self.check(drop_ios="guidanceDebounceInterval")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("guidanceDebounceInterval", result.stderr)

    def test_commented_out_declaration_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            android, ios = build_trees(Path(tmp))
            engine = android / "sdk/src/main/kotlin/ai/neurolabs/sdk/ui/NLCustomGuidanceEngineAndroid.kt"
            text = engine.read_text(encoding="utf-8")
            engine.write_text(text.replace(
                "    val guidanceDebounceInterval = 0.5",
                "    // val guidanceDebounceInterval = 0.5",
            ), encoding="utf-8")
            result = run_guard(android, ios)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("guidanceDebounceInterval", result.stderr)


if __name__ == "__main__":
    unittest.main()
