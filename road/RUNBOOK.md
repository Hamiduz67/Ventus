# Road Se Roof Tak: daily reel runbook
Channel: https://www.youtube.com/channel/UCKZZDdP5gzHI2odbgSxiFFw . One new reel Mon-Sat. Goal: grow subscribers.

## Steps
1. Read state.json. Run `tools/buffer_road.py list`. If a post is already scheduled or sent for today, stop. Never post twice.
2. Check Blender responds (get_objects_summary). If not, wait 5 min and retry 3 times, then report and stop. Do not post an old video.
3. Pick the next unused topic below. Check every technical fact before writing it.
4. Script: simple Hindi/Urdu, max about 380 characters (30-35 s). Hook in the first 2 seconds, end asking to follow and comment.
5. Voice: edge-tts ur-PK-AsadNeural --rate=+5% (pip install edge-tts; SSL_CERT_FILE=~/.ccr/ca-bundle.crt, --proxy "$HTTPS_PROXY"). Use ElevenLabs only if the task prompt says the owner approved it.
6. Blender: NEW scene named EPnnn in the running session. Never open, close or overwrite the owner's files or other scenes.
   720x1280, 24 fps, EEVEE, camera lens 70. Style reference: scene Road_Layers in D:\Claude Videos\Road Layers\road_layers_v4.blend (read via bpy.data.libraries).
   White + yellow title on a plate, Roman-script captions synced to the voice, objects drop/build in step by step, finished result shown first, follow card at the end.
   Render with bpy.ops.render.render('INVOKE_DEFAULT', animation=True) under temp_override; poll bpy.app.is_job_running('RENDER').
   image_settings.media_type 'VIDEO' then file_format FFMPEG; 'IMAGE'/PNG for test stills. Render stills and look at them before the full render.
7. Save everything to D:\Claude Videos\Road Layers\epNNN\ (C: is nearly full).
8. Music: `python3 tools/music.py <seconds>` writes music.wav. Mux with ffmpeg: voice loudnorm I=-14 TP=-1.5, apad=whole_dur=<seconds> (plain apad hangs),
   music loudnorm I=-30, amix duration=first normalize=0, alimiter limit=0.84, aac 160k, video copied.
9. Check: ffprobe duration and audio, contact sheet of 12 frames, spelling in every caption. Fix before posting.
10. Commit road/epNNN/<name>.mp4 to the public repo (never keys), use the raw.githubusercontent.com URL.
11. Schedule today, Dubai time (Buffer slots): Wed 20:38, Thu 19:52, Fri 18:42, Sat 19:19, Mon/Tue 19:30.
    Title under 100 chars, curiosity hook, ends #shorts. Description: 2 lines + comment question + 6-8 hashtags:
    3-5 topic tags plus 1-2 rotating from #viral #trending #howitsmade #facts. No unrelated people, news or brand tags.
12. Update state.json, commit, push. Report to the owner: topic, post time, anything that failed.
Saturday: add a short review (public view and subscriber counts of the channel) and say what to change in hooks or topics.

## Rules
No employer drawings, footage or project names. No copyrighted music or characters. No AI badge in Buffer (animated content), but never claim the voice is human.

## Topics (in order)
Road camber kyun hota hai; Speed breaker kaise banta hai; Road ke neeche pipes; Manhole gol kyun; Compaction test kya hai;
Bridge ke expansion joint; Building ki foundation; Concrete mein sariya kyun; Curing kyun zaroori; Slump test;
Pillar kaise banta hai; Slab casting; Retaining wall; Storm drain; Kerb stone; Road markings raat mein kyun chamakti hain;
Flyover ke girder; Pile foundation; Waterproofing; Brick bond; Plaster ke cracks; Tunnel kaise bante hain; Roundabout;
Cube test; Excavation aur shoring; Backfilling in layers; Traffic signal ke sensor; Septic tank; Roof slope; Scaffolding.
