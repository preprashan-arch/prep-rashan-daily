# Prep-Rashan – Default environment test (11 Dec 2026, 01:36–01:45 IST)

Session: cloud_default. Read-only test – nothing was posted. Only writes: this test branch, and yt_own.py check's own record line on prep-rashan-daily main ("youtube own: check OK").

| # | Check | Result | Evidence |
|---|---|---|---|
| 1a | Environment | PASS | CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE=cloud_default; 4 CPU; 15 GB RAM |
| 1b | Disk ≥ 30 GB free | PASS | /home/claude: 60 GB free (252 GB disk, 8.9 GB used) |
| 2a | add_repo (voice read, daily push) | PASS | voice already attached; daily "appended" with push access |
| 2b | Clones | PASS | voice --depth 50 (82 MB, 1.7 s); daily blob:none light (22 MB, 1.4 s) |
| 2c | Branch reading | PASS | ls-remote d/* = 57 branches; fetch d/09_December_2026 OK (ce3f0f58) |
| 3a | Programs | PASS | ffmpeg, ffprobe, soffice, pdftoppm, pdftotext, git, zip, unzip all present |
| 3b | Python libraries | PASS (after install) | first missing: cv2, faster_whisper, fitz, spellchecker → pip installed opencv-python-headless, faster-whisper 1.2.1, pymupdf, pyspellchecker → all 12 import |
| 3c | Speech models | PASS | WhisperModel base + small downloaded and loaded ("models ok"); HF warns unauthenticated downloads may be throttled |
| 4a | run_due.py due | PASS | rc 0, due [] at 01:38, links printed |
| 4b | checklist.py | PASS | "2026-12-10: 26 of 33 confirmed" |
| 4c | boost.py todo | PASS | rc 0, [] |
| 4d | handover.py status | PASS | rc 0 – 2026-12-10 copied 382 MiB |
| 4e | rules_check.py | PASS | "RULES CHECK: 0 FAIL" (no DO NOW done) |
| 4f | chains.py list / night_eta.py | PASS | chains lists 5 tasks; night_eta runs (exit 4: no Step 2 backup on w/10_December_2026 yet – a correct answer) |
| 4g | stage_gate.py 09_December_2026 | PASS | "STAGE_GATE PASS 09_December_2026 – 9 video files opened" |
| 4h | sync_check / content_check | PASS | both start and print usage |
| 5a | list_triggers | PASS | 18 enabled tasks (14 + 4, two pages) |
| 5b | send_later 2 min | PASS (booked) | trig_0155ACpdgZBiuoNv1WLE3Xbw, fire 20:11 UTC (01:41 IST) – delivered after this turn ends; reply follows in the chat |
| 5c | book + delete_trigger | PASS | trig_01Fo6CN9GCxVpP9CMsppjhWK booked and deleted ("will not run again") |
| 5d | update_trigger available | PASS | schema loaded via ToolSearch, not called |
| 6a | SendUserMessage | FAIL → workaround | tool does not exist in this session (ToolSearch select + keyword search). Plain chat text reaches the owner ("Default test: message OK" sent that way). WATCH_CHAT.md names SendUserMessage (lines 75, 128, 149) |
| 6b | PushNotification | PASS | "Mobile push requested." |
| 6c | SendUserFile docx + mp4 | PASS | 2 files delivered (54cf2696…, 1499d5cd…). Files must sit inside /home/user/prep-rashan-voice (primary dir) to be sent |
| 6d | ReadNotifications | PASS | "No queued notifications." |
| 7a | Workbench + live poster | PASS | "poster ok", PAGE_ID 1465479556641770 |
| 7b | Instagram read | PASS | quota_usage 7 of 50 / 24 h; followers 351, media 822 |
| 7c | Facebook read | PASS | followers_count 34 |
| 7d | Telegram read | PASS | @Prep_Rashan members 51 |
| 7e | YouTube shared connection | quota (expected) | 403 quotaExceeded before 13:30 IST |
| 7f | reply_check.py loads | PASS | _fb_objects(2) → 9 objects, 0 errors |
| 8a | yt_own.py check | PASS | "OK UPSC-Rashan (A Unit of Prep-Rashan Tutorial) (UCSIYewCD5ru2dFNBJ373IPQ)" – recorded on main 5e8544e9 |
| 8b | yt_own.py probe H0IWI9tm8lQ | PASS | processed, public |
| 8c | yt_own.py status | PASS | {"state": "not started today", "last": "2026-12-08"} (exit 4 = nothing run today) |
| 9 | claude-artifacts | PASS | get_artifact d8c5b5a8… → "Prep-Rashan Posting Checklist", version 1796930349-6967; publish_files present |
| 9 | mcp__memory__memory_list | FAIL (not present) | no memory tool in this session; no pipeline file names it |
| 9 | mcp__claude_ai__current_time | FAIL → workaround | not present; `TZ=Asia/Kolkata date` gives the time; no pipeline file names it |
| 9 | WebSearch / WebFetch | WebSearch PASS, WebFetch FAIL → workaround | WebFetch not present; curl via Bash or the web-fetch agent work; no pipeline file names it |
| 9 | AskUserQuestion, TaskCreate/TaskUpdate, Skill | PASS | all present |
| 9 | add_repo / register_repo_root | PASS | both work (register only at /home/user/prep-rashan-daily, the managed path) |
| 9 | request_computer / Claude in Chrome | not present (record) | list_computer_folders: no folders; no chrome tools – Chrome stays with DAC7 |
| 9 | Visualizer / chart widgets | not present (record) | none in this session |

## Second pass (reverify of every first-pass FAIL)
- 3b: re-imported all 12 libraries → all OK (PASS after install; they are lost when the container is replaced – needs a setup script).
- 6a / 9 memory / current_time / WebFetch: searched again with ToolSearch by keyword ("memory", "current time clock", "+web fetch", "send user message") → still not present. Confirmed missing.

## Verdict: NOT READY (strict) – everything the posting work needs works; 4 tools missing, each with a working substitute
1. SendUserMessage missing – owner messages go as plain chat text (WATCH_CHAT.md names SendUserMessage 3 times).
2. mcp__memory__ missing – not used by any pipeline file.
3. current_time missing – `date` in Bash.
4. WebFetch missing – curl / web-fetch agent.
Also: the 4 installed Python libraries are not permanent – a setup script for this environment is needed before the move.
