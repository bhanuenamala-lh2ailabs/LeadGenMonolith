# Ozonetel: status, timeline and open items

Last updated 2026-11-26.

## Timeline
| Date | What happened |
|---|---|
| 19 Nov | Admin training (call 1). Design decided: one rep = one agent = one skill = one DID = one IVR = one campaign. |
| 20 Nov | 7 dispositions created; 8 agents bulk-imported; 8 skills; 8 IVR flows; 8 inbound campaigns (all RUNNING); reps removed from General skill; agents added to SIP location. Call-recording-pause removal worked by hand for 2 agents, bulk save failed for 6. |
| 23 Nov | Agent/bulk-calling training (call 2). |
| 24 Nov | 8 outbound progressive campaigns created (READY, off). WhatsApp skill and campaign checked. A test seat built for the owner (agent, skill, IVR, inbound + outbound). HubSpot OAuth connector enabled (MAIN portal) and the test agent mapped. First version of the bridge (Coding pipeline only); API auth blocker (401) raised with Ozonetel and later fixed (apiKey header). Ladder tested live on a test deal. |
| 25 Nov | Coding callers added (a 4th seat built); bridge made **pipeline-aware** for MAIN/COMPANYOPS/RAT, 9 pipelines verified live; seats created for the CAD, Financial Services and Medical reps; campaigns renamed to the verticals; WhatsApp sticky-routing question researched; password path found; "Allow agent to change password" switched ON; all agents confirmed to have the same temporary default password; email to agents drafted. |
| 26 Nov | Handover pack written (this folder) and pushed to GitHub. Two dispositions added for the CAD/RAT team: **1st Interest Sent** and **1st Interest Follow Up** (these are HubSpot CAD/RAT deal stages, not call outcomes). Ticked in the three CAD/RAT **outbound** campaigns (the CAD reps' and the RAT rep's); **not yet** ticked in their inbound campaigns or any other team's. The bridge does **not** map them to a stage move yet (see open item 12). |

## Live right now
- All agents exist, all in SIP location, one skill each, one IVR flow each, one inbound campaign each (RUNNING).
- One outbound campaign each (READY, off) with all dispositions and the `phone_name_v2` mapping.
- WhatsApp skill/campaign configured; only the sample template exists.
- Bridge: push + sync + verify work; dry-run tested for all pipelines; live-tested end to end only on the Coding pipeline
  (MAIN).
- Agent passwords set (shared temporary default), self-service change ON.

## Open items, in rough priority
1. **Rotate the Ozonetel API key** (it was pasted into a chat) and update `.env` (`OZONETEL_API_KEY`).
2. **Confirm each rep can log into the toolbar** (SIP, mic) and change their password. Confirm where the change-password
   option appears in the toolbar (not yet seen). Send the temporary password separately, never in the same email.
3. **Live-test the other dispositions** (Interested, Not interested, Wrong fit, Callback requested) and **each non-Coding
   pipeline** on a test deal before enabling reps. Dry runs only so far.
4. **Decide which deals go to which rep** (owner gave this as pending) and then push for real per rep. Start the outbound
   campaign toggle only when data is pushed.
5. **Morning push with context**: pull each rep's calling-stage deals (Cold, NP1-3) via `tools/`, fill CustomFields (company,
   contact + title, channel + stage, "what to speak"), apply the daily cap/priority (the "daily 100" rule). Needs decisions:
   where "what to speak" comes from (script text per vertical in config, or a HubSpot deal property); **no scheduling
   without the owner's explicit OK**.
6. **Answered-call note**: decide whether an answered call should write a note (duration, recording link). Today it writes
   nothing; Ozonetel's connector may log it.
7. **Ozonetel follow-ups** (their side): Callback URL / HubSpot logging for answered calls, screen-pop hapikey + the
   HubSpot Sales Hub Professional question, transcript API access, WhatsApp **sticky-agent** routing, HubSpot click-to-call
   extension.
8. **WhatsApp**: submit the 4 drafted templates (decide opt-in approach and the "reason" line first); create WhatsApp
   dispositions.
9. **Cleanup**: delete the owner's test HubSpot contact and deal after testing; verify the OutFlo webhook Apps Script
   deployment (separate project); remove the call-recording pause for the 6 agents where the Save failed (try again or
   ask Ozonetel).
10. **Free licences**: 15 licences total; several seats are in use. Extra reps can be added by copying an inbound/outbound
    campaign (see ADMIN_GUIDE sections 2, 4, 5, 6).
11. **Transcripts to deal notes** (blocked on Ozonetel): interim option is downloading recordings (CallAudio), transcribing
    locally (Whisper) and writing a *suggested* note. Prefer suggest-only before any auto-apply.

12. **"1st Interest Sent" / "1st Interest Follow Up" dispositions**: they exist in Ozonetel and are ticked in the CAD/RAT
    outbound campaigns only. Still to do: tick them in the CAD/RAT **inbound** campaigns if reps will dispose inbound calls;
    and, if wanted, add them to `DISPO_STAGE` in the bridge so a disposition moves the deal to the matching HubSpot stage
    ("1st Interest Sent" / "1st Interest Follow Up" exist in the MAIN CAD, COMPANYOPS CAD and RAT pipelines). Today the
    bridge ignores unknown dispositions (answered call, no stage move). Decide who moves the deal (rep by hand vs bridge).

## Decisions already taken (do not re-litigate without the owner)
- One-to-one design, no round-robin. Blended mode for all reps. Customer ring time 45 s. Number of tries 1 (the bridge
  does retries). Run window 10:00-19:00. Wrap-up 120 s. Queue size 1, queue timeout 1 min.
- Bridge only moves deals from calling stages and only on a no-contact or explicit outcome; answered calls never move a stage.
- "Interested" moves a deal only in the three Coding pipelines; elsewhere it is a note only.
- Push gates: +91 mobiles only; HubSpot writes only through `tools/`.
- Training recordings and vendor documents are not uploaded anywhere.
