# Ozonetel admin panel guide

Admin panel: https://cloudagent.ozonetel.com (login tab **Admin**). Account name: `lh2_ai`.
Left menu has five tabs: **Dashboard** (live agent monitoring), **Reports** (Live = today, Historic = up to yesterday),
**Campaign**, **Templates** (WhatsApp), **Admin** (all configuration).

## 1. How the pieces fit (the one-to-one design)
```
customer calls DID --> inbound campaign (inb_<DID>) --> IVR flow --> Transfer node --> skill --> agent
agent dials out    --> outbound campaign (out_<rep>_<vertical>, same DID) --> skill --> agent
```
- **Agent ID** = the rep's work email.
- **Skill** = a "bridge" between a DID and an agent. In the one-to-one design each rep has their own skill with only
  that rep in it (priority 1). Skills have **no name field you can rename** later, so name them right the first time
  (`<name>_<vertical>`).
- **IVR flow** = one per rep. Make it by *Save a copy* of an existing flow, rename it, then in the designer open the
  Transfer node and set the skill. The campaign looks up its IVR flow, the flow transfers to the skill, the skill
  holds the rep.
- **Campaign** = inbound (incoming, manual, click-to-call, WhatsApp) or outbound (bulk dialer). Each rep has one of each,
  on the same DID.
- **DID** = the Bengaluru mobile number shown to the customer. One DID is reserved for WhatsApp; never give it to a rep.

## 2. Agents (Admin > Agents)
- Create one by hand (**Add agent**) or in bulk (**Bulk import agent**, download the sample, fill, upload).
- Fields: Agent ID (we use the work email), full name, email, password (3-50 chars), **mode**, auto-answer, SIP location.
- **Mode**: `Blended` = inbound + outbound dialer + manual + chats (priority: inbound, then dialer, then manual).
  We use Blended for everyone. Other modes: Inbound only, Manual only, Preview/Progressive only, Digital (chat only).
- **Auto-answer SIP call = All**: the system picks up on the agent's behalf (within ~1 s) so the rep just talks.
- **Bulk import does NOT set SIP location or skills.** After any bulk create you must (a) add the agents to the SIP
  location and (b) create each one's skill separately.
- Bulk file columns: agent id, name, email, agent data, then mode flags (1 = on, 0 = off) and settings. The agent ID
  must be unique. **No password column is used**; passwords are set by hand (see section 8).
- Agents must be **removed from the default "General" skill** (otherwise they get random calls) and **added to the
  `whatsapp` skill** (every rep who will use WhatsApp).
- **Call recording pause**: we do not want agents to pause recording. Untick it per agent (Agent > Call Controller >
  Edit > untick Call Recording) or via **Bulk update** (plus icon, choose "Call recording", Disable, Apply).
  Known panel bug: for six agents the dialog's Save sent no request. Retry or ask Ozonetel.

## 3. SIP location (Admin > SIP location > "Bangalore_Public")
Every agent must be in the SIP location or toolbar SIP login fails. Open it, **Edit**, add the agents in the drop-down.
Do it again after every bulk create.

## 4. Skills (Admin > Configuration > Skills > New skill)
Settings we use: record "conversation only" or full as needed; hunting number = any number from the pool (mandatory,
no effect on calling; we used consecutive numbers per rep); **queue size 1** (we have no extra channels); **queue
timeout 1 min**; fallback rule **disconnect**; priority **1**; assign the one agent. Skill details 1-3 are ignored.
The `whatsapp` skill is different: 5 min queue timeout, fallback **Parking** (see WHATSAPP.md).

## 5. IVR flows (Admin > IVR flows)
1. Double-click an existing flow, **Save a copy**, then **Edit** and rename it (put the skill name in it).
2. Row action **Design** opens the designer (`/ivrdd/index.html#/flows/<id>/userId/<account id>`).
3. Double-click the **Transfer** node, set the node tag and the **skill**. Optional "Sticky agent" field (see WHATSAPP.md).
4. Save. A flow needs its skill to exist first.

## 6. Campaigns (Campaign menu)
**Inbound** (copy one with *Copy campaign*, change DID and name, then change IVR flow and skill):
- Name `inb_<DID>`. Disposition type **toolbar**. Wrap-up **120 s**. IVR flow = the rep's flow. All dispositions ticked.
- **ACW for unanswered calls: ON** (lets the rep dispose failed/unanswered manual calls). **Allow manual dialing: ON**.
- Start the campaign with its toggle. (Inbound campaigns are RUNNING.)

**Outbound (progressive)** (copy an existing one, rename via Settings > Edit basic settings, then set the skill):
- Name `out_<rep>_<vertical>`, type **progressive**, the rep's DID, **dial method non-agent-wise** plus the rep's skill so
  only that rep gets the calls.
- Dispositions all ticked. **Number of tries 1** (the bridge manages retries), dial interval 5 s, customer ring time
  **45 s** (minimum useful; shorter looks like a missed call), wrap-up 120 s, record "conversation only", run
  **10:00-19:00**, priority 1, ACW for unanswered ON, Allow manual dialing ON.
- **Data mapping `phone_name_v2`**: headers must be exactly `PhoneNumber, Name, CustomFields1, CustomFields2, CustomFields3`
  (headers are vertical in the mapping upload file, horizontal in data files). `Name` is returned as **UUI** in the call
  records; the bridge puts the HubSpot deal id there.
- A new outbound campaign is **READY (toggle off)**. Turn it on only when data is being pushed.
- "Recent first" = LIFO (default FIFO). "Dial customer first" occupies the agent only after the customer answers.
- Block-number group (Admin > Manage numbers > Block number) can be attached per campaign (block or allow-list).
- Holiday list (Admin > Holidays) stops campaigns on listed dates.
- General Info fields **URL to push** and **Screen pop URL** are for the HubSpot integration (not yet set, see TODO).

## 7. Dispositions (Admin > Configuration > Dispositions)
Two-step: create the list (Admin > Configurations > Dispositions > New Reason), then **tick them in every campaign**
(campaign > General Info > Edit > Dispositions picker > Save Changes). A new disposition does nothing for a rep until it
is ticked in that rep's campaigns. Read live on 26 Nov 2026 there are **14**: Busy, Callback requested, Connected,
General_enquiry, Interested, Left live message, Left voicemail, Meeting booked, No answer, Not interested, Wrong fit,
Wrong number, plus **1st Interest Sent** and **1st Interest Follow Up** (added 26 Nov for the CAD/RAT team and ticked in
the three CAD/RAT outbound campaigns only; see STATUS_AND_TODO). The bridge reads these (case-insensitive) from the
call records; see API_AND_BRIDGE.md section 5. If you add or rename a disposition, update `DISPO_STAGE` /
`NO_CONTACT_DISPO` in the bridge.

## 8. Passwords
- Agent passwords are set by a **human** in the panel: Admin > People > Agents > double-click row > three-dot menu by the
  name > Edit basic info > Password. An AI agent must never type them.
- All agents were given the same temporary default; **Admin > Settings > Agent settings > "Allow agent to change
  password" is ON**, so each rep changes it on first login. The agents were emailed to do so. The default itself is
  not stored in this repo; ask the previous owner.
- The admin password is in `.env` only (`OZONETEL_PASSWORD`).

## 9. Agent toolbar (what a rep does)
https://agent.cloudagent.ozonetel.com, **Agent** tab. Account ID `lh2_ai`, Agent ID = work email, password. Choose
**SIP** (not Phone) and allow microphone. They then set Ready, take calls, dispose each call in the toolbar within the
120 s wrap-up, and use pause reasons for breaks. Admin sets pause reasons under Admin > Pause reasons (duration in
HH:MM:SS where the first field is 0; "no time limit" for meetings).

## 10. Other admin settings worth knowing
- **Manage numbers**: the SIP numbers allotted to the account.
- **Dial out**: when all agents are busy, route the overflow to an admin/supervisor phone (they see the DID, not the customer).
- **Transfer numbers**: list reps pick from to transfer a call (admin numbers must be prefixed with 0, no SIP).
- **Block number**: numbers/groups with optional expiry; a group must be enabled per campaign.
- **Bulk update**: one change per entry (plus icon), applies to chosen agents at once.
- **Script**: text shown to the rep on a connected call (campaign > Script).
- **Settings > Integration**: native HubSpot call-field mapping. **Settings > Callback URL** is empty.
- **Groups / sub-admins** only matter if someone needs to see just their team's reports.

## 11. Panel quirks (learned the hard way, important if an AI browser agent drives it)
- The **first click after any page load or dropdown is often ignored**; click twice or take a screenshot to confirm.
- List rows **open on double-click**. Check you opened the right row before editing (page 2 stays after a navigate).
- Custom dropdowns need **click then type**; `form_input` only works on native selects.
- **Multi-select pickers revert unticks when the search text changes.** Tick one, **Save immediately**, then repeat.
- The campaign list **re-sorts by last-modified** after saves; re-find the row each time.
- A text field needs a blank click first. In the hunting-number picker click into the input before selecting text.
- Panel session logs out; a human must log back in (an AI never enters credentials).
- DID numbering has gaps: one DID in the series does not exist on the account; check the DID list, do not assume.
