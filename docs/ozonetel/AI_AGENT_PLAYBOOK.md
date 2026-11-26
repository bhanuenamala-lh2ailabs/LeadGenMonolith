# Driving Ozonetel with Claude (browser agent or API)

Everything in the admin panel was built by Claude driving a real browser (Claude in Chrome, or the in-app browser in the
Claude desktop app), with the owner watching and logging in. The data side (push/sync) is plain Python calling two
Ozonetel API endpoints and the HubSpot API. This page tells a new owner and their Claude how to do the same safely.

## What Claude can do vs what a human must do
| Claude can | A human must |
|---|---|
| Open panel pages, read lists, create/copy/edit agents, skills, IVR flows, campaigns, dispositions | **Log in** to the admin panel (Claude never enters credentials). Log in again whenever the session expires |
| Bulk-create agents from a spreadsheet; fix settings; read reports | **Type agent passwords** (hard rule; the owner types them, Claude takes them to each agent's edit page) |
| Run the bridge `verify`, dry-run `push`/`sync`; run `--apply` once the owner says go | Paste API keys/tokens into the panel (screen-pop hapikey) |
| Draft emails, WhatsApp templates, docs | Send email, approve WhatsApp templates in Meta, turn campaigns on for real reps |

## Bootstrap prompt (paste into Claude Code in this repo, or into a Claude browser-agent session)
```
You are taking over the LH2 Ozonetel (CloudAgent) setup. Read, in order: CLAUDE.md, CONTEXT.md,
docs/ozonetel/README.md, docs/ozonetel/STATUS_AND_TODO.md, docs/ozonetel/ADMIN_GUIDE.md,
docs/ozonetel/API_AND_BRIDGE.md, docs/ozonetel/AI_AGENT_PLAYBOOK.md. The private roster is in
data/ozonetel_handover/ (do not commit it).

Rules: never type or print a password or API key (ask me); I log in to the Ozonetel panel myself; every bridge
command is a dry run until I say --apply; HubSpot only through tools/; +91 mobiles only; no emails or schedulers without
my explicit OK. Verify live state in the panel before acting on anything in the docs: they are a record of 26 Nov 2026
and may be out of date. Start by running `python3 tools/ozonetel_hubspot_bridge.py verify` and summarising what is open
in STATUS_AND_TODO.md. Then ask me what to do first.
```

## Using the in-app / Chrome browser against the admin panel
1. Ask the owner to open https://cloudagent.ozonetel.com and log in (Admin tab). Wait for them to confirm.
2. Work in **one tab**. Take a screenshot after every page change; the panel is slow and eats clicks.
3. Follow the quirks in [ADMIN_GUIDE.md](ADMIN_GUIDE.md) section 11 (first click ignored, double-click rows, tick-one-and-save
   multi-selects, re-find rows after saves).
4. After any edit, **re-open the item and confirm** the value stuck (some saves silently do nothing, e.g. the bulk
   call-recording-pause save).
5. Make a change, record it in [STATUS_AND_TODO.md](STATUS_AND_TODO.md) timeline, and keep the private roster in sync.
6. If the session logs out mid-task, stop and ask the owner to log in again.

## Using the API directly (no browser)
- Calls need only the `apiKey` header (`.env`: `OZONETEL_API_KEY`). See [API_AND_BRIDGE.md](API_AND_BRIDGE.md) section 2 for
  endpoints and limits (CDR is 2 requests/min, one day each, last 15 days).
- Do not write new ad-hoc HubSpot or Ozonetel scripts; extend `tools/ozonetel_hubspot_bridge.py` so dry-run, logging,
  processed-call state and the +91 gate stay in one place.
- A 401 "Authorization for This User is Null" means API access is not enabled for the account, not a bad key; Ozonetel
  must enable it.

## Adding a new rep (checklist for Claude + owner)
1. Owner confirms name, work email, vertical, HubSpot portal/pipeline/owner id and which free DID.
2. Add the agent (single or bulk), set Blended + auto-answer All, add to SIP location Bangalore_Public, untick recording
   pause, remove from the General skill, add to the `whatsapp` skill.
3. New skill `<name>_<vertical>` (one agent, priority 1, queue 1, timeout 1 min, a hunting number).
4. IVR flow: save a copy, rename, Transfer node -> the new skill.
5. Inbound campaign: copy an existing one, change DID/name, IVR flow, skill, dispositions; start it.
6. Outbound campaign: copy an existing `out_*`, rename `out_<name>_<vertical>`, set skill, check mapping and run window; leave
   READY.
7. Add the HubSpot owner id to `OWNER_CAMPAIGN` and, if the pipeline is new, a `PIPES` entry (then run `verify`).
8. Owner sets the password; the rep logs in and changes it. Update the private roster.

## Things that went wrong before (so they are not repeated)
- Claude opened the wrong row (page 2 stayed after navigating) and nearly edited another rep's campaign. Always check
  the title of the item you opened.
- A claim about WhatsApp routing was stated too confidently before reading the transcripts and the panel. Read the source.
- A DID in the numbering series does not exist; do not assume contiguous numbers.
- Skills cannot be renamed, so after renaming a rep's vertical the skill name keeps the old vertical. Campaigns can be
  renamed (Settings > Edit basic settings).
