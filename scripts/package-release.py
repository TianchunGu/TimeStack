#!/usr/bin/env python3
"""Build and verify ZIP/DMG release assets locally; never publish automatically."""
import argparse
import hashlib
import json
import platform
import plistlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/TianchunGu/TimeStack"
APP_NAME = "TimeStack 中文版.app"


def run(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def output(*args):
    return subprocess.check_output([str(arg) for arg in args], text=True).strip()


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_app(app, expected_hashes):
    run("codesign", "--verify", "--deep", "--strict", app)
    hashes = {str(p.relative_to(app)): sha256(p) for p in sorted(app.rglob("*")) if p.is_file()}
    if hashes != expected_hashes:
        raise RuntimeError(f"Packaged application contents differ: {app}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, help="Use an existing macOS SDK")
    args = parser.parse_args()
    if output("git", "-C", ROOT, "status", "--porcelain"):
        parser.error("Commit or preserve changes before packaging: a clean source checkout is required")
    commit = output("git", "-C", ROOT, "rev-parse", "HEAD")
    sdk = args.sdk or Path(output("xcrun", "--show-sdk-path"))
    run("python3", ROOT / "scripts/check-localization.py")
    run("python3", ROOT / "scripts/build-local.py", "--sdk", sdk)
    source = ROOT / "build/local/TimeStack.app"
    with (source / "Contents/Info.plist").open("rb") as f:
        info = plistlib.load(f)
    version = info["CFBundleShortVersionString"]
    arch = platform.machine()
    destination = ROOT / "build/releases" / f"v{version}"
    # Never overwrite an existing package, which could already be published.
    destination.mkdir(parents=True, exist_ok=False)
    stem = f"TimeStack-{version}-zh-Hans-macos-{arch}"
    expected = {str(p.relative_to(source)): sha256(p) for p in sorted(source.rglob("*")) if p.is_file()}
    notes = f"""TimeStack 简体中文版 {version}

安装：退出正在运行的 TimeStack，备份旧应用，再将「{APP_NAME}」拖到「应用程序」。
启动后，通过菜单栏的秒表图标控制；Dock 中不显示图标属于正常行为。
中文系统自动显示简体中文，英文系统显示英文。修改应用语言后需重启。
只需正向计时时，取消「显示倒计时」，保留「显示正向计时」。
「全部开始」仍会同时启动两个计时器。

适用：macOS {info['LSMinimumSystemVersion']} 或更新版本，{arch} 架构。
本包为本地 ad-hoc 签名构建，未经过 Apple 公证。
从互联网下载后，macOS 可能阻止首次打开；请核对来源和 SHA256SUMS.txt，
按 macOS 的系统提示处理。如果无法打开，也可按仓库说明自行构建。

本分支使用独立应用标识 {info['CFBundleIdentifier']}，不自动迁移上游设置。
源码和构建方法：{REPOSITORY}
对应提交：{commit}

原项目：https://github.com/planBe/TimeStack
原作者：Michael Wild / plan Be creative；源码采用 MIT 许可证，见 LICENSE。
Alarm 提示音由原项目生成；Siren 音频由 jeremayjimenez 提供，
来源：https://pixabay.com/users/jeremayjimenez-28887262/
按 Pixabay Content License 使用：https://pixabay.com/service/license-summary/
"""
    with tempfile.TemporaryDirectory(prefix="package-", dir=destination) as temp:
        work = Path(temp)
        stage = work / "stage"
        stage.mkdir()
        run("ditto", source, stage / APP_NAME)
        (stage / "安装说明.txt").write_text(notes)
        shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")

        archive = destination / f"{stem}.zip"
        run("ditto", "-c", "-k", "--sequesterRsrc", stage, archive)
        extracted = work / "extracted"
        run("ditto", "-x", "-k", archive, extracted)
        verify_app(extracted / APP_NAME, expected)

        (stage / "Applications").symlink_to("/Applications")
        dmg = destination / f"{stem}.dmg"
        run("hdiutil", "create", "-volname", "TimeStack 中文版", "-srcfolder", stage,
            "-format", "UDZO", dmg)
        run("hdiutil", "verify", dmg)
        mount = work / "mounted"
        mount.mkdir()
        try:
            run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, dmg)
            verify_app(mount / APP_NAME, expected)
            assert (mount / "Applications").is_symlink()
            assert (mount / "Applications").readlink() == Path("/Applications")
        finally:
            if mount.is_mount():
                run("hdiutil", "detach", mount)

    # Record source, architecture and actual compiler/SDK versions without
    # exposing local paths, preferences or signing credentials.
    sdk_metadata = json.loads((sdk / "SDKSettings.json").read_text())
    manifest = destination / "BUILD-INFO.json"
    manifest.write_text(json.dumps({
        "repository": REPOSITORY,
        "source_commit": commit,
        "version": version,
        "build": info["CFBundleVersion"],
        "bundle_identifier": info["CFBundleIdentifier"],
        "architecture": arch,
        "minimum_macos": info["LSMinimumSystemVersion"],
        "build_host_macos": platform.mac_ver()[0],
        "sdk_version": sdk_metadata["Version"],
        "swift_compiler": output("xcrun", "swiftc", "--version").splitlines()[0],
        "signing": "ad-hoc; App Sandbox enabled; not Apple-notarized",
        "application_files_sha256": expected,
        "verification": ["localization keys and format placeholders",
                         "ZIP extraction and complete app file hashes",
                         "DMG integrity, read-only mount and complete app file hashes",
                         "codesign --verify --deep --strict for both packaged apps"],
    }, ensure_ascii=False, indent=2) + "\n")
    checksums = destination / "SHA256SUMS.txt"
    checksums.write_text("".join(f"{sha256(path)}  {path.name}\n" for path in (archive, dmg, manifest)))
    print(f"Release assets verified: {destination}")
    print(checksums.read_text())


if __name__ == "__main__":
    main()
