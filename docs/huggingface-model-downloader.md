# HuggingFace Model Downloader on Unraid

HuggingFace Model Downloader is a browser-based and command-line tool for downloading AI models and datasets from [Hugging Face](https://huggingface.co). It can inspect a repository before downloading, select individual GGUF quantizations, resume interrupted downloads, verify files, manage the standard Hugging Face cache and export ordinary model files for other applications.

This Unraid template runs the upstream `ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest` image directly. There is no custom wrapper image or separately maintained application fork.

## What it does

- Analyzes Hugging Face repositories before downloading.
- Shows model files, sizes, architectures and available GGUF quantizations.
- Downloads complete repositories or selected files and quantizations.
- Resumes interrupted downloads and verifies large files.
- Supports public, private and gated Hugging Face repositories.
- Stores downloads in the standard Hugging Face cache layout.
- Provides a human-readable model view alongside the cache.
- Exports cached models as plain files for llama.cpp, LM Studio, Ollama imports, SMB/NFS shares and other containers.
- Provides a WebUI for analysis, downloads, job progress, cache browsing, exports and mirror operations.
- Also works as a one-off Docker CLI utility.

It downloads and organizes model files; it does **not** run inference or provide a chat interface. Use software such as Ollama, llama.cpp, LocalAI, ComfyUI or another inference application to load the downloaded files.

## Unraid installation

Install **HuggingFace Model Downloader** through Community Applications.

If it is not visible there yet, add this template repository:

```text
Settings → Docker → Advanced View → Template repositories
```

```text
https://github.com/crywolf203/unraid-templates
```

Then select:

```text
Docker → Add Container → HuggingFace-Model-Downloader
```

The default WebUI address is:

```text
http://UNRAID-IP:18080
```

For example:

```text
http://10.13.1.138:18080
```

## How to use the WebUI

1. Open the WebUI.
2. Go to **Analyze**.
3. Enter a Hugging Face repository ID such as `bartowski/Qwen2.5-7B-Instruct-GGUF`.
4. Analyze the repository to see its files, sizes and model details.
5. For GGUF repositories, select only the quantization you need, such as `Q4_K_M`, instead of downloading every file.
6. Start the download.
7. Follow progress from **Jobs**.
8. Browse completed downloads under **Cache**.
9. If another application needs normal files instead of the Hugging Face cache layout, choose **Export as real files**. Exports are written under `/mnt/ai_models/exports` on Unraid.

For private or gated models, add a Hugging Face token and accept any required model license before starting the download.

## Storage layout

| Unraid host path | Container path | Purpose |
|---|---|---|
| `/mnt/ai_models/huggingface` | `/home/hfdownloader/.cache/huggingface` | Hugging Face cache, download manifests and human-readable model links |
| `/mnt/ai_models/exports` | `/exports` | Plain-file exports for other applications and network shares |

The standard cache deduplicates blobs so identical files are not downloaded repeatedly. The human-readable view uses links into that cache. Exports are ordinary files and may consume additional disk space.

For another Unraid container, map only the directory it needs. For example:

```text
Host:      /mnt/ai_models/exports
Container: /models
Access:    Read Only
```

Read-only access prevents an inference container from accidentally modifying the downloaded models.

## Unraid template settings

| Setting | Default | Required | Description |
|---|---:|:---:|---|
| WebUI | `18080` | Yes | Host TCP port mapped to container port `8080` |
| Hugging Face Cache | `/mnt/ai_models/huggingface` | Yes | Persistent standard cache and human-readable model view |
| Plain-file Exports | `/mnt/ai_models/exports` | Yes | Destination for WebUI exports |
| Hugging Face Token | Blank | No | Masked read token for private or gated repositories |
| Download Timeout | `30` | No | Per-request download timeout in seconds |
| HTTP Proxy | Blank | No | Optional HTTP proxy URL |
| HTTPS Proxy | Blank | No | Optional HTTPS proxy URL |
| Proxy Bypass | `localhost,127.0.0.1` | No | Comma-separated hosts, domains or networks that bypass the proxy |

The template starts the upstream application with:

```text
serve --export-dir=/exports
```

## Environment variables

| Variable | Template field | Example | Purpose |
|---|---|---|---|
| `HF_TOKEN` | Hugging Face Token | `hf_xxxxxxxxx` | Authenticates private and gated downloads |
| `HF_HUB_DOWNLOAD_TIMEOUT` | Download Timeout | `30` | Increases the timeout for slow or unreliable downloads |
| `FIX_PERMISSIONS` | Repair Existing Permissions | `false` | Set `true` for one start only to recursively repair older files, then return it to `false` |
| `HTTP_PROXY` | HTTP Proxy | `http://proxy:8080` | Routes HTTP requests through a proxy |
| `HTTPS_PROXY` | HTTPS Proxy | `http://proxy:8080` | Routes HTTPS requests through a proxy |
| `NO_PROXY` | Proxy Bypass | `localhost,127.0.0.1,10.0.0.0/8` | Bypasses the proxy for selected destinations |
| `HF_HOME` | Not normally changed | `/home/hfdownloader/.cache/huggingface` | Sets the root Hugging Face cache directory |
| `HF_HUB_CACHE` | Advanced upstream option | `/models/hub` | Overrides only the Hub cache subdirectory |

Do not change `HF_HOME` in the Unraid template unless you also change the corresponding container path mapping. Otherwise, downloads may be written inside the disposable container layer.

## Hugging Face token

A token is unnecessary for public repositories.

For private or gated repositories:

1. Sign in to Hugging Face.
2. Accept the model's license or access agreement on its model page.
3. Create a read-only access token.
4. Edit the Unraid container.
5. Enter the token under **Hugging Face Token**.
6. Apply the container update.

The Unraid field is masked, but the token is still stored as a Docker environment variable. Do not publish diagnostics, screenshots or container inspection output containing it.

## Docker Compose example

Create the host directories first and ensure UID `1000` can write to them. Save the following as `compose.yaml`:

```yaml
services:
  huggingface-model-downloader:
    image: ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest
    container_name: huggingface-model-downloader
    restart: unless-stopped
    ports:
      - "18080:8080"
    environment:
      HF_TOKEN: "${HF_TOKEN:-}"
      HF_HUB_DOWNLOAD_TIMEOUT: "30"
      # HTTP_PROXY: "http://proxy.example.com:8080"
      # HTTPS_PROXY: "http://proxy.example.com:8080"
      # NO_PROXY: "localhost,127.0.0.1"
    volumes:
      - /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface
      - /mnt/ai_models/exports:/exports
    command:
      - serve
      - --port
      - "8080"
      - --export-dir
      - /exports
```

If a token is required, keep it outside the Compose file:

```bash
export HF_TOKEN=hf_xxxxxxxxx
docker compose up -d
```

Useful Compose commands:

```bash
docker compose logs -f
docker compose pull
docker compose up -d
docker compose down
```

## Docker CLI examples

### Start the WebUI

Without a Hugging Face token:

```bash
docker run -d \
  --name huggingface-model-downloader \
  --restart unless-stopped \
  -p 18080:8080 \
  -e HF_HUB_DOWNLOAD_TIMEOUT=30 \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  -v /mnt/ai_models/exports:/exports \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  serve --port 8080 --export-dir /exports
```

With a token stored in the current shell:

```bash
export HF_TOKEN=hf_xxxxxxxxx

docker run -d \
  --name huggingface-model-downloader \
  --restart unless-stopped \
  -p 18080:8080 \
  -e HF_TOKEN \
  -e HF_HUB_DOWNLOAD_TIMEOUT=30 \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  -v /mnt/ai_models/exports:/exports \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  serve --port 8080 --export-dir /exports
```

### Analyze a repository without downloading

```bash
docker run --rm \
  -e HF_TOKEN \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  analyze bartowski/Qwen2.5-7B-Instruct-GGUF
```

Omit `-e HF_TOKEN` when no token is needed.

### Download an entire repository

```bash
docker run --rm \
  -e HF_TOKEN \
  -e HF_HUB_DOWNLOAD_TIMEOUT=30 \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  download owner/repository
```

### Download one GGUF quantization

The inline filter below downloads only files matching `Q4_K_M`:

```bash
docker run --rm \
  -e HF_TOKEN \
  -e HF_HUB_DOWNLOAD_TIMEOUT=30 \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  download owner/model-GGUF:q4_k_m
```

### Export a cached model as plain files

```bash
docker run --rm \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  -v /mnt/ai_models/exports:/exports \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  export owner/model-GGUF /exports/owner/model-GGUF
```

### List downloaded repositories

```bash
docker run --rm \
  -v /mnt/ai_models/huggingface:/home/hfdownloader/.cache/huggingface \
  ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest \
  list
```

## Cache versus plain files

Use the normal cache when:

- Transformers, Diffusers or another Hugging Face-compatible application will load the model.
- You want blob deduplication.
- You want resumable downloads and manifest tracking.
- The consuming application understands the standard Hugging Face layout.

Use **Export as real files** when:

- llama.cpp, LM Studio or another application expects a normal GGUF path.
- You want to import a GGUF model into Ollama.
- You are sharing files through SMB or NFS.
- Symlinks would not work correctly for the destination.
- You need a portable folder for copying to another machine.

## Permissions

The Unraid wrapper handles normal first-start permissions automatically:

1. It starts briefly as root.
2. It creates the cache and export directories.
3. It assigns only the required directories to UID/GID `1000:1000`.
4. It starts the unchanged upstream downloader as UID/GID `1000:1000`.

The application does not remain running as root.

If model files were previously created with incorrect ownership, set `FIX_PERMISSIONS=true` for one start. After initialization, change it back to `false`. Recursive repair can take time on a large model cache.

## Security

The default template does not enable application authentication. Keep the WebUI on a trusted LAN.

- Do not forward port `18080` directly from the internet.
- Prefer WireGuard or another VPN for remote access.
- If using a reverse proxy, enable HTTPS and access controls.
- Use a read-only Hugging Face token.
- Do not commit a token to Compose files, scripts or Git repositories.

The upstream server also supports `--auth-user` and `--auth-pass` arguments. These can be appended to the server command, but putting the password directly in Docker arguments makes it visible through container inspection. A secured reverse proxy or VPN is generally preferable.

## Updating

### Unraid

Open the **Docker** tab and select **Check for Updates**. The template follows:

```text
ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest
```

Updating the image does not remove models because both storage locations are bind-mounted outside the container.

### Docker Compose

```bash
docker compose pull
docker compose up -d
```

### Docker CLI

```bash
docker pull ghcr.io/crywolf203/huggingface-model-downloader-unraid:latest
docker stop huggingface-model-downloader
docker rm huggingface-model-downloader
```

Re-run the original `docker run` command after removing the old container. The bind-mounted cache and exports remain intact.

## Troubleshooting

### WebUI does not open

- Confirm the container is running.
- Check whether host port `18080` is already in use.
- Review the container log.
- Confirm the command includes `serve --port 8080`.

### Download fails immediately

- Confirm the repository ID uses `owner/repository`.
- For gated models, accept the license on Hugging Face.
- Confirm the token has read access.
- Check write access to `/mnt/ai_models/huggingface`.

### Interrupted download

Run the same download again. The downloader resumes supported files instead of starting the complete repository over.

### Model is downloaded but another application cannot find it

The application may expect ordinary files rather than the Hugging Face cache. Export the model to `/exports`, then map its host folder from `/mnt/ai_models/exports` into the consuming container.

### Slow or unreliable downloads

Increase `HF_HUB_DOWNLOAD_TIMEOUT`. Proxy users should also verify `HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY`.

## Upstream project and support

- Upstream application: [bodaay/HuggingFaceModelDownloader](https://github.com/bodaay/HuggingFaceModelDownloader)
- Unraid wrapper: [crywolf203/huggingface-model-downloader-unraid](https://github.com/crywolf203/huggingface-model-downloader-unraid)
- Upstream container: [ghcr.io/bodaay/huggingfacemodeldownloader](https://github.com/bodaay/HuggingFaceModelDownloader/pkgs/container/huggingfacemodeldownloader)
- Unraid template: [huggingface-model-downloader.xml](../templates/huggingface-model-downloader.xml)
- Unraid template issues: [crywolf203/unraid-templates issues](https://github.com/crywolf203/unraid-templates/issues)

Report downloader behavior and application bugs upstream. Report Unraid template paths, ports, defaults or documentation problems in the template repository.
