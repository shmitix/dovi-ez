## Development Paused

**Development is paused for now.** With [AetherEngine](https://github.com/superuser404notfound/AetherEngine) and players such as [Rivulet](https://github.com/l984-451/Rivulet) adding Dolby Vision Profile 7 FEL playback, I no longer have a personal need to convert my files to Profile 8.1. And that personal need was the driver behind dovi_convert.

Feel free to fork and continue development as you see fit. This repo remains open for anyone who still wants to use the current version as is. But further development, including bug fixes, has ceased for now.

More details in the [announcement](https://github.com/cryptochrome/dovi_convert/discussions/54) in the discussions tab.

Thanks to everyone who has used the tool, reported issues, and contributed.

---

# dovi_convert

[![Documentation](https://img.shields.io/badge/docs-doviconvert.com-blue)](https://docs.doviconvert.com)
[![Homebrew](https://img.shields.io/homebrew/v/dovi_convert)](https://formulae.brew.sh/formula/dovi_convert)

<br>

**Convert Dolby Vision Profile 7 MKV files to Profile 8.1 for universal playback compatibility.**

## Why?

Most streaming devices (Apple TV, Shield, Amazon Fire*, etc.) don't support Profile 7's Enhancement Layer. They either fall back to HDR10 or blindly strip the layer, potentially ruining the picture.

**dovi_convert** analyzes files first, converts only what's safe, and preserves dynamic metadata for correct Dolby Vision playback.

## What's New (v8.2)

Version 8.2 finally introduces the Backup & Restore feature. It allows you to backup the Dolby Vision enhancement layer before or during a conversion. You can then delete the original file and, as long as you keep the converted file, restore the original at any time using the backed up EL. Benefits: Save tons of disk space. Instead of keeping the original file around, you just store the enhancement layer, which is much smaller. 


Make sure to read the [Changelog](CHANGELOG.md) for full details.

## Documentation

> [!IMPORTANT]
> Reading the documentation before you begin is highly recommended.

**Full documentation, guides, and command reference:**

### **[docs.doviconvert.com](https://docs.doviconvert.com)**

## Compatibility

- **macOS** (tested on macOS 26)
- **Linux** (any modern distribution)
- **Windows** (via WSL2 or Docker)

## Requirements

- Python 3.8+
- ffmpeg, mkvtoolnix, mediainfo, [dovi_tool](https://github.com/quietvoid/dovi_tool)

Missing dependencies are detected and can be installed automatically.

## Quick Start

### Terminal

**Homebrew (macOS/Linux):**

```bash
brew install dovi_convert
```

**Manual Installation:**

```bash
curl -sSLO https://github.com/cryptochrome/dovi_convert/releases/latest/download/dovi_convert.py
chmod +x dovi_convert.py && sudo mv dovi_convert.py /usr/local/bin/dovi_convert
```

### Docker

#### docker run

```bash
docker run -d \
  --name=dovi_convert \
  -e PUID=1000 \
  -e PGID=1000 \
  -e TZ=Europe/Berlin \
  -p 7681:7681 \
  -v /path/to/media:/data \
  --restart unless-stopped \
  cryptochrome/dovi_convert:latest
```

#### docker-compose.yml

```yaml
services:
  dovi_convert:
    image: cryptochrome/dovi_convert:latest
    container_name: dovi_convert
    environment:
      - PUID=1000 # Change to required User ID, if needed
      - PGID=1000 # Change to required Group ID, if needed
      - TZ=Europe/Berlin # Change to your timezone
    volumes:
      - /path/to/media:/data # Change to your media directory
    ports:
      - 7681:7681 # Change left port to your desired port (e. g. 8080:7681)
    restart: unless-stopped
```

Access the web terminal at `http://<your-docker-host>:7681`.

## Web Interface (dovi-ez fork)

This fork adds a small self-hosted web UI **around** the unmodified `dovi_convert.py` script: settings, scan cache, on-demand conversions, job logs and cron-friendly CLI commands. It ships as a separate container and leaves the upstream CLI and Docker image untouched.

- `Dockerfile.web`, `docker-compose.web.yml` — web container and example compose file
- `dovi_web/` — Flask + SQLite app (`sqlite3` from the standard library, no `pip` needed)
- `docs/web.md` — setup, cron and operations notes

### Quick start

```bash
mkdir -p config cache && chown 1000:1000 config cache
docker compose -f docker-compose.web.yml up -d --build
```

Open `http://<your-docker-host>:8080`, then set the media folders (container paths such as `/media/movies`) and the temp folder (`/cache`) in **Réglages**.

The media volume must be mounted read-write: conversions are done in place, with temporary files written into the source folder.

### Cron

From the host, outside any backup window:

```bash
0 3 * * * docker exec dovi-web python3 -m dovi_web.cli scan
30 3 * * * docker exec dovi-web python3 -m dovi_web.cli convert-all
```

Add `--include-simple` to `convert-all` to also convert Simple FEL (`CONVERT*`) files. See [docs/web.md](docs/web.md) for environment variables and details.

## Basic Usage

```bash
dovi_convert scan                     # Analyze files in current directory
dovi_convert convert Movie.mkv        # Convert a single file
dovi_convert convert /path/to/media   # Batch convert directory
```

## Before You Convert

- Not all Profile 7 files should be converted. Some use the Enhancement Layer for brightness expansion, which causes incorrect tone mapping if removed.
- The tool detects these "Complex FEL" files and skips them by default. Don't use `--force` unless you understand the consequences.
- FEL can also contain film grain, noise, and color data. Retaining this data during conversion requires re-encoding, which is out of scope. Your player can't decode FEL anyway, so this data is already inaccessible. You do retain the Dolby Vision dynamic metadata (RPU).
- Original files are backed up automatically. The `--delete` flag removes them permanently.
- Read [Before You Start](https://docs.doviconvert.com/before-you-start) for the full explanation.

## Changelog & Roadmap

- [CHANGELOG.md](CHANGELOG.md) - Version history
- [ROADMAP.md](ROADMAP.md) - Planned features

## Credits

- [dovi_tool](https://github.com/quietvoid/dovi_tool) by quietvoid
- [dovi_scripts](https://github.com/R3S3t9999/dovi_scripts) by R3S3t9999 - for inspiration and knowledge (the OG)
- [FFmpeg](https://ffmpeg.org/)
- [MKVToolNix](https://mkvtoolnix.download/)
- [MediaInfo](https://mediaarea.net/en/MediaInfo)

---
