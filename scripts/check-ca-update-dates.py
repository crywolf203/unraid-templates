"""Check changed Unraid image references for Docker Hub date compatibility."""
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def repository(xml):
    return (ET.fromstring(xml).findtext("Repository") or "").strip()

def hub_latest(ref):
    if not ref or "@" in ref:
        return False
    parts = ref.split("/")
    if "." in parts[0] or ":" in parts[0] or parts[0] == "localhost":
        if parts[0] not in ("docker.io", "index.docker.io", "registry.hub.docker.com"):
            return False
        parts = parts[1:]
    if not parts:
        return False
    last = parts[-1]
    return ":" not in last or last.rsplit(":", 1)[1] == "latest"

base = sys.argv[1]
paths = git("diff", "--name-only", "--diff-filter=AM", base, "HEAD", "--", "templates").splitlines()
errors = []
for name in paths:
    if not name.endswith(".xml"):
        continue
    xml = pathlib.Path(name).read_text(encoding="utf-8")
    ref = repository(xml)
    old = subprocess.run(["git", "show", f"{base}:{name}"], capture_output=True, text=True)
    if old.returncode == 0 and repository(old.stdout) == ref:
        continue
    if hub_latest(ref):
        continue
    # Explicit opt-out for images that must remain on another registry or tag.
    if "<!-- ca-update-date: external-registry -->" in xml:
        print(f"Documented exception: {name} ({ref})")
        continue
    errors.append(f"{name}: {ref!r} may show Last Update: Unknown in CA")
if errors:
    print("\n".join(errors))
    print("Use a published Docker Hub :latest image, or document an intentional exception with <!-- ca-update-date: external-registry -->.")
    sys.exit(1)
print("Changed image references passed the Community Applications date check.")
