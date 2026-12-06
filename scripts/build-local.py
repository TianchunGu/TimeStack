#!/usr/bin/env python3
"""Build a sandboxed, ad-hoc signed app using only Apple's Command Line Tools.

This builds into build/local; it never installs an app or changes user settings.
Project identity and version come from the generated Xcode project.
"""
import argparse
import json
import platform
import plistlib
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, help="Use an existing macOS SDK without changing xcode-select")
    args = parser.parse_args()
    sdk = args.sdk or Path(subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip())
    if not sdk.is_dir():
        parser.error(f"SDK does not exist: {sdk}")
    arch = platform.machine()
    if arch not in ("arm64", "x86_64"):
        parser.error(f"Unsupported architecture: {arch}")

    project = json.loads(subprocess.check_output([
        "plutil", "-convert", "json", "-o", "-", str(ROOT / "TimeStack.xcodeproj/project.pbxproj")
    ]))
    target = next(obj for obj in project["objects"].values()
                  if obj.get("isa") == "PBXNativeTarget" and obj.get("name") == "TimeStack")
    configs = project["objects"][target["buildConfigurationList"]]["buildConfigurations"]
    settings = next(project["objects"][ref]["buildSettings"] for ref in configs
                    if project["objects"][ref]["name"] == "Release")
    bundle_id = settings["PRODUCT_BUNDLE_IDENTIFIER"]
    version = str(settings["MARKETING_VERSION"])
    minimum_os = str(settings.get("MACOSX_DEPLOYMENT_TARGET", "13.0"))

    output = ROOT / "build/local"
    app = output / "TimeStack.app"
    if app.exists():
        shutil.rmtree(app)
    contents = app / "Contents"
    macos = contents / "MacOS"
    macos.mkdir(parents=True)
    resources = contents / "Resources"
    shutil.copytree(ROOT / "TimeStack/Resources", resources)

    run("xcrun", "swiftc", "-parse-as-library", "-swift-version", "5",
        "-default-isolation", "MainActor", "-O", "-sdk", sdk,
        "-target", f"{arch}-apple-macos{minimum_os}",
        *sorted((ROOT / "TimeStack").glob("*.swift")), "-o", macos / "TimeStack")

    # Build every required icon size from the checked-in master; no actool,
    # downloaded assets or files from an installed application are needed.
    iconset = output / "AppIcon.iconset"
    iconset.mkdir(exist_ok=True)
    master = ROOT / "assets/AppIcon-master-1024.png"
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            suffix = "@2x" if scale == 2 else ""
            run("sips", "-z", size * scale, size * scale, master,
                "--out", iconset / f"icon_{size}x{size}{suffix}.png")
    run("iconutil", "-c", "icns", iconset, "-o", resources / "AppIcon.icns")

    info = {
        "CFBundleIdentifier": bundle_id,
        "CFBundleExecutable": "TimeStack",
        "CFBundleName": "TimeStack",
        "CFBundleDisplayName": settings["INFOPLIST_KEY_CFBundleDisplayName"],
        "CFBundlePackageType": "APPL",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": str(settings["CURRENT_PROJECT_VERSION"]),
        "CFBundleDevelopmentRegion": "en",
        "CFBundleLocalizations": ["en", "zh-Hans"],
        "CFBundleIconFile": "AppIcon.icns",
        "LSUIElement": True,
        "LSMinimumSystemVersion": minimum_os,
        "LSApplicationCategoryType": settings["INFOPLIST_KEY_LSApplicationCategoryType"],
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": settings["INFOPLIST_KEY_NSHumanReadableCopyright"],
    }
    with (contents / "Info.plist").open("wb") as f:
        plistlib.dump(info, f)
    run("codesign", "--force", "--sign", "-", "--options", "runtime", "--timestamp=none",
        "--entitlements", ROOT / settings["CODE_SIGN_ENTITLEMENTS"], app)
    run("codesign", "--verify", "--deep", "--strict", app)
    print(f"Built {app} ({version}, {arch}, {bundle_id})")
    print("Local ad-hoc signature only; this fork is not Apple-notarized.")


if __name__ == "__main__":
    main()
