# Plan: Ozonetel <-> HubSpot bridge across all verticals

Status: written 2026-11-24 as the design plan. **Partly done since**: the bridge is now pipeline-aware (Phase 1 in spirit: a `PIPES` table in code, not yet the yaml files below) and dry-run verified for all 9 pipelines. Current state and open items: `docs/ozonetel/STATUS_AND_TODO.md`.

## Goal
Each morning, push each rep's leads onto their Ozonetel dialer with context. After the calls, move the HubSpot deal
and write notes automatically. Same behaviour for every vertical, driven by config, not hardcoded IDs.

## Where we are
- `tools/ozonetel_hubspot_bridge.py` works end to end for the Coding pipeline only (MAIN portal, pipeline `default`).
  Tested live: Cold Call -> No Pickup 1/2/3 -> Dead/ColdCall/NoPickup, answered call (no move).
- Stage IDs, the pipeline and the portal are hardcoded in the script.
- Not yet live-tested: Interested, Not interested, Wrong fit, Wrong number, Callback requested.
- Stage names and IDs differ per pipeline (see `config/stage_map.yaml`), but the ladder is the same.

## Phase 0 - Finish proving Coding (test deal 375730973423)
1. Reload the agent toolbar so the 4 new dispositions show.
2. Reset the test deal to Cold Call (user moves it by hand, or we add a `reset` command locked to that deal id).
3. Live test, one at a time: push -> call -> dispose -> `sync` dry run -> `sync --apply`.
   Interested, Not interested, Wrong fit, Wrong number, Callback requested.
4. Decide: should an answered call write a deal note (duration, recording link)? Currently it writes nothing.
Exit: every disposition lands on the expected stage in HubSpot.

## Phase 1 - Make the bridge config-driven
1. New file `config/ozonetel_routing.yaml` (data, not code). Per rep: HubSpot owner id, portal, pipeline id,
   Ozonetel campaign (`out_<rep>_<vertical>`), DID.
2. New file `config/ozonetel_outcomes.yaml`. Per pipeline: which stage id each outcome maps to
   (START, NOPICKUP ladder, INTERESTED, NOT_INTERESTED, WRONG_FIT, WRONG_NUMBER, DEAD_NOPICKUP).
   Pipelines with a single No Pickup stage get a one-rung ladder, so after the retries they go to the dead stage.
3. Build it from `stage_map.yaml` and verify every id against the LIVE pipeline definitions (GET pipelines) before use.
   Never trust the labels in the file alone (some are marked renamed or deleted, e.g. Global "Communicated").
4. Refactor the script to read both files. Keep dry-run as the default. Keep the processed-UCID state and audit log.
5. Portal-aware: MAIN and COMPANYOPS use different tokens; use the existing tools/ HubSpot write path only.
Exit: dry run for Coding gives identical results to today's script.

## Phase 2 - Roll out per vertical (one at a time, test deal first)
Order: Cluster 1 -> Cluster 2 -> Global -> FinServ -> CAD (the user's rep list: Coding = Vaishnavi + Shagufta,
Engineering = Sagnik + Hemanth, FinServ = Pratyush + Amisha, Medical = Dhanush + Ajay).
For each: create a test deal for the owner's own mobile, run Phase 0 style tests, then enable real reps.
Rules that never change: +91 mobile only (10 digits), LinkedIn URL and POC email gates, dedup across all 3 portals,
whale list never pushed, Apollo untouched.

## Phase 3 - Morning push with context
1. Pull each rep's deals at calling stages (Cold Call, No Pickup n) from HubSpot via tools/.
2. Fill CustomFields: 1 = company, 2 = contact and title, 3 = channel and stage, plus "what to speak".
3. Source of "what to speak": needs a decision (per-vertical script text in config, or a HubSpot deal property).
4. Daily cap and priority per rep (the daily 100 rule). Scheduling is the user's call; repo rule: no automated
   mailers or schedulers send mail. A push to Ozonetel is not mail, but ask before scheduling anything.

## Phase 4 - Auto notes from transcripts (blocked on Ozonetel)
- No public transcript API. Ozonetel said they will give access; the 2-line request has been written.
- Interim option: download recordings from CDR `CallAudio`, transcribe locally (Whisper), write a suggested note.
- Open: suggest-only vs auto-apply (recommend suggest-only first); permission to download the test recording.

## Open decisions for the owner
1. Add a locked `reset` command for the test deal, or move the deal by hand?
2. Note on answered calls: yes or no?
3. Source of "what to speak".
4. Local Whisper or cloud for transcripts; suggest-only or auto-apply.
5. Whether and when to schedule the morning push.

## Housekeeping
- Delete test contact "Bhanu OzoTest" (606341480126) and deal 375730973423 after testing.
- Rotate the Ozonetel API key that was pasted in chat.
- Update memory file `project_ozonetel_ccaas_setup.md` (API fixed, ladder tested, new dispositions, answered-call gap).
- Remove the recording-pause for 6 agents (panel Save bug), set agent passwords (user does it).
