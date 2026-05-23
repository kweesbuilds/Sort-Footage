# Changelog

All notable changes to Sort-Footage will be documented here.

Format: [Semantic Versioning](https://semver.org) — `MAJOR.MINOR.PATCH`

---

## [1.0.0] — 2025

### Initial release

**Core features**
- Scan any Windows drive for folders containing video files
- Detects recording order from embedded timestamps (falls back to file-modified time with warning)
- Extracts 2 frames per clip via FFmpeg
- Sends frames to LLaVA vision model via Ollama (local, free, no API key)
- Generates descriptive scene labels and filenames from visual analysis
- Proposes full folder tree in master trip folder before touching anything
- Plain English adjustments at preview stage
- Final approval required before any files are copied
- Copies only — original files never moved or deleted
- Skip vision flag for date-only sorting (faster, zero AI cost)
- Windows support (Python 3.10+, FFmpeg, Ollama)

**Known limitations in v1.0.0**
- Single folder analysis only (not recursive subfolder sorting)
- LLaVA scene labels may be generic for very short clips under 5 seconds
- GoPro and some DSLR files may lack embedded timestamps — falls back to file-mtime
