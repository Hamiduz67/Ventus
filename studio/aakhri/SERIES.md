# "Aakhri Signature" — serialized thriller (YouTube, one part a day, playlist "Aakhri Signature")
Owner: Hamid Usman. Separate from "Kya Hoga Agar" and "Hamid: Zero Se Shuru". 5-10 parts, ~90-105 s each, 1080x1920.

## Rules the owner approved on Part 1 (draft 8, 2026-12-07)
- Story told by a NARRATOR (not the characters directly); only short lines from characters (Inaya, Zain) are in their own voice.
- Simple everyday Hindi-Urdu-English mix. Speech in Devanagari for ElevenLabs, Roman-Urdu subtitles. Colors: N white, Z amber, I teal.
- One narrator line per shot; shot length = line length + ~0.45 s. No long holds, no gaps. Add emotional beats (the family, the fear), not filler.
- Voice: ElevenLabs "Adam - Dominant, Firm" (eleven_v4, tags like [whispers]), Zain = Alok ([tired]), Inaya = Mini. Mix: voice dry, NO room reverb, voice rms 0.14, master peak ~0.7.
- Music: soft D-minor pad + two string swells only; light; NO drums, no bell arpeggio, almost no sound effects (phone rings, a riser).
- Each part opens exactly where the last one ended, and ends on questions that make people click the next part. Do not repeat the same closing line twice.
- ElevenLabs: speech only, do not overuse credits (<= ~700 characters a part), never regenerate good lines. Run studio/elevenlabs_budget.py first.
- Captions/description: keywords in sentences, no hashtags on Instagram; YouTube title short, starts with the question.

## Story so far (Part 1)
Zain Malik, QA/QC engineer, leaves site at 11 PM, promised daughter Inaya he'd be home early. Finds a concrete test report signed with his signature, dated 14 Nov, when he was not on site. Calls his oldest friend Rehan (no answer). Rehan's locker is empty except a key with an inverted tag reading ZAIN. Inaya calls: "Papa, aap Thursday school aa rahe ho na?" Zain says "haan beta, pakka" (his first lie). Ends: who signed? what does the key open? where is Rehan? Thursday is days away.
Characters with model sheets: Zain, Rehan, Mariam, Sameer (assets/models). Large keyed poses exist only for Zain (engine/spr); other characters need new poses (Gemini/ChatGPT, via the owner's signed-in browser) before they can appear.

## Next: Part 2 opens on the key and the Thursday countdown (see state.json)
## Engine: studio/aakhri/engine (render.py/render2.py helpers, render4.py shots, render5.py timeline, audio7.py mix, plan.py). Part 1 is the template.
