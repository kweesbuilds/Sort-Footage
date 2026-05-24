# sortfootage — Claude Code Context

Part of the EasyEdits skill suite.
Author: kweesbuilds (github.com/kweesbuilds/easyedits)

## What this skill does

Scans a Windows drive for folders containing raw video files, analyses each
clip using LLaVA vision (via Ollama, running locally), and organises them into
a clean labelled folder structure inside one master trip folder.

Optionally transcribes clips that share the same visual scene label using
faster-whisper, appending 1-2 speech keywords to their names to tell them apart.

Flow:
1. User gives a drive letter — script scans for video folders
2. User picks a folder and names the trip
3. User is asked whether to enable transcript enhancement
4. Script extracts 2 frames per clip via FFmpeg
5. Frames sent to LLaVA via Ollama for scene label + description
6. (If transcribe enabled) Clips sharing a scene label are transcribed;
   1-2 keywords from speech appended to scene slug. Silent clips keep vision label.
7. Proposed folder tree shown to user
8. User adjusts in plain English if needed
9. On approval — files COPIED (not moved) to organised structure

## Environment

- OS: Windows 11
- Python: 3.14
- FFmpeg: installed via winget
- Ollama: installed via winget, runs as background service
- LLaVA model: llava (4.1GB, pulled via ollama pull llava)
- faster-whisper: pip install faster-whisper (optional, for transcript enhancement)

## Output structure

```
<output_base>/
  <trip-slug>/
    <YYYY-MM-DD>/
      <scene-slug>/
        <YYYYMMDD_HHMMSS>_<scene-slug>_<duration>.<ext>

  With transcript keywords (similar clips):
      <scene-slug>-<keyword1>-<keyword2>/
        <YYYYMMDD_HHMMSS>_<scene-slug>-<keyword1>-<keyword2>_<duration>.<ext>
```

## Script location

scripts/sortfootage.py

## Key flags

--scan         Scan drive for video folders
--analyse      Extract frames + LLaVA analysis + propose structure
--execute      Copy files from approved plan JSON
--skip-vision  Skip LLaVA, use date-only grouping (faster, free)
--transcribe   After LLaVA pass, transcribe clips with duplicate scene labels
               and append 1-2 speech keywords to differentiate them

## Error states to know

- "Ollama not running" → user runs `ollama serve` in a terminal
- "LLaVA model not found" → user runs `ollama pull llava`
- "faster-whisper not installed" → user runs `pip install faster-whisper`
- "No video files found" → check folder path
- "Drive not found" → check drive letter exists

## Folders skipped during drive scan

windows, program files, appdata, programdata, $recycle.bin,
system volume information, recovery, perflogs, intel, amd, nvidia, drivers

## Note on timestamps

iPhone and Android embed reliable creation timestamps.
GoPro and some DSLRs may lack them — script falls back to file-modified time
and warns the user. Always show the order at preview so user can verify.
