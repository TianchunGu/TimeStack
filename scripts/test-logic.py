#!/usr/bin/env python3
"""Run upstream's isolated timer/formatter tests with SwiftPM, without Xcode.

Only a temporary test package is generated; the application is never launched.
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sdk", type=Path, help="Use an existing macOS SDK")
args = parser.parse_args()
(ROOT / "build").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="logic-tests-", dir=ROOT / "build") as temp:
    package = Path(temp)
    tests = package / "Tests"
    tests.mkdir()
    for path in [*(ROOT / "TimeStackTests").glob("*.swift"),
                 ROOT / "TimeStack/TimerEngine.swift", ROOT / "TimeStack/TimeFormatter.swift"]:
        shutil.copy2(path, tests / path.name)
    (package / "Package.swift").write_text('''// swift-tools-version: 6.2
import PackageDescription
let package = Package(
    name: "TimeStackLogicChecks",
    platforms: [.macOS(.v14)],
    targets: [.testTarget(name: "TimeStackTests", path: "Tests")],
    swiftLanguageModes: [.v5]
)
''')
    command = ["swift", "test", "--package-path", str(package)]
    if args.sdk:
        command += ["--sdk", str(args.sdk)]
    subprocess.run(command, check=True)
