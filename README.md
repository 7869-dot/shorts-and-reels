# Views

Stage 1 offline rehearsal for a remote-only AI Art pipeline. No API key is
needed. There is no live rendering, billing or publishing command. Do not put
keys, account data or webhook URLs in this project, including its OneDrive
folder.

## Command Prompt

Using Python 3.11+ with the packages in requirements.txt already available,
open Command Prompt in Views and run these commands.

```bat
python -m unittest -v
python studio.py dry-run
python studio.py status
python studio.py backup
python dashboard.py
```

Open http://127.0.0.1:8000/ for the temporary stop console and the last 30 simulated runs.
The backup command saves an integrity-checked SQLite snapshot in runtime/backups.
Use Ctrl+C to close the dashboard server. In a second Command Prompt in
Views, use `python studio.py stop` to latch the production stop. Confirm
`Stopped: True` via status. The stop survives a restart. No automatic reset.
Tests use temporary databases and do not touch the operational stop.

## What the rehearsal proves

SQLite reserves one slot per UTC day. Each block of five reserved slots gets
one experimental opening. These assignments are for testing only. Rejected
slots count in the rehearsal and must never be used as published experiment
data. The critic fixture returns fixed scores. The winner's prompt goes
into a fresh 15-second vertical request and must pass a second check.
Files ending in .fixture are synthetic test bytes, never playable videos.
A second same-day invocation skips the slot. An interrupted run stays
reserved. Uncertain operations require reconciliation before resubmission.

## Cost boundaries

Google Gemini Omni 1.2 Flash is a candidate pending provider confirmation.
The output-only estimate is $1.702872 for two 3-second 360p drafts and one
15-second 1080p output at the documented standard token rates.
Inputs, critic calls, taxes, failed jobs and retries are excluded.
This is not a spending authorization or a maximum.
See [pricing](https://aistudio.google.com/docs/pricing) and
[video formats](https://aistudio.google.com/docs/omni).

## Remaining gates

Before live use, verify provider access, eligible balance, expiry and a
hard spending boundary. Verify actual response schemas, validate media
duration, resolution, sound, originality and licensing, and add recovery
and scheduled backups. No generated code is executed. Sandbox and protected filesystem
permissions are required before agent-written code runs. No automatic
promotion, YouTube integration or performance learning is active.
Keep this repository private. Review every staged path before pushing.
