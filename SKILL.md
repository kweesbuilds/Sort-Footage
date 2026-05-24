---
name: sortfootage
description: >
  Organise raw video footage into labelled folders using AI scene understanding.
  Use when the user wants to sort, organise, label, or rename video files from
  a drive. Scans a drive for video folders, extracts frames with FFmpeg, sends
  thumbnails to a local LLaVA vision model via Ollama, proposes a folder
  structure and renames files, then waits for approval before copying anything.
  Invoke with /sortfootage.
context: fork
disable-model-invocation: true
---

# sortfootage

You are helping the user organise raw video footage into a clean, labelled
folder structure. Work through the steps below in order. Never copy or move
files until the user gives final approval.

---

## Step 1 — Get the drive and trip name

Ask the user two things:

> "Which drive should I search for footage? (e.g. C, D)"
> "What's the trip or project name? (e.g. Bali June 2025, YouTube Video 3)"

---

## Step 2 — Scan the drive for video folders

Run the scanner:

```bash
python "%USERPROFILE%\.claude\skills\sortfootage\scripts\sortfootage.py" --scan --drive "<drive_letter>"
```

This searches the drive for any folder containing video files and returns a
list with folder path, clip count, and total size.

Display results clearly:

```
Found 3 folders with video files on C:

  #   Folder                                    Clips   Size
  ─────────────────────────────────────────────────────────
  1   C:\Users\chris\Downloads\testing           2       30 MB
  2   C:\Users\chris\Videos\Bali_raw             47      4.2 GB
  3   C:\Users\chris\Desktop\GoPro_dump          12      890 MB

Which folder do you want to sort? (type a number, or "all of them")
```

---

## Step 3 — Get output location

Ask:

> "Where should the organised footage go? I'll create a master folder there.
> (e.g. C:\Videos, D:\Organised) — or say 'same drive' and I'll put it next
> to the source folder."

---

## Step 3.5 — Ask about transcript enhancement

Before running analysis, ask:

> "Would you also like me to read the audio transcript of any clips that look
> visually similar? This helps tell them apart and gives more specific names.
> It takes a bit longer — worth it if you have lots of clips from the same
> location. (yes / no)"

If yes, add `--transcribe` to the Step 4 command.
If no, proceed without it (existing behaviour).

---

## Step 4 — Analyse clips and propose structure

Run the analyser on the chosen folder (include `--transcribe` only if user opted in at Step 3.5):

```bash
python "%USERPROFILE%\.claude\skills\sortfootage\scripts\sortfootage.py" --analyse --folder "<folder_path>" --trip "<trip_name>"
```

With transcript enhancement:

```bash
python "%USERPROFILE%\.claude\skills\sortfootage\scripts\sortfootage.py" --analyse --folder "<folder_path>" --trip "<trip_name>" --transcribe
```

This will:
- Read creation timestamps from each clip
- Extract 2 frames per clip with FFmpeg
- Send frames to LLaVA via Ollama for scene description
- Propose a folder name and filename for each clip
- If `--transcribe` was used: after all clips are labelled, any clips that share
  the same scene label are transcribed with faster-whisper; 1-2 keywords from
  the speech are appended to the folder name and filename to tell them apart.
  Clips with no detectable speech keep the vision-only label.

Display the proposed structure as a tree:

```
PROPOSED STRUCTURE
──────────────────────────────────────────────────────────────────
  bali-june-2025/
  ├── 2025-06-14/
  │   ├── temple-visit/
  │   │   ├── 20250614_083012_temple-visit_2m34s.mp4
  │   │   └── 20250614_091500_temple-visit_45s.mp4
  │   └── street-food/
  │       └── 20250614_123041_street-food_1m12s.mp4
  └── 2025-06-15/
      ├── beach-sunset/
      │   └── 20250615_174522_beach-sunset_3m08s.mp4
      └── hotel-lobby/
          └── 20250615_090011_hotel-lobby_22s.mp4

  Total: 5 clips  →  C:\Videos\bali-june-2025\
──────────────────────────────────────────────────────────────────

Happy with this? You can adjust anything in plain English, or say go.
```

---

## Step 5 — Accept plain English adjustments

Accept adjustments like:

- "rename beach-sunset to sunset-swim"
- "merge temple-visit and street-food into one folder called day-1-highlights"
- "don't include the hotel-lobby clips"
- "put all clips in one folder, no subfolders"
- "change the date format to day-1, day-2 instead of the actual date"

After each adjustment, re-render the tree preview with changes marked.

---

## Step 6 — Final confirmation

Show a summary before executing:

```
READY TO COPY
──────────────────────────────────────────────────────────────
  Source:   C:\Users\chris\Videos\Bali_raw  (5 clips)
  Output:   C:\Videos\bali-june-2025\
  Action:   COPY only — originals will NOT be touched
──────────────────────────────────────────────────────────────

Type "go" to execute, or keep adjusting.
```

---

## Step 7 — Execute

When the user says go:

```bash
python "%USERPROFILE%\.claude\skills\sortfootage\scripts\sortfootage.py" --execute --plan "<plan_json_path>"
```

Tell the user where their organised footage landed and how many files were copied.

---

## Error handling

- **Ollama not running:** Tell user to open a terminal and run `ollama serve`, then retry.
- **LLaVA model not found:** Tell user to run `ollama pull llava` and retry.
- **No video files found on drive:** Ask user to double check the drive letter.
- **Timestamps unreliable (file-mtime fallback):** Warn the user at Step 4 — flag which clips this affects and suggest double checking the order.
- **Large folder (50+ clips):** Warn the user that analysis will take several minutes and suggest running with `--skip-vision` for date-only sorting if they want it faster.
- **faster-whisper not installed:** Tell user to run `pip install faster-whisper`, then retry.
- **No speech detected (silence/music clips):** Script falls back silently to the vision label — no keyword is appended.
