<p align="center">
  <img src="https://raw.githubusercontent.com/debpalash/VoiceStudio/main/docs/logo.png" alt="VoiceStudio icon" width="140">
</p>

<h1 align="center">VoiceStudio for Unraid</h1>

<p align="center"><strong>Unofficial, community-maintained Unraid templates for local AI voice tools.</strong></p>

<p align="center">
  <a href="https://github.com/debpalash/VoiceStudio/blob/main/LICENSE"><img alt="Upstream license AGPL-3.0" src="https://img.shields.io/badge/Upstream%20license-AGPL--3.0-blue?style=for-the-badge"></a>
  <a href="https://hub.docker.com/r/palashdeb/omnivoice-studio"><img alt="Docker Hub pulls" src="https://img.shields.io/docker/pulls/palashdeb/omnivoice-studio?style=for-the-badge&logo=docker"></a>
  <a href="https://github.com/debpalash/VoiceStudio/pkgs/container/voicestudio"><img alt="GHCR stable" src="https://img.shields.io/badge/GHCR-stable-2496ed?style=for-the-badge&logo=github"></a>
  <img alt="README visits" src="https://visitor-badge.laobi.icu/badge?page_id=crywolf203.unraid-templates.voicestudio&left_color=555&right_color=blue">
</p>

The visit badge uses a third-party counter for badge loads. Docker pulls refer to the upstream Docker Hub mirror. GHCR does not expose an equivalent public pull counter through this badge.

## About

VoiceStudio supports local text-to-speech, voice design, consent-based voice cloning, transcription and dubbing. These templates reference the official upstream images. VoiceStudio's developers do not maintain or endorse this Unraid integration.

## Install

1. Add [this template repository](https://github.com/crywolf203/unraid-templates) under **Settings → Docker → Advanced View → Template repositories**.
2. Open **Docker → Add Container** and choose one VoiceStudio template.
3. Set a unique random API key, choose persistent storage and apply.
4. Open the WebUI on port 3900 and sign in with the key.

| Hardware | Template | Image |
| --- | --- | --- |
| NVIDIA | [NVIDIA](../templates/voicestudio.xml) | `ghcr.io/debpalash/voicestudio:stable` |
| CPU | [CPU](../templates/voicestudio-cpu.xml) | `ghcr.io/debpalash/voicestudio:stable` |
| AMD | [ROCm](../templates/voicestudio-rocm.xml) | `ghcr.io/debpalash/voicestudio:stable-rocm` |

## Documentation

- [Full installation guide](../docs/voicestudio.md) covering variables, paths, Docker Compose, Docker CLI, backups and troubleshooting.
- [Upstream VoiceStudio](https://github.com/debpalash/VoiceStudio)
- [Unraid template issues](https://github.com/crywolf203/unraid-templates/issues)

## Licensing

VoiceStudio is licensed under AGPL-3.0. This template repository uses MIT. Model weights and voices have separate terms. Check each model's license and obtain consent before cloning a voice.

The icon comes from the [upstream project](https://github.com/debpalash/VoiceStudio/blob/main/docs/logo.png).
