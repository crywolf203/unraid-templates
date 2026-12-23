"""Synchronize configured image mirrors and update all matching Unraid templates."""
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import xml.etree.ElementTree as ET

def run(*args):
    return subprocess.run(args, capture_output=True, check=True).stdout

def digest(image, optional=False):
    result = subprocess.run(["skopeo", "inspect", "--raw", "docker://" + image], capture_output=True)
    if result.returncode:
        if optional:
            return None
        raise RuntimeError(result.stderr.decode(errors="replace"))
    return hashlib.sha256(result.stdout).hexdigest()

def hub_latest(ref):
    if not ref or "@" in ref:
        return False
    parts = ref.split("/")
    if "." in parts[0] or ":" in parts[0] or parts[0] == "localhost":
        if parts[0] not in ("docker.io", "index.docker.io", "registry.hub.docker.com"):
            return False
        parts = parts[1:]
    return bool(parts) and (":" not in parts[-1] or parts[-1].endswith(":latest"))

namespace = os.environ["HUB_NAMESPACE"]
if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", namespace):
    raise ValueError("Invalid Docker Hub namespace")
mappings = json.loads(pathlib.Path("scripts/dockerhub-mirrors.json").read_text())
templates = {p.stem: p for p in pathlib.Path("templates").glob("*.xml")}
missing = set(mappings) - set(templates)
if missing:
    raise ValueError(f"Mapped templates missing: {sorted(missing)}")

plans = []
errors = []
for name, path in sorted(templates.items()):
    xml = path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML in {path}: {exc}") from exc
    ref = (root.findtext("Repository") or "").strip()
    if name in mappings:
        source, target = mappings[name]
        destination = f"{namespace}/{target}:latest"
        # Refuse to overwrite a template whose image was changed independently.
        if ref not in (source, destination) and not re.fullmatch(
            r"[a-z0-9][a-z0-9_-]*/" + re.escape(target) + r":latest", ref
        ):
            errors.append(f"{name}: unexpected image {ref}; review its mapping")
        plans.append((path, xml, source, target))
    elif not hub_latest(ref) and "<!-- ca-update-date: external-registry -->" not in xml:
        errors.append(f"{name}: add a mirror mapping for {ref} or document an exception")
if errors:
    raise ValueError("\n".join(errors))

# Publish all required images before changing any XML.
synced = set()
for _, _, source, target in plans:
    if target in synced:
        continue
    destination = f"docker.io/{namespace}/{target}:latest"
    print(f"Checking {target}", flush=True)
    if digest(source) != digest(destination, optional=True):
        subprocess.run(["skopeo", "copy", "--all", "docker://" + source,
                        "docker://" + destination], check=True)
    else:
        print(f"{target}: already current")
    synced.add(target)

date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
for path, xml, source, target in plans:
    ref = f"{namespace}/{target}:latest"
    registry = f"https://hub.docker.com/r/{namespace}/{target}"
    if f"<Repository>{ref}</Repository>" in xml and f"<Registry>{registry}</Registry>" in xml:
        continue
    for tag, value in {
        "Repository": ref,
        "Registry": registry,
        "Date": date,
        "Changes": f"{date}: Use Docker Hub mirror for image update metadata.",
    }.items():
        xml, count = re.subn(rf"<{tag}>[^<]*</{tag}>", lambda _: f"<{tag}>{value}</{tag}>", xml)
        if count != 1:
            raise ValueError(f"{path}: expected one {tag}, found {count}")
    ET.fromstring(xml)
    path.write_text(xml, encoding="utf-8")
