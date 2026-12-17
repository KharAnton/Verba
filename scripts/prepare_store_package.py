"""Stage a frozen Verba build and generate its MSIX manifest and image assets."""
import argparse
import importlib.metadata
import re
import shutil
import tomllib
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
U = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
R = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"

ET.register_namespace("", F)
ET.register_namespace("uap", U)
ET.register_namespace("rescap", R)


def package_version(version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected Major.Minor.Patch in pyproject.toml")
    parts = [int(p) for p in version.split(".")]
    if not 1 <= parts[0] <= 65535 or any(p > 65535 for p in parts):
        raise ValueError("Invalid Store version")
    return ".".join(str(p) for p in parts + [0])


def make_manifest(name, publisher, publisher_display_name, display_name, version):
    if not re.fullmatch(r"[A-Za-z0-9.-]{3,50}", name):
        raise ValueError("Use the exact Package/Identity/Name from Partner Center")
    if not publisher.startswith("CN=") or not publisher[3:].strip():
        raise ValueError("Use the exact Package/Identity/Publisher from Partner Center")
    if not publisher_display_name.strip() or not display_name.strip():
        raise ValueError("Display names cannot be empty")
    def tag(ns, local):
        return f"{{{ns}}}{local}"

    manifest = ET.Element(tag(F, "Package"), {"IgnorableNamespaces": "uap rescap"})
    ET.SubElement(manifest, tag(F, "Identity"), {
        "Name": name, "Publisher": publisher, "Version": package_version(version),
        "ProcessorArchitecture": "x64",
    })
    props = ET.SubElement(manifest, tag(F, "Properties"))
    ET.SubElement(props, tag(F, "DisplayName")).text = display_name
    ET.SubElement(props, tag(F, "PublisherDisplayName")).text = publisher_display_name
    ET.SubElement(props, tag(F, "Logo")).text = r"Assets\StoreLogo.png"
    deps = ET.SubElement(manifest, tag(F, "Dependencies"))
    ET.SubElement(deps, tag(F, "TargetDeviceFamily"), {
        "Name": "Windows.Desktop", "MinVersion": "10.0.17763.0",
        "MaxVersionTested": "10.0.26100.0",
    })
    resources = ET.SubElement(manifest, tag(F, "Resources"))
    for language in ("en-us", "uk-ua"):
        ET.SubElement(resources, tag(F, "Resource"), {"Language": language})
    apps = ET.SubElement(manifest, tag(F, "Applications"))
    app = ET.SubElement(apps, tag(F, "Application"), {
        "Id": "Verba", "Executable": "Verba.exe", "EntryPoint": "Windows.FullTrustApplication",
    })
    ET.SubElement(app, tag(U, "VisualElements"), {
        "DisplayName": display_name,
        "Description": "AI-assisted text correction and translation (own API key required)",
        "BackgroundColor": "#181626",
        "Square150x150Logo": r"Assets\Square150x150Logo.png",
        "Square44x44Logo": r"Assets\Square44x44Logo.png",
    })
    caps = ET.SubElement(manifest, tag(F, "Capabilities"))
    ET.SubElement(caps, tag(R, "Capability"), {"Name": "runFullTrust"})
    ET.indent(manifest)
    return ET.ElementTree(manifest)


def write_assets(stage):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter

    source = QImage(str(ROOT / "verba.png"))
    if source.isNull():
        raise RuntimeError("Could not read Verba logo")
    assets = stage / "Assets"
    assets.mkdir()
    for filename, size in (("StoreLogo.png", 50), ("Square44x44Logo.png", 44),
                           ("Square150x150Logo.png", 150)):
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        scaled = source.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        painter = QPainter(image)
        painter.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
        painter.end()
        if not image.save(str(assets / filename), "PNG"):
            raise RuntimeError(f"Could not write {filename}")


def collect_notices(stage):
    """Keep installed dependency notices and a version inventory for license review."""
    notices = stage / "ThirdPartyNotices"
    notices.mkdir()
    lines = []
    for distribution in sorted(importlib.metadata.distributions(),
                               key=lambda item: item.metadata["Name"].lower()):
        name = distribution.metadata["Name"]
        version = distribution.version
        lines.append(f"{name}=={version}")
        dest = notices / re.sub(r"[^a-zA-Z0-9._-]", "_", name)
        for item in distribution.files or []:
            # Include PEP 639 license directories and legacy notice files.
            if "licenses" not in item.parts and not item.name.upper().startswith(
                ("LICENSE", "LICENCE", "COPYING", "NOTICE", "COPYRIGHT")
            ):
                continue
            source = Path(distribution.locate_file(item))
            if source.is_file():
                dest.mkdir(exist_ok=True)
                target = dest / ("_".join(item.parts[-3:]))
                shutil.copyfile(source, target)
    (notices / "dependencies.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE.txt")
    shutil.copyfile(ROOT / "PRIVACY.md", stage / "PRIVACY.md")
    for name in ("COPYING", "COPYING.LESSER", "LICENSE-STORE.md"):
        shutil.copyfile(ROOT / name, stage / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--publisher", required=True)
    parser.add_argument("--publisher-display-name", required=True)
    parser.add_argument("--display-name", default="Verba")
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    url = urlparse(args.source_url)
    if url.scheme != "https" or not url.netloc or url.username or url.password:
        parser.error("Provide a public HTTPS corresponding-source URL")
    if not re.fullmatch(r"[a-fA-F0-9]{40,64}", args.revision):
        parser.error("Provide the Git object ID for this build")
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    manifest = make_manifest(args.name, args.publisher, args.publisher_display_name,
                             args.display_name, version)
    if not (args.frozen / "Verba.exe").is_file() or not (args.frozen / "_internal").is_dir():
        parser.error("Expected the PyInstaller --onedir build directory")
    if args.stage.exists():
        parser.error("Staging directory already exists; choose a fresh directory")
    shutil.copytree(args.frozen, args.stage)
    manifest.write(args.stage / "AppxManifest.xml", encoding="utf-8", xml_declaration=True)
    write_assets(args.stage)
    collect_notices(args.stage)
    (args.stage / "SOURCE_URL.txt").write_text(args.source_url + "\n", encoding="utf-8")
    (args.stage / "SOURCE_REVISION.txt").write_text(args.revision + "\n", encoding="utf-8")
    if args.preview:
        (args.stage / "LOCAL_PREVIEW.txt").write_text(
            "Local testing only. Third-party source review not complete. Do not distribute.\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
