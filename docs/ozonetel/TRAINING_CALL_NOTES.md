# Notes from the two Ozonetel training calls

Readable notes, topic by topic, from the two vendor sessions. Timestamps point into the cleaned transcripts in the private
pack (`data/ozonetel_handover/transcripts/`). The recordings (.mp4) and the vendor's training documents (.docx) are
kept in the previous owner's Downloads only and were **not** uploaded anywhere on purpose.

## Call 1: Admin training, 19 Nov 2026 (about 67 min)
transcript: `admin_training_2026-11-19_part1.txt`
| Time | Topic | What was said / decided |
|---|---|---|
| 0:03-5:00 | Access | The activation mail (admin URL + username + password-reset link) went to the original POC's inbox, not the admin's; the reset link also goes only to that inbox. The admin must get it forwarded. |
| 5:04-9:23 | Menu | Five tabs: Dashboard (live), Reports (Live/Historic), Campaign, Templates (WhatsApp), Admin (config). Inbound campaigns = incoming, manual and click-to-call (+ WhatsApp). Outbound = bulk dialers. Scope: push leads from CRM to Ozonetel and it triggers to agents. Two outbound types to build: one for pushed data, one for missed calls. Only 2 campaigns existed; the other 13 must be created. |
| 10:07-17:00 | Agent creation | Agent ID can be email, employee code or name (we chose email). Full name matters when names repeat. Password 3-50 alphanumeric. **Modes**: inbound only, manual only, preview/progressive only, digital (chat) only, **blended** = everything, priority inbound > dialer > manual. **Auto-answer SIP** = system answers within 1-3 s, agent only talks. Groups only for sub-admins. |
| 17:49-20:00 | SIP location + call control | SIP location is mandatory per agent. Untick Call Recording in call control so agents cannot pause recording. Conference and transfer settings are used live by agents. |
| 22:35-26:40 | Skill priority | Priority 1 for everyone = round-robin by idle time. Decision: **no round-robin; one-to-one DID to skill to agent**, leads stay with the rep. Skill = a team/department; in one-to-one it is the bridge between DID and agent. |
| 26:51-29:50 | Bulk agent import | Download sample; columns agent id, name, email, agent data; mode flags 1/0; copy-paste the rest. **Bulk import does not set skills or SIP location; do both separately.** |
| 29:59-33:20 | Manage numbers, dial out, transfer numbers | Manage numbers = SIP numbers on the account. Dial out = overflow to admin/team-lead phones when all agents busy (they see the DID, not the customer number). Transfer-number list for escalations; admin numbers prefixed with 0, no SIP. |
| 33:22-37:05 | Block number | Block numbers manually (optional expiry) or upload a file; blocking works through a **group that must be enabled per campaign** (block, or allow-only). Deleting a number does not delete the group. |
| 37:10-37:39 | IVR flows | One IVR per agent so a callback reaches the same agent; 15 IVRs; the IVR needs the skill to exist first. |
| 37:39-39:45 | Pause reasons | Breaks (lunch, tea, bio); duration field (first value 0); "no time limit" for meetings. While paused the agent gets no inbound and cannot dial out. |
| 39:45-41:10 | Dispositions | Tags for each call, created in Admin then **ticked per campaign** (two-step). |
| 43:38-46:15 | SIP + bulk update | After bulk create, add all agents to SIP location "Bangalore Public". Bulk update (plus icon) applies one setting per entry to many agents at once (call recording disable, auto-answer enable, etc). |
| 46:15-53:30 | Skills | New skill: name, location, record option (full call / conversation only / none), hunting number mandatory but irrelevant, **queue size 1** (per channel), **queue timeout 1 min**, fallback rule (disconnect, dial out, voicemail, another skill, IVR), assign agent, priority 1. Create 15 skills. |
| 53:40-55:50 | IVR creation | Save a copy of the existing flow, rename, Design, open the Transfer node, pick the new skill. |
| 55:57-1:05:50 | Inbound campaign | Copy campaign; change DID and name; General Info has URL-to-push and Screen-pop URL for CRM; disposition type toolbar (or API: Set Disposition API for CRM disposing); tick dispositions; wrap-up 120 s; block group; IVR flow; allow manual; ACW for unanswered calls; assign the skill; script (agent prompter). |
| 1:06 | Next | Plan: bulk calling + HubSpot integration on a later call; recordings to be shared. |

## Call 2: Agent training / bulk calling + WhatsApp, 23 Nov 2026 (about 55 min)
transcript: `agent_training_2026-11-23_part2.txt`
| Time | Topic | What was said / decided |
|---|---|---|
| 0:16-3:40 | Scope | Session was meant for the agents but became the pending admin part: bulk-calling campaigns + HubSpot integration. |
| 4:26-9:30 | Outbound campaign | Campaign > Outbound > New. **Type progressive**: push data and the call auto-triggers to the agent. Pick the DID. **Dial method non-agent-wise** plus a skill per rep (so only that rep gets calls); agent-wise/skill-wise exist for shared campaigns. Ozonetel will provide the API to push from the CRM. |
| 9:33-12:55 | General info | URL-to-push and screen-pop URL come with the HubSpot integration. Disposition type toolbar. Wrap-up in seconds. **Number of tries**: minimum 1; each try re-dials only the failed numbers from the previous try, then stops. |
| 12:59-14:30 | Block + recording | Attach the block group to every campaign. Record whole call, conversation only, or none. |
| 14:32-17:57 | Runtime and priority | Start/end time of dialling (we use 10:00-19:00); agents logging in later still get calls once inside the window; campaign stops at end time. Campaign priority 1-19 (higher wins) matters only when several campaigns share one DID. Data priority is separate. |
| 17:57-20:45 | Dial interval and ring time | Dial interval = gap between two calls to an agent (5 s). **Customer ring time minimum 45 s, max 60**: the call takes 7-10 s to land, shorter looks like a missed call. |
| 20:49-33:00 | Data mapping | Download sample. Minimum header is phone number. **`Name` is linked to the UUI field and shows in reports** (the bridge puts the deal id here). Agent ID needed only for agent-wise; skill only for skill-wise; priority per data row; custom fields (up to ~20) carry context to the agent. Mapping headers go vertical in the mapping upload, horizontal in data files. Create a new data mapping from the campaign's mapping drop-down. |
| 32:48-36:10 | Holidays and settings | Holiday list blocks dialling on listed dates. "Recent first" = LIFO (default FIFO). "Dial customer first" connects the customer before the agent. Allow manual dialing, ACW for unanswered calls on. |
| 36:14-39:30 | Skill and script | Assign the rep's skill to the campaign so data goes only to that rep. Script = prompter on a connected call. Upload errors: fix the flagged fields and re-upload. **A new outbound campaign is created READY (off); turn the toggle on to run.** |
| 39:32-45:30 | WhatsApp skill | Add the `whatsapp` skill to every agent (done through the skill's agent list, not per agent). Queue timeout 5 min and fallback **Parking** so chats are not dropped; agents retrieve chats from the parking lot. |
| 45:50-49:50 | WhatsApp campaign | 5 concurrent chats default (1-20). Create WhatsApp dispositions (chat connected, document shared/received). Wrap-up 120 s. IVR flow "WhatsApp". Block group optional. Keep the WhatsApp skill assigned or agents lose WhatsApp. |
| 49:54-54:00 | Templates | WhatsApp needs Meta-approved templates; create in Templates > WhatsApp V2. The New-template button was missing; the vendor took it to the team. Canned templates need no Meta approval. |
| 54:01-end | Wrap-up | IVR flows for every agent confirmed; agent training for the whole team to be scheduled after WhatsApp templates are fixed. |

## Things promised by Ozonetel that still depend on them
HubSpot integration session (screen pop, URL-to-push), transcript API access, sticky-agent WhatsApp routing, fixing the
missing template button (now fixed), and a click-to-call HubSpot Chrome extension (not found publicly; ask them).
