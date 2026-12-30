# Road Se Roof Tak: daily reel runbook
Channel: https://www.youtube.com/channel/UCKZZDdP5gzHI2odbgSxiFFw . One new reel Mon-Sat. Goal: grow subscribers.

## Steps
1. Read state.json. Run `tools/buffer_road.py list`. If a post is already scheduled or sent for today, stop. Never post twice.
2. Windows opens Blender at 08:40 (daily_start.blend) and the MCP add-on auto-starts its server. Check it responds (get_objects_summary).
   If not, wait 5 min and retry 3 times, then report and stop. Do not post an old video.
3. Pick the next unused topic below. Check every technical fact before writing it.
4. Script (owner's format, 2026-12-18): LONG and INFORMATIVE, 60-75 s (about 700-900 characters), as a story chain, not a fact list. Start with a plain question or situation
   that the viewer pictures at once, then repeat: "So you do X. But Y goes wrong. So you fix it with Z." Every 3-5 s a new fact, number or small joke; each scene fixes the
   previous scene's problem and creates the next. One running scenario (e.g. one house/driveway/building) and one recurring character. Close by returning to the opening question.
   Captions word-by-word synced (current word highlighted), big, centred. Ask to follow and comment in the last 3 s only.
   Reference the owner liked (structure only, never copy words, characters or art): instagram reel DhDToPuhzI5 by The World Decoded, 1:42, concrete/driveway story.
   Do NOT go back to 20-25 s fact cards. Test this for 5 reels, compare stayed-to-watch and average view duration with ep001-ep003.
5. Voice: ElevenLabs Rudransh (owner, 2026-12-16): `tools/tts_road.py epNNN_slug "<Urdu script>"`, then atempo=1.1 in the mux.
   Keep every file: commit voice_bank/ and copy mp3+txt to D:\Claude Videos\Road Layers\voice_bank\.
   voice_bank/spare_*.mp3 are the emergency stock: use them only if ElevenLabs fails (credits or billing), and tell the owner.
   When the stock is gone and ElevenLabs still fails, use edge-tts ur-PK-AsadNeural (--rate=+5%, SSL_CERT_FILE=~/.ccr/ca-bundle.crt, --proxy "$HTTPS_PROXY").
   The Hamid series shares these credits; run ../studio/elevenlabs_budget.py each day and warn under 5000.
6. Blender: NEW scene named EPnnn in the running session. Never open, close or overwrite the owner's files or other scenes.
   720x1280, 24 fps, EEVEE, camera lens 70. Style reference: scene Road_Layers in D:\Claude Videos\Road Layers\road_layers_v4.blend (read via bpy.data.libraries).
   White + yellow title on a plate, Roman-script captions synced to the voice, objects drop/build in step by step, finished result shown first, follow card at the end.
   Render with bpy.ops.render.render('INVOKE_DEFAULT', animation=True) under temp_override; poll bpy.app.is_job_running('RENDER').
   image_settings.media_type 'VIDEO' then file_format FFMPEG; 'IMAGE'/PNG for test stills. Render stills and look at them before the full render.
7. Save everything to D:\Claude Videos\Road Layers\epNNN\ (C: is nearly full).
8. Music: `python3 tools/music.py <seconds>` writes music.wav. Mux with ffmpeg: voice loudnorm I=-14 TP=-1.5, apad=whole_dur=<seconds> (plain apad hangs),
   music loudnorm I=-30, amix duration=first normalize=0, alimiter limit=0.84:level=0, aac 160k, video copied.
9. Check: ffprobe duration and audio, contact sheet of 12 frames, spelling in every caption. Fix before posting.
10. Commit road/epNNN/<name>.mp4 to the public repo (never keys), use the raw.githubusercontent.com URL.
11. Schedule today, Dubai time (Buffer slots): Wed 20:38, Thu 19:52, Fri 18:42, Sat 19:19, Mon/Tue 19:30.
    Title under 100 chars, curiosity hook, ends #shorts. Description: 2 lines + comment question + 6-8 hashtags:
    3-5 topic tags plus 1-2 rotating from #viral #trending #howitsmade #facts. No unrelated people, news or brand tags.
11a. Buffer allows ONE YouTube post per Dubai calendar day (account timezone Asia/Dubai). A late-night retry (after 00:00) uses the next day's slot,
    so retry before 23:30 or the next day's reel has to move a day.
11c. STANDING ORDER 2026-12-30: Buffer no longer allows YouTube (Free plan). The owner said: from now on upload directly to YouTube, no Buffer. Skip steps 11/11b Buffer calls; do this every day (do not run buffer_road.py ensure). Earlier note: uploading directly in YouTube Studio in the built-in browser: open
    studio.youtube.com/channel/<id>/videos/upload?d=ud, load the mp4 into the file input from raw.githubusercontent.com with fetch+DataTransfer in javascript_tool, fill title/description, Not made for kids, Schedule (GMT+0400). Daily now; no need to ask. Put channel youtube-studio in state.json.
11b. Put url/title/text of the post into the episode in state.json (the watchdog `buffer_road.py ensure` needs them). Buffer sometimes rejects a scheduled
    YouTube post at send time ("daily posting limit", transient; a retry works). A watchdog task runs Mon-Sat 21:07 Dubai and calls `buffer_road.py ensure`
    (retries once, 3 min ahead, only if rejected). Also run `buffer_road.py list` in the next morning run and report any error.
12. Update state.json, commit, push. Report to the owner: topic, post time, anything that failed.
13. When the video is saved and scheduled, stop the MCP server: call bpy.ops.blmcp.server_stop
    through bpy.app.timers.register(..., first_interval=3) so the reply still returns. Do not quit Blender or save over the owner's files.

## Daily analysis (every run, before picking the topic)
Open YouTube Studio for the channel in the built-in browser (already signed in) and read per video: views, stayed to watch vs swiped away,
average view duration, subscribers gained. Add them to analytics.md with the date. Change one thing at a time (hook, length, topic, post time)
based on the numbers; the owner gave you full say over topics and format. From 12 videos on, if stayed-to-watch is under 55%, change the format.
Saturday: send the owner a short honest week report with numbers against the 1000-subscriber goal (end of January 2027).

## Rules
No employer drawings, footage or project names. No copyrighted music or characters. No AI badge in Buffer (animated content), but never claim the voice is human.

## Topics (in order)
The first six (camber to expansion joint) are reserved for the emergency voice stock: skip them while ElevenLabs works.
Road camber kyun hota hai; Speed breaker kaise banta hai; Road ke neeche pipes; Manhole gol kyun; Compaction test kya hai;
Bridge ke expansion joint; Building ki foundation; Concrete mein sariya kyun; Curing kyun zaroori; Slump test;
Pillar kaise banta hai; Slab casting; Retaining wall; Storm drain; Kerb stone; Road markings raat mein kyun chamakti hain;
Flyover ke girder; Pile foundation; Waterproofing; Brick bond; Plaster ke cracks; Tunnel kaise bante hain; Roundabout;
Cube test; Excavation aur shoring; Backfilling in layers; Traffic signal ke sensor; Septic tank; Roof slope; Scaffolding.

## Lesson 2026-12-19
bpy.ops.render.render('INVOKE_DEFAULT') renders the WINDOW scene, ignoring temp_override(scene=). First attempt re-rendered Road_Layers over road_layers_v4_silent.mp4
(restored from the video stream of road_layers_v4.mp4; the re-render is kept as road_layers_v4_silent_rerender_by_claude.mp4). Always set window.scene = the EP scene before
rendering, set it back to Road_Layers afterwards. Stills: use animation=True with frame_start=frame_end=N (frame_set/frame_current stills render the wrong frame).
device_commit_files can lag several seconds: re-check the file on D: before running it. Scene builder: D:\Claude Videos\Road Layers\ep004\build_ep004.py (exec it in Blender).
Owner feedback 2026-12-19 (ep004): captions must stay small (CSIZE 0.2, plate 0.34, title plate 0.56) so the scene stays visible; do NOT use tools/music.py (owner says it sounds AI): voice only until the owner supplies real music; keep reels fast (atempo 1.12).

## Correction 2026-12-21 (after ep004 = 6 views, ep005 = 1 view)
The 60-75 s story-chain format (step 4) got no Shorts reach twice (ep004, ep005). The 26-44 s reels got ~1.1k views each (ep001, ep003). Until a long reel proves otherwise:
- Length 30-40 s (about 350-450 Urdu characters), one question, 3-4 facts, one number, no long story. Keep the fixes: small captions, no tools/music.py, atempo 1.12.
- Hook in the first 2 seconds (result or surprise first), CTA in last 3 s only.
- One change per reel; log stayed/avg view in analytics.md the next morning.
