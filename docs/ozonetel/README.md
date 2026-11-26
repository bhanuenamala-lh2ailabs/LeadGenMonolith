# Ozonetel CloudAgent: handover README

Start here. This folder documents the whole Ozonetel (CCaaS) rollout for LH2: what was bought, how the admin panel is
configured, how the API and the HubSpot bridge work, what is done, and what is still open.

> **This repo is PUBLIC.** Nothing here contains a phone number (DID), agent email, password, API key or raw call transcript.
> Those live in the private handover pack (`data/ozonetel_handover/`, gitignored) that is passed to you in person.
> Never commit anything from that folder.

## What Ozonetel is doing for us
LH2 bought **Ozonetel CloudAgent**: a cloud calling + WhatsApp platform. 30 licences (15 voice + 15 chat), 15 Bengaluru mobile
numbers (DIDs), recordings pushed to S3, HubSpot integration, WhatsApp through Ozonetel's BSP.

The design (agreed on the 19 Nov admin training): **one rep = one agent ID = one skill = one DID = one IVR flow = one inbound
campaign = one outbound campaign.** No round-robin. A rep's leads stay with that rep, and a customer who calls back lands
on the same rep.

## The pieces
| Piece | Where | Doc |
|---|---|---|
| Admin panel config (agents, skills, IVR, campaigns, dispositions, SIP, WhatsApp) | https://cloudagent.ozonetel.com | [ADMIN_GUIDE.md](ADMIN_GUIDE.md) |
| Agent toolbar (what reps use) | https://agent.cloudagent.ozonetel.com | [ADMIN_GUIDE.md](ADMIN_GUIDE.md) section 9 |
| API + HubSpot bridge (`tools/ozonetel_hubspot_bridge.py`) | this repo | [API_AND_BRIDGE.md](API_AND_BRIDGE.md) |
| WhatsApp | admin panel > Templates / Skills / Campaigns | [WHATSAPP.md](WHATSAPP.md) |
| Notes from the two vendor training calls | | [TRAINING_CALL_NOTES.md](TRAINING_CALL_NOTES.md) |
| What was done, in order, and what is open | | [STATUS_AND_TODO.md](STATUS_AND_TODO.md) |
| How to drive all of this with Claude (browser agent / API) | | [AI_AGENT_PLAYBOOK.md](AI_AGENT_PLAYBOOK.md) |
| The multi-vertical plan (design intent, phases) | | [../plans/ozonetel_multi_vertical_bridge_plan.md](../plans/ozonetel_multi_vertical_bridge_plan.md) |

## Private pack (given to you separately, never in git)
`data/ozonetel_handover/` holds: the roster (agent to DID to skill to IVR to campaign to HubSpot owner), the cleaned
transcripts of both training calls, the bulk-import spreadsheets, the bridge audit log/state, and the account details.
Copy it to the same path on your machine. It is covered by `.gitignore` (`data/`).

## 10-minute orientation
1. Read this README, then [STATUS_AND_TODO.md](STATUS_AND_TODO.md) (what is live, what is open).
2. Get the private pack and `.env` from the previous owner. `.env` needs `OZONETEL_USERNAME`, `OZONETEL_PASSWORD`,
   `OZONETEL_API_KEY`, `HUBSPOT_KEY_MAIN`, `HUBSPOT_KEY_COMPANYOPS`, `HUBSPOT_KEY_RAT` (names only here; see `.env.example`).
3. Check the bridge is healthy (read-only, writes nothing):
   ```bash
   python3 tools/ozonetel_hubspot_bridge.py verify
   ```
   It prints every HubSpot stage id with its live label and exits 1 if any id is missing.
4. Dry-run a push and a sync (the default is always dry run; nothing is written without `--apply`):
   ```bash
   python3 tools/ozonetel_hubspot_bridge.py push --pipeline MAIN_CODING --deal <DEAL_ID>
   python3 tools/ozonetel_hubspot_bridge.py sync --date 2026-11-25
   ```

## Hard rules (same as the rest of this repo, see `CLAUDE.md` and `CONTEXT.md`)
- **Never type, store, print or commit a password or API key.** Agent passwords are set by a human in the panel. If a
  task needs a secret, ask the owner.
- **HubSpot is written only through `tools/`**. The bridge pushes only **+91 Indian mobiles**. Do not widen that gate.
- **Mail goes to the owner unless another recipient is named.** No automated mailers or schedulers send mail.
- **Dry run first.** Every bridge command defaults to dry run; `--apply` is a deliberate act. Test on a test deal
  before real ones.
- The Ozonetel API key was once pasted in a chat: **rotate it** (see STATUS_AND_TODO).
