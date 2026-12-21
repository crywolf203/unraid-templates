# HuggingFace Model Downloader on Unraid

This template runs the upstream `ghcr.io/bodaay/huggingfacemodeldownloader:latest` image directly. No custom wrapper image is required.

## Storage layout

| Unraid host path | Container path | Purpose |
|---|---|---|
| `/mnt/ai_models/huggingface` | `/home/hfdownloader/.cache/huggingface` | Standard Hugging Face cache, manifests and human-readable model links |
| `/mnt/ai_models/exports` | `/exports` | Plain-file exports for applications that cannot consume the cache layout |

The cache avoids downloading identical blobs more than once. The export directory is optional at runtime, but the template maps it by default because GGUF consumers, SMB/NFS clients and Ollama imports commonly need ordinary files rather than cache symlinks.

## Installation

Install **HuggingFace Model Downloader** through Community Applications. If it is not listed yet, add this repository under **Settings → Docker → Advanced View → Template repositories**:

```text
https://github.com/crywolf203/unraid-templates
```

The default WebUI is:

```text
http://UNRAID-IP:18080
```

## Permissions

The upstream image runs as UID `1000`. Both mapped host folders must be writable by that UID. If the container starts but downloads fail with `permission denied`, correct the ownership or ACLs on only these two folders; do not make the entire AI-model pool broadly writable.

## Private and gated models

Create a read-only Hugging Face access token and enter it in the masked **Hugging Face Token** field. For gated models, also visit the model page and accept its license before downloading. Never post the token in logs or screenshots.

## Cache versus exports

- Download normally to keep the standard Hugging Face cache layout and deduplicate files.
- Use **Export as real files** in the WebUI when another application needs an ordinary folder.
- Point consuming containers at `/mnt/ai_models/exports` to avoid exposing the entire cache.
- Exporting may use additional disk space because it can create another physical copy of the model.

## Security

The default template exposes the WebUI only through an Unraid bridge port and does not enable application authentication. Keep it on a trusted LAN. Do not expose port `18080` directly to the internet. If remote access is needed, use a VPN or a secured reverse proxy and configure upstream authentication arguments.

## Updates and support

Unraid tracks the upstream `latest` image and will offer container updates when the published image changes. Application bugs belong with the [upstream project](https://github.com/bodaay/HuggingFaceModelDownloader/issues); Unraid path, port and template problems belong in the [template repository](https://github.com/crywolf203/unraid-templates/issues).
