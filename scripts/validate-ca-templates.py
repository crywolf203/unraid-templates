"""Validate all Community Applications templates before publishing.

Rules: https://ca.unraid.net/submit/help/repository-xml
       https://ca.unraid.net/submit/help/xml-field-reference
Run without network access by default; --check-remote checks image manifests
and external image URLs as well. No container images are downloaded or run.
"""
import argparse
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CATEGORIES = set("""
AI: Backup: Cloud: Crypto: Downloaders: Drivers: GameServers:
HomeAutomation: MediaApp: MediaApp:Books MediaApp:Music MediaApp:Photos
MediaApp:Video MediaApp:Other MediaServer: MediaServer:Books MediaServer:Music
MediaServer:Photos MediaServer:Video MediaServer:Other Network: Network:DNS
Network:FTP Network:Management Network:Messenger Network:Proxy Network:Voip
Network:VPN Network:Privacy Network:Web Network:Other Plugins: Productivity:
Security: Tools: Tools:System Tools:Utilities Other:
""".split())
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
IMAGE = re.compile(r"[a-z0-9][a-z0-9._:/-]*(?::[A-Za-z0-9_][A-Za-z0-9_.-]*)?(?:@sha256:[0-9a-f]{64})?")
OWNER_PATH = "/crywolf203/unraid-templates/main/"


def value(element, field):
    return (element.findtext(field) or "").strip()


def approved_host(host):
    return host in {"raw.githubusercontent.com", "github.com", "gitlab.com", "cdn.jsdelivr.net"} or (
        host.endswith(".github.io") or host.endswith(".gitlab.io")
    )


def web_url(url):
    parts = urllib.parse.urlsplit(url)
    return parts.scheme in {"http", "https"} and bool(parts.hostname) and not parts.username and not parts.password


def tagged_image(ref, tag):
    path = ref.split("@", 1)[0]
    if ":" in path.rsplit("/", 1)[-1]:
        path = path.rsplit(":", 1)[0]
    return f"{path}:{tag}"


def inspect(root_dir):
    errors = []
    images = set()
    external_icons = set()
    names = {}
    templates = sorted((root_dir / "templates").rglob("*.xml"))

    def error(path, message):
        errors.append(f"{path.relative_to(root_dir)}: {message}")

    def parse(path):
        try:
            return ET.parse(path).getroot()
        except (ET.ParseError, OSError) as exc:
            error(path, f"cannot read XML: {exc}")
            return None

    def image_urls(path, root):
        for elem in root.iter():
            if elem.tag not in {"Icon", "Icon-azure", "Icon-black", "Icon-gray", "Icon-white", "Screenshot", "Photo"}:
                continue
            url = (elem.text or "").strip()
            if not url:
                error(path, f"empty {elem.tag}")
                continue
            parts = urllib.parse.urlsplit(url)
            host = parts.hostname or ""
            if not web_url(url) or not approved_host(host):
                error(path, f"{elem.tag} must use an approved image host: {url}")
                continue
            # Check files from this repository in the actual PR checkout, not main.
            if host == "raw.githubusercontent.com" and parts.path.startswith(OWNER_PATH):
                asset = (root_dir / urllib.parse.unquote(parts.path[len(OWNER_PATH):])).resolve()
                if not asset.is_relative_to(root_dir.resolve()) or not asset.is_file():
                    error(path, f"{elem.tag} points to a missing repository file: {url}")
                elif asset.suffix.lower() not in {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".ico", ".avif"}:
                    error(path, f"{elem.tag} does not point to a recognized image file: {url}")
            else:
                external_icons.add(url)

    def image_ref(path, ref):
        if not ref or not IMAGE.fullmatch(ref):
            error(path, f"invalid Docker image reference: {ref!r}")
        else:
            images.add(ref)

    profile = root_dir / "ca_profile.xml"
    info = parse(profile)
    if info is not None:
        if info.tag != "CommunityApplications" or not value(info, "Profile"):
            error(profile, "expected CommunityApplications with a non-empty Profile")
        image_urls(profile, info)
    if not (root_dir / "LICENSE").is_file():
        errors.append("Missing repository LICENSE")
    if not templates:
        errors.append("No templates/*.xml files found")
    for path in templates:
        root = parse(path)
        if root is None:
            continue
        if root.tag != "Container" or root.get("version") != "2":
            error(path, 'expected <Container version="2">')
            continue
        name = value(root, "Name")
        if not NAME.fullmatch(name):
            error(path, f"invalid container Name: {name!r}")
        elif name.casefold() in names:
            error(path, f"duplicate Name {name!r} (also {names[name.casefold()]})")
        else:
            names[name.casefold()] = str(path.relative_to(root_dir))
        if not value(root, "Overview"):
            error(path, "missing Overview")
        if not (value(root, "Support") or value(root, "Project")):
            error(path, "missing Support or Project")
        for field in ("Support", "Project", "Registry", "TemplateURL"):
            url = value(root, field)
            if url and not web_url(url):
                error(path, f"invalid {field} URL")
        ref = value(root, "Repository")
        image_ref(path, ref)
        cats = value(root, "Category").split()
        if not cats:
            error(path, "missing Category")
        for cat in cats:
            if cat not in CATEGORIES:
                error(path, f"unsupported Category: {cat}")
        if len(root.findall("ExtraSearchTerms")) > 1:
            error(path, "ExtraSearchTerms must appear at most once")
        if not value(root, "Icon"):
            error(path, "missing Icon")
        image_urls(path, root)
        # Validate optional branch variants as well as the default image.
        for branch in root.findall("Branch"):
            tag = value(branch, "Tag")
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", tag):
                error(path, f"invalid Branch Tag: {tag!r}")
            elif ref:
                image_ref(path, value(branch, "Repository") or tagged_image(ref, tag))

    return errors, images, external_icons, len(templates)


def retry(check):
    for attempt in range(3):
        try:
            check()
            return None
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            last = str(exc)
            if attempt < 2:
                time.sleep(2 ** attempt)
    return last


def check_icon(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Unraid-template-validation/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        content_type = response.headers.get_content_type()
        data = response.read(4096)
        if not data or not (
            content_type.startswith("image/") or
            data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8", b"GIF8")) or
            b"<svg" in data.lower() or
            (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        ):
            raise ValueError(f"not an image (HTTP {response.status}, {content_type})")


def check_image(ref):
    result = subprocess.run(
        ["docker", "buildx", "imagetools", "inspect", ref],
        capture_output=True, text=True, timeout=90,
    )
    if result.returncode:
        raise ValueError((result.stderr or result.stdout).strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1])
    parser.add_argument("--check-remote", action="store_true")
    args = parser.parse_args()
    errors, images, icons, count = inspect(args.root.resolve())
    if args.check_remote and not errors:
        for url in sorted(icons):
            print(f"Checking image URL: {url}", flush=True)
            failed = retry(lambda: check_icon(url))
            if failed:
                errors.append(f"Image URL {url}: {failed}")
        for image in sorted(images):
            print(f"Checking Docker manifest: {image}", flush=True)
            failed = retry(lambda: check_image(image))
            if failed:
                errors.append(f"Docker image {image}: {failed}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {count} templates and ca_profile.xml." + (" Remote checks passed." if args.check_remote else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
