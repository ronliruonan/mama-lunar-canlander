#!/usr/bin/env python3
"""Update the official editor's import ZIP with the current lockscreen XML."""
from pathlib import Path
import zipfile


def main():
    base = Path(__file__).resolve().parents[1]
    inputs = base / "inputs"
    source = (inputs / "lunar-date-only.xml").read_bytes()
    package = inputs / "lunar-lockscreen-input.zip"
    temporary = package.with_suffix(".tmp")
    with zipfile.ZipFile(package) as old, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as new:
        for item in old.infolist():
            if item.filename == "advance/lunar_flashlight.png":
                continue
            content = source if item.filename.endswith("manifest.xml") else old.read(item.filename)
            new.writestr(item, content)
    temporary.replace(package)


if __name__ == "__main__":
    main()
