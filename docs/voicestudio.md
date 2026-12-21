# VoiceStudio for Unraid

[VoiceStudio project README](../voicestudio/README.md)

This is an unofficial, community-maintained Unraid integration. It uses the official VoiceStudio Docker images. VoiceStudio and its developers do not maintain or endorse these templates. The icon is from the [upstream project](https://github.com/debpalash/VoiceStudio/blob/main/docs/logo.png).

Run [VoiceStudio](https://github.com/debpalash/VoiceStudio) on your Unraid server for local text-to-speech, voice design, consent-based voice cloning, transcription, dubbing and audiobook workflows. The browser interface and inference backend are bundled in the official image. Models download on demand and are stored with application data.

This package uses upstream GHCR images directly. No custom application build or additional database containers are required. The app is AGPL-3.0; model weights and voices have separate licenses. Check the model license before commercial use and obtain permission before cloning anyone's voice.

## Choose a template

| Template | Image | Requirements |
| --- | --- | --- |
| `templates/voicestudio.xml` | `ghcr.io/debpalash/voicestudio:stable` | NVIDIA GPU, working NVIDIA driver and container runtime on Unraid |
| `templates/voicestudio-cpu.xml` | `ghcr.io/debpalash/voicestudio:stable` | CPU inference without GPU passthrough |
| `templates/voicestudio-rocm.xml` | `ghcr.io/debpalash/voicestudio:stable-rocm` | Supported AMD GPU, host amdgpu driver, `/dev/kfd` and `/dev/dri` |

Install only one variant per data directory at a time. The templates use different container names, so stop the old container before switching variants. Back up your data first. NVIDIA is recommended when you have a compatible card installed in the Unraid server. These images target x86-64; ARM64 NVIDIA hosts require upstream's `stable-cuda-arm64` tag and compatible CUDA drivers. Intel XPU acceleration is not available in these images.

## Install in Unraid

1. Add `https://github.com/crywolf203/unraid-templates` under Settings → Docker → Advanced View → Template repositories, then select the desired VoiceStudio template in Docker → Add Container. Alternatively,  copy your chosen XML file to `/boot/config/plugins/dockerMan/templates-user/` on the Unraid server. Create the directory if it does not exist.
2. Open **Docker → Add Container** and select the matching VoiceStudio user template. Review the settings and enter a unique random API key before applying.
3. Choose a persistent application data location. The default is `/mnt/user/appdata/voicestudio`. For faster model loading, use a cache-backed share with enough space.
4. Apply the template, wait for the image pull and startup, then open **WebUI**. The default address is `http://YOUR-UNRAID-IP:3900`.
5. Enter the same API key in the browser when prompted. Select a model and allow time for its download and initial load. Check the container log if startup is slow.

For NVIDIA, install and verify the Unraid NVIDIA driver and container runtime first. The template requests `--runtime=nvidia`. Set `NVIDIA_VISIBLE_DEVICES` to `all` or a specific GPU UUID. If the runtime is unavailable, fix the host driver/runtime or use the CPU template. For ROCm, the template passes `/dev/kfd` and `/dev/dri`; hardware compatibility depends on the host kernel and upstream image. No privileged mode is required by these templates.

Generate a key from an Unraid terminal with `openssl rand -hex 32`. Store it securely. Use HTTPS through a trusted reverse proxy or an encrypted private network for remote access. Do not expose port 3900 directly to the internet. Plain HTTP can expose the key and session to network observers.

## Settings

| Setting | Default | Purpose |
| --- | --- | --- |
| Web UI | `3900` | Host TCP port mapped to container port 3900 |
| Application data | `/mnt/user/appdata/voicestudio` | Persistent projects, voices, settings and model cache |
| `OMNIVOICE_API_KEY` | Empty, required | Administrator sign-in key; supply a long random value |
| `OMNIVOICE_DATA_DIR` | `/app/omnivoice_data` | Container data path. Keep aligned with the mapping |
| `OMNIVOICE_ANALYTICS_DISABLED` | `1` | Disable optional analytics |
| `NVIDIA_VISIBLE_DEVICES` | `all` | NVIDIA template only, selects GPUs |
| `NVIDIA_DRIVER_CAPABILITIES` | `compute,utility` | NVIDIA template only, enables CUDA compute and diagnostics |

The upstream image places the Hugging Face cache under the data directory. Allow additional disk space for each model. The container runs as root and may create root-owned files in the mapped directory.

## Docker Compose

Clone this repository and enter the `voicestudio/` directory. Copy `.env.example` to `.env` and set `OMNIVOICE_API_KEY` to your generated key. Adjust the port and data path if needed. Run one of the following from this directory.

```bash
# CPU
docker compose -f compose.yaml up -d

# NVIDIA
docker compose -f compose.yaml -f compose.nvidia.yaml up -d

# AMD ROCm
docker compose -f compose.yaml -f compose.rocm.yaml up -d
```

The NVIDIA override requires a working NVIDIA container runtime. Compose and the Unraid Docker template are alternative deployment methods. Avoid running both against the same port and data directory.

## Docker CLI

Set the key in your shell first. The following examples assume the default data path and port. Choose one command.

```bash
export OMNIVOICE_API_KEY="$(openssl rand -hex 32)"
# Save this key securely for browser sign-in.

# CPU
docker run -d --name voicestudio --restart unless-stopped \
  -p 3900:3900 -e OMNIVOICE_API_KEY \
  -e OMNIVOICE_DATA_DIR=/app/omnivoice_data -e OMNIVOICE_ANALYTICS_DISABLED=1 \
  -v /mnt/user/appdata/voicestudio:/app/omnivoice_data \
  ghcr.io/debpalash/voicestudio:stable

# NVIDIA
docker run -d --name voicestudio --restart unless-stopped --gpus all \
  -p 3900:3900 -e OMNIVOICE_API_KEY \
  -e OMNIVOICE_DATA_DIR=/app/omnivoice_data -e OMNIVOICE_ANALYTICS_DISABLED=1 \
  -v /mnt/user/appdata/voicestudio:/app/omnivoice_data \
  ghcr.io/debpalash/voicestudio:stable

# AMD ROCm
docker run -d --name voicestudio --restart unless-stopped --device /dev/kfd --device /dev/dri \
  -p 3900:3900 -e OMNIVOICE_API_KEY \
  -e OMNIVOICE_DATA_DIR=/app/omnivoice_data -e OMNIVOICE_ANALYTICS_DISABLED=1 \
  -v /mnt/user/appdata/voicestudio:/app/omnivoice_data \
  ghcr.io/debpalash/voicestudio:stable-rocm
```

## Updates and backups

Unraid can check for image updates using its normal Docker update mechanism. The `stable` tags follow upstream releases. To pin a release, change the image tag to an upstream version such as `X.Y.Z` or `X.Y.Z-rocm`. `latest` follows upstream's rolling main branch.

Back up the application data directory before updating. Stop VoiceStudio while copying it for a consistent database backup. Restore the directory to the same path and retain the API key if you need to recover. Updates can migrate the database, so keep the pre-update backup for rollback.

For Compose, run `pull` using the same `-f` arguments used for `up -d`, then repeat `up -d`. For Unraid, use **Check for Updates** and **Update** on the container. Avoid automatic updates without a current backup.

## Troubleshooting

- Check logs with `docker logs -f VoiceStudio-NVIDIA` or substitute your container name.
- Check readiness at `http://YOUR-UNRAID-IP:3900/health`. Startup can return 503 while initialization runs.
- For NVIDIA, check `nvidia-smi` on the host and in the container using `docker exec VoiceStudio-NVIDIA nvidia-smi`. Check VoiceStudio's performance settings for the selected device.
- For ROCm, check host device nodes and run `docker exec VoiceStudio-ROCm python3 -c "import torch; print(torch.cuda.is_available())"`. A visible device alone does not guarantee successful GPU inference.
- If sign-in fails, verify the API key in the container configuration. If using a hostname or reverse proxy, consult the upstream authentication and Docker guides for allowed hosts and origins.

## Maintenance

The templates use official upstream images directly. The Compose and CLI examples below can be used independently of the Unraid template.

Upstream references

- [VoiceStudio repository](https://github.com/debpalash/VoiceStudio)
- [Docker installation guide](https://github.com/debpalash/VoiceStudio/blob/main/docs/install/docker.md)
- [Official GHCR images](https://github.com/debpalash/VoiceStudio/pkgs/container/voicestudio)
