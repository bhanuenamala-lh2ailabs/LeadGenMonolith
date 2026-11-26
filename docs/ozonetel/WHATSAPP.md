# WhatsApp on Ozonetel

## Setup state
- WhatsApp is onboarded through Ozonetel's BSP on one dedicated number (the DID kept out of the rep pool).
- **`whatsapp` skill**: contains every rep who will use WhatsApp (add each new agent here yourself; it is not automatic).
  Queue timeout **5 min**, fallback rule **Parking** (not Disconnect), so a chat nobody picks up in 5 min lands in
  the **parking lot** and any free agent can retrieve it.
- **WhatsApp campaign** (under *inbound* campaigns): 5 concurrent chats per agent (range 1-20), disposition type toolbar,
  wrap-up 120 s, IVR flow "WhatsApp", optional block-number group. Do not remove the skill from the campaign.
- Reps must be in **Blended** (or Digital) mode to receive chats.

## Templates
- WhatsApp only allows the business to start a chat with a **Meta-approved template**. Create them in the panel under
  **Templates > WhatsApp V2 > New template** (the "Add New" button was missing for a while and was fixed by Ozonetel on
  24-25 Nov). Only the sample template `welcome` exists today.
- Four drafts were written (initial hello, no-pickup follow-up, meeting confirmation, resource share) but **not
  submitted to Meta**. Marketing-category templates need a clear reason and customer opt-in. Cold WhatsApp to people who
  never opted in risks quality rating and number blocks; decide the opt-in approach before submitting.
- Agents can also create **canned (quick-reply) templates** that do not need Meta approval for use inside a live chat.
- Suggested WhatsApp-specific dispositions: chat connected, document shared, document received.

## How WhatsApp fits each dialer
Voice leads stay on the rep's DID and outbound campaign. WhatsApp is a **shared** channel on one number: a rep can open
a chat from the toolbar and send a template to a lead they just called (typically after No Pickup). An inbound reply is
a new chat on the shared queue.

## The routing gap (the thing to fix next)
By default a WhatsApp reply goes to the **shared queue and whichever agent is free**, not to the rep who owns the lead.
That breaks the "leads stay with the rep" design. Ozonetel said a **Sticky agent** feature has to be configured for
WhatsApp so a chat goes back to the agent who connected first.
- The voice IVR Transfer node has an optional **Sticky agent** field (fixed agent id or a variable).
- The WhatsApp flow uses a **CCTransfer** node whose settings would not open in the designer, so this must be configured
  **by Ozonetel support**. Ask them to enable and configure sticky routing on the WhatsApp flow. Until then, WhatsApp is
  usable for sending templates but replies are not owner-routed.

## Open items
Templates not submitted; sticky routing not configured; WhatsApp dispositions not created; screen pop to HubSpot not set.
