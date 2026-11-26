# Ozonetel API and the HubSpot bridge

Code: [`tools/ozonetel_hubspot_bridge.py`](../../tools/ozonetel_hubspot_bridge.py) (about 270 lines, read it; it is commented).

## 1. Why the bridge exists
Ozonetel's own HubSpot connector logs **answered** calls only and never moves a deal. Reps also had no way to get the day's
leads onto their dialer. The bridge closes both gaps:
- **push**: take a HubSpot deal at a calling stage, add its contact's +91 mobile to the owner's Ozonetel outbound campaign.
- **sync**: read the day's Ozonetel call records, match each call to its deal, move the deal down the No Pickup ladder or to
  a dead stage, and write a note.

## 2. Ozonetel API facts
- Base: `https://in1-ccaas-api.ozonetel.com` (the India/domestic CCaaS domain). Account name `lh2_ai`.
- **Auth:** header `apiKey: <OZONETEL_API_KEY>` (BASIC_AUTH style). History: on 24 Nov every call answered
  401 "Authorization for This User is Null" because API auth was not enabled on the account; Ozonetel enabled it and the
  plain `apiKey` header now works (token generation still works but is not needed). If Ozonetel ever switches the account
  to token auth, change `ozo_headers()` in the bridge.
- **`POST /ca_apis/AddCampaignData`** adds a number to a running campaign. Body used:
  `campaignName, phoneNumber (10 digits), name (the deal id), userName (account), action "start", CustomFields1-3, priority 1,
  checkDuplicate false`. Limit 100/min. `name` comes back as **UUI** in the call records; this is how a call is tied to a deal.
- **`GET /ca_reports/fetchCDRDetails`** (JSON body: `fromDate`, `toDate`, `userName`, `campaignName`) returns call records
  (`UCID, UUI, Status, CustomerDialStatus, Disposition, AgentID, CallDate, StartTime, Duration, CallAudio` and more).
  **Limits: 2 requests/min, one day per call, last 15 days only.**
- There is also a **Set Disposition API** (push a disposition chosen in the CRM into Ozonetel reports) and a **screen pop /
  URL-to-push** hook per campaign. Neither is wired up yet.
- There is **no public transcript API**. Ozonetel said they will grant access; a short request was written. Recordings are
  available via the `CallAudio` link in the call record and are pushed to S3 per the SOW.
- The API key was pasted into a chat on 24 Nov: **rotate it** and update `.env`.

## 3. HubSpot side
Three portals, each its own token in `.env` (`HUBSPOT_KEY_MAIN`, `HUBSPOT_KEY_COMPANYOPS`, `HUBSPOT_KEY_RAT`).
The same outcome classes exist in every calling pipeline but **stage ids differ per pipeline and owner ids differ per
portal**. The bridge keeps a `PIPES` table (one entry per portal+pipeline) with these roles:

`COLD` (first call) -> `NP1` -> `NP2` -> `NP3` -> `DEAD_NOPICKUP`, plus `DEAD_WRONGNUM`, `DEAD_NOTINT`, `DEAD_WRONGFIT`,
and `INTERESTED` where the pipeline has such a stage (the three Coding pipelines). A pipeline with fewer rungs just has a
shorter ladder (the RAT pipeline has one No Pickup stage). Pipeline keys: `MAIN_CODING`, `MAIN_CODING_AJAY`, `CO_CODING`,
`MAIN_CAD`, `CO_CAD`, `MAIN_FINSERV`, `CO_FINSERV`, `MAIN_HEALTH`, `RAT_RAP`.

`OWNER_CAMPAIGN` maps a HubSpot **owner id -> (pipeline key, Ozonetel outbound campaign)**, one vertical per rep.
A deal whose owner is not mapped for that pipeline is skipped (owner ids are per portal, so a wrong-portal match is ignored).

**Never trust the stage ids in code or in `config/stage_map.yaml` blindly. Run `verify`** (it reads the live pipeline
definitions and prints each real label; exit code 1 = a missing id). Run it after anyone edits a pipeline.

## 4. Commands
```bash
python3 tools/ozonetel_hubspot_bridge.py verify                                  # check every stage id live, read-only
python3 tools/ozonetel_hubspot_bridge.py push --pipeline MAIN_CODING --deal 123   # DRY RUN (default)
python3 tools/ozonetel_hubspot_bridge.py push --pipeline MAIN_CODING --deal 123 --apply
python3 tools/ozonetel_hubspot_bridge.py sync --date 2026-11-25                   # DRY RUN, all mapped campaigns
python3 tools/ozonetel_hubspot_bridge.py sync --pipeline CO_CODING --apply        # one pipeline, for real
```
`push` requires explicit `--deal` ids (there is no auto-selection of leads yet; that is the open "morning push" item).
`sync` skips a campaign whose call-record request errors and continues with the rest.

## 5. How a call is classified and what happens (`sync`)
Matching: the deal id in UUI, else skipped (calls not pushed by the bridge are ignored).
| Ozonetel result | Classified as | HubSpot effect |
|---|---|---|
| not answered / busy / no answer / voicemail / live-message disposition | NOPICKUP | deal moves **one rung** down the ladder (Cold -> NP1 -> NP2 -> NP3 -> Dead no pickup) + note |
| disposition "Wrong number" | WRONGNUMBER | deal -> Dead / wrong number + note |
| "Not interested" | NOTINTERESTED | deal -> Dead / not interested + note |
| "Wrong fit" | WRONGFIT | deal -> Dead / wrong fit + note |
| "Interested" | INTERESTED | deal -> Interested **only in pipelines that have it**, else note only |
| "Callback requested" | CALLBACK | no move |
| answered, any other disposition | ANSWERED | **no stage move** (a human decides); no note (Ozonetel's connector already logs it) |
Stage moves apply only while the deal is **still at a calling stage** (Cold / NP1-3), so a deal a human moved further down
the funnel is never dragged back.

## 6. Safety and state
- Dry run unless `--apply`. `push` only takes **+91 mobiles** (10 digits starting 6-9); anything else is skipped.
- Every HubSpot write is appended to `data/audit/ozonetel_bridge_log.jsonl`; processed call ids (UCID) are remembered in
  `data/audit/ozonetel_bridge_state.json` so re-running never moves a deal twice. Both are gitignored.
- No secrets are printed.
- HubSpot is written only through this tool path (repo rule). Do not add ad-hoc writes.

## 7. HubSpot connector inside Ozonetel (separate from the bridge)
Admin > Integration has an OAuth HubSpot connector (scopes: contacts and deals read/write, owners read, automation).
It was enabled for the MAIN portal and one agent was mapped to a HubSpot user for the end-to-end test (one mapping per
agent). Ozonetel's docs say the connector needs HubSpot **Sales Hub Professional/Enterprise**; the portal showed an
"Upgrade" prompt, so this may block screen-pop. Screen pop needs a HubSpot token pasted into the campaign's Screen Pop
URL (`.../hubspot.php?hapikey=...&hubId=<portal id>`); the owner pastes it, not an AI.

## 8. Tested and not tested
Live-tested end to end on a test deal (Coding pipeline, MAIN): push, call, no-answer ladder Cold -> NP1 -> NP2 -> NP3 ->
Dead no pickup, a wrong number, an answered call (no move). **Not live-tested yet:** Interested, Not interested,
Wrong fit, Callback requested, and every pipeline other than MAIN_CODING (stage ids verified live by `verify`, dry runs
only). Test each new pipeline on a test deal before enabling real reps.

## 9. Open design questions
See [STATUS_AND_TODO.md](STATUS_AND_TODO.md): morning push with context ("what to speak" source), whether an answered call
should write a note, transcripts, and whether anything may be scheduled.
