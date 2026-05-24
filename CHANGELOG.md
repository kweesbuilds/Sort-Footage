# Changelog

All notable changes to Sort-Footage will be documented here.

Format: [Semantic Versioning](https://semver.org) — `MAJOR.MINOR.PATCH`

---

## [1.1.0] — 2026-05-24

### Transcript enhancement

- New `--transcribe` flag: after the LLaVA vision pass, clips that share the same scene label are transcribed with faster-whisper (medium/cpu/int8 — same model as EasyEdits)
- 1-2 speech keywords extracted and appended to scene slug in both folder name and filename (e.g. `temple-visit-incense-prayer`)
- Clips with no detectable speech fall back to vision-only label silently
- Skill now asks the user upfront (Step 3.5) whether to enable transcript enhancement before analysis begins
- `transcript_keywords` field added to plan JSON output per clip
- faster-whisper dependency documented as optional in README and requirements table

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
