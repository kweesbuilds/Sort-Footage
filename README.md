# sortfootage — EasyEdits Footage Organiser

**AI-powered footage organiser for raw video clips.**

Point it at a drive, tell it the trip name, and it scans for your footage, analyses every clip using a local AI vision model, and organises everything into a clean labelled folder structure — before touching a single file.


---

## What it does

- Scans your entire drive for folders containing video files
- Shows you every folder it found with clip count and size
- Extracts 2 frames per clip using FFmpeg
- Sends frames to LLaVA (local AI vision model) to understand what's in each clip
- Optionally transcribes clips that look visually similar using faster-whisper, appending 1-2 speech keywords to tell them apart
- Proposes a full folder tree with descriptive names and renamed files
- Lets you adjust anything in plain English before committing
- Copies (never moves or deletes) files into the organised structure

**Example output for a Bali trip (with transcript enhancement):**

```
bali-june-2025/
├── 2025-06-14/
│   ├── temple-visit-incense-prayer/
│   │   └── 20250614_083012_temple-visit-incense-prayer_2m34s.mp4
│   ├── temple-visit-market-stalls/
│   │   └── 20250614_091500_temple-visit-market-stalls_45s.mp4
│   └── street-food/
│       └── 20250614_123041_street-food_1m12s.mp4
└── 2025-06-15/
    ├── beach-sunset/
    │   └── 20250615_174522_beach-sunset_3m08s.mp4
    └── hotel-lobby/
        └── 20250615_090011_hotel-lobby_22s.mp4
```

The two temple clips had the same visual label — transcript keywords differentiated them. The beach-sunset and street-food clips had no duplicates, so they stay as vision-only names.

---

## Requirements

| Requirement | Install |
|-------------|---------|
| Python 3.10+ | [python.org](https://python.org) — tick "Add to PATH" |
| FFmpeg | `winget install ffmpeg` |
| Ollama | `winget install Ollama.Ollama` |
| LLaVA model | `ollama pull llava` (~4GB, one time) |
| Claude Code | [code.claude.com](https://code.claude.com) |
| faster-whisper *(optional)* | `pip install faster-whisper` — only needed for transcript enhancement |

---

## Installation

**1. Install dependencies**

```
winget install ffmpeg
winget install Ollama.Ollama
ollama pull llava
```

**2. Copy skill to Claude Code**

```powershell
Copy-Item -Recurse sortfootage "$env:USERPROFILE\.claude\skills\sortfootage"
```

**3. Open Claude Code and run**

```
/sortfootage
```

---

## Usage

Just run `/sortfootage` in Claude Code. It will ask:

1. Which drive to scan (e.g. C, D)
2. Your trip or project name (e.g. "Bali June 2025")
3. Where to put the organised footage

Then it scans, analyses, and shows you the proposed structure. You approve or adjust in plain English, then say "go".

---

## Plain English adjustments — examples

```
rename beach-sunset to sunset-swim
merge temple-visit and street-food into day-1-highlights
don't include the hotel-lobby clips
put all clips in one folder, no subfolders
change the date format to day-1, day-2 instead of actual dates
```

---

## Transcript enhancement (smarter names for similar clips)

Before analysis starts, the skill will ask if you want transcript enhancement. Say yes if you have lots of clips from the same location that might look alike.

When enabled, any clips that get the same visual scene label are automatically transcribed using faster-whisper. 1-2 keywords from what's being said are appended to the folder and filename:

```
temple-visit-incense-prayer/
temple-visit-market-stalls/
```

Clips with no speech (ambient sound, music, silence) keep the vision-only label — nothing breaks.

---

## Skip vision (faster, free)

If you have a large folder and just want date-based sorting without AI scene analysis, tell Claude:

```
sort by date only, skip the vision analysis
```

This uses only file timestamps — no Ollama calls, instant results.

---

## Works great with EasyEdits

sortfootage and EasyEdits are designed to work together:

1. `/sortfootage` — organise your raw clips into labelled folders
2. `/easyedits` — auto-edit your clips, cut silences, export to DaVinci

---

## Troubleshooting

**"Ollama not running"**
Run `ollama serve` in a terminal, then retry.

**"LLaVA model not found"**
Run `ollama pull llava` — takes ~10 minutes to download 4GB.

**"faster-whisper not installed"**
Run `pip install faster-whisper` — only needed if you opted in to transcript enhancement.

**"No video files found"**
Check the drive letter. Make sure your clips are MP4, MOV, AVI, MKV, MTS, M4V.

**Wrong dates on some clips**
GoPro footage sometimes lacks embedded timestamps. The skill warns you and falls back to file-modified time. Double check the order at the preview stage.

---

## License

Custom License — free to use and modify, redistribution for sale requires permission. See LICENSE.md for full terms.

## Author

[kweesbuilds](https://github.com/kweesbuilds/sort-footage)
