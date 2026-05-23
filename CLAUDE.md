# sortfootage — Claude Code Context

Part of the EasyEdits skill suite.
Author: kweesbuilds (github.com/kweesbuilds/easyedits)

## What this skill does

Scans a Windows drive for folders containing raw video files, analyses each
clip using LLaVA vision (via Ollama, running locally), and organises them into
a clean labelled folder structure inside one master trip folder.

Flow:
1. User gives a drive letter — script scans for video folders
2. User picks a folder and names the trip
3. Script extracts 2 frames per clip via FFmpeg
4. Frames sent to LLaVA via Ollama for scene label + description
5. Proposed folder tree shown to user
6. User adjusts in plain English if needed
7. On approval — files COPIED (not moved) to organised structure

## Environment

- OS: Windows 11
- Python: 3.14
- FFmpeg: installed via winget
- Ollama: installed via winget, runs as background service
- LLaVA model: llava (4.1GB, pulled via ollama pull llava)

## Output structure

```
<output_base>/
  <trip-slug>/
    <YYYY-MM-DD>/
      <scene-slug>/
        <YYYYMMDD_HHMMSS>_<scene-slug>_<duration>.<ext>
```

## Script location

scripts/sortfootage.py

## Key flags

--scan         Scan drive for video folders
--analyse      Extract frames + LLaVA analysis + propose structure
--execute      Copy files from approved plan JSON
--skip-vision  Skip LLaVA, use date-only grouping (faster, free)

## Error states to know

- "Ollama not running" → user runs `ollama serve` in a terminal
- "LLaVA model not found" → user runs `ollama pull llava`
- "No video files found" → check folder path
- "Drive not found" → check drive letter exists

## Folders skipped during drive scan

windows, program files, appdata, programdata, $recycle.bin,
system volume information, recovery, perflogs, intel, amd, nvidia, drivers

## Note on timestamps

iPhone and Android embed reliable creation timestamps.
GoPro and some DSLRs may lack them — script falls back to file-modified time
and warns the user. Always show the order at preview so user can verify.
