#!/usr/bin/env python3
"""Check translations, format placeholders and statically referenced UI keys."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def strings(language):
    path = ROOT / f"TimeStack/Resources/{language}.lproj/Localizable.strings"
    subprocess.run(["plutil", "-lint", str(path)], check=True)
    data = json.loads(subprocess.check_output(["plutil", "-convert", "json", "-o", "-", str(path)]))
    entries = re.findall(r'^"((?:\\.|[^"\\])*)"\s*=', path.read_text(), re.MULTILINE)
    assert len(entries) == len(set(entries)) == len(data), f"Duplicate keys in {path}"
    return data


english, chinese = strings("en"), strings("zh-Hans")
assert english.keys() == chinese.keys(), "Translation keys differ between languages"
placeholder = re.compile(r"%(?:\d+\$)?(?:ld|d|@|f|s)")
for key in english:
    assert english[key] == key, f"English fallback differs from key: {key}"
    assert chinese[key].strip(), f"Empty Chinese translation: {key}"
    assert placeholder.findall(english[key]) == placeholder.findall(chinese[key]), f"Format mismatch: {key}"

used = set()
patterns = [r'L10n\.(?:text|format)\("([^"\n]+)"',
            r'sectionHeader\("([^"\n]+)"', r'colorRow\(label: "([^"\n]+)"']
for source in (ROOT / "TimeStack").glob("*.swift"):
    for pattern in patterns:
        used.update(re.findall(pattern, source.read_text()))
engine = (ROOT / "TimeStack/TimerEngine.swift").read_text()
sounds = re.search(r'static let availableSystemSounds[^=]*=\s*\[([^\]]+)\]', engine)
assert sounds, "Cannot locate system sound names"
used.update(re.findall(r'"([^"\n]+)"', sounds[1]))
assert used <= english.keys(), f"Missing translations: {used - english.keys()}"
assert used == english.keys(), f"Unused translations: {english.keys() - used}"
print(f"PASS: {len(used)} UI keys in English and Simplified Chinese; matching format placeholders")
