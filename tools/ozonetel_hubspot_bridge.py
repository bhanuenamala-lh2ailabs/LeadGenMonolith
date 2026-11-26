#!/usr/bin/env python3
"""Ozonetel CloudAgent <-> HubSpot bridge for every calling vertical (Coding, CAD, Financial services, Healthcare, RAT; MAIN + COMPANYOPS + RAT portals).  Built 2026-11-24 for the Coding end-to-end test;
made per-pipeline 2026-11-25 (every vertical has the same outcome classes but its own stage ids: see PIPES; `verify` checks them live).

Why it exists: Ozonetel only logs ANSWERED calls to HubSpot and never moves a deal.  This script closes the gap:
  push   a deal at a calling stage (Cold Call / No Pickup n) -> its contact's +91 mobile is added to the owner's Ozonetel outbound
         campaign (AddCampaignData); the deal id travels in the `name` field, which Ozonetel returns as UUI in the CDR.
  sync   reads the day's Ozonetel CDR for the campaign(s), matches each call to a deal (UUI = deal id, else dialled number), and
         - NOT ANSWERED / busy / no answer / voicemail  -> deal moves one rung down the No Pickup ladder
           (Cold Call -> No Pickup 1 -> 2 -> 3 -> Dead/ColdCall/NoPickup) and a note records the call;
         - Wrong number -> Dead/ColdCall/WrongNumber;
         - Connected / Meeting booked / anything answered -> NO stage move (a human decides), only a note, and only if Ozonetel's
           own HubSpot connector did not already log it (we never duplicate answered calls).
Safety (CLAUDE.md rules): dry run unless --apply; every HubSpot write is appended to LOG; processed UCIDs are remembered so a
re-run never moves a deal twice; `push` only takes +91 mobiles; --deal restricts to explicit ids (test mode).  No secrets are printed.

Usage:
  python3 tools/ozonetel_hubspot_bridge.py push [--pipeline MAIN_CODING|CO_CODING|MAIN_CAD|...] --deal 375730973423   # dry run (default portal MAIN)
  python3 tools/ozonetel_hubspot_bridge.py push --deal 375730973423 --apply
  python3 tools/ozonetel_hubspot_bridge.py sync [--date YYYY-MM-DD] [--deal ID ...] [--apply]
Ozonetel limits: CDR 2 requests/min and one day per call (last 15 days); AddCampaignData 100/min.
The Ozonetel account uses TOKEN_AUTH (see ozo_headers); if it is ever switched to BASIC_AUTH the header code must change.
"""
import argparse, json, re, sys, time
from datetime import datetime, date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "data" / "audit"; AUDIT.mkdir(parents=True, exist_ok=True)
LOG = AUDIT / "ozonetel_bridge_log.jsonl"
STATE = AUDIT / "ozonetel_bridge_state.json"

env = {}
for _l in open(ROOT / ".env", encoding="utf-8"):
    if "=" in _l and not _l.lstrip().startswith("#"):
        _k, _v = _l.split("=", 1); env[_k.strip()] = _v.strip().strip('"').strip("'")

HS = "https://api.hubapi.com"
OZO = "https://in1-ccaas-api.ozonetel.com"          # domestic (India) CCaaS domain, per Ozonetel docs
OZO_USER = env.get("OZONETEL_ACCOUNT", "lh2_ai")     # CloudAgent account name (the admin username)
OZO_KEY = env["OZONETEL_API_KEY"]
_TOK = {}


def ozo_headers(area):
    """Auth mode history: 24 Nov first attempts failed with 'Authorization for This User is Null' (API auth not enabled); after Ozonetel
    enabled it the token style also stopped working, so the account is in BASIC_AUTH: just the apiKey header.  (area kept for callers.)"""
    return {"apiKey": OZO_KEY, "Content-Type": "application/json"}


# One entry per (portal, pipeline) the callers work in.  Labels differ per vertical, STAGE IDS DIFFER per pipeline (verified live 2026-11-25 via
# GET /crm/v3/pipelines/deals; run `python3 tools/ozonetel_hubspot_bridge.py verify` to re-check them).  Roles:
#   COLD start stage | NP1..NP3 no-pickup ladder (a pipeline may have fewer rungs) | DEAD_NOPICKUP end of the ladder | DEAD_WRONGNUM | DEAD_NOTINT |
#   DEAD_WRONGFIT | INTERESTED (only where the pipeline has a clear 'interested' stage; otherwise the disposition adds a note and moves nothing).
PIPES = {
    "MAIN_CODING":   {"portal": "MAIN", "pipeline": "default", "COLD": "3992480462", "NP1": "4426386125", "NP2": "4425812696", "NP3": "4426386126",
                      "DEAD_NOPICKUP": "4102985416", "DEAD_WRONGNUM": "4099250912", "DEAD_NOTINT": "4036632310", "DEAD_WRONGFIT": "4036687547", "INTERESTED": "3992480465"},
    "MAIN_CODING_AJAY": {"portal": "MAIN", "pipeline": "2791526136", "COLD": "4734375655", "NP1": "4734375659", "NP2": "4734375660", "NP3": "4734375661",
                      "DEAD_NOPICKUP": "4734376637", "DEAD_WRONGNUM": "4734376635", "DEAD_NOTINT": "4734375673", "DEAD_WRONGFIT": "4734376634", "INTERESTED": "4734375662"},
    "CO_CODING":     {"portal": "COMPANYOPS", "pipeline": "2608440044", "COLD": "4405141186", "NP1": "4425812699", "NP2": "4425812700", "NP3": "4426386127",
                      "DEAD_NOPICKUP": "4405141202", "DEAD_WRONGNUM": "4405141201", "DEAD_NOTINT": "4405141199", "DEAD_WRONGFIT": "4405141200", "INTERESTED": "4405141188"},
    "MAIN_CAD":      {"portal": "MAIN", "pipeline": "2676866798", "COLD": "4552962761", "NP1": "4664302320", "NP2": "4665200328", "NP3": "4667023055",
                      "DEAD_NOPICKUP": "4552962780", "DEAD_WRONGNUM": "4552962778", "DEAD_NOTINT": "4552962779", "DEAD_WRONGFIT": "4552962777"},
    "CO_CAD":        {"portal": "COMPANYOPS", "pipeline": "2787355365", "COLD": "4727131863", "NP1": "4727131864", "NP2": "4727131865", "NP3": "4727131866",
                      "DEAD_NOPICKUP": "4729253581", "DEAD_WRONGNUM": "4729253579", "DEAD_NOTINT": "4729253580", "DEAD_WRONGFIT": "4727131880"},
    "MAIN_FINSERV":  {"portal": "MAIN", "pipeline": "2661184243", "COLD": "4521453300", "NP1": "4521453304", "NP2": "4521453305", "NP3": "4521454266",
                      "DEAD_NOPICKUP": "4521454283", "DEAD_WRONGNUM": "4521454281", "DEAD_NOTINT": "4521454282", "DEAD_WRONGFIT": "4521454280"},
    "CO_FINSERV":    {"portal": "COMPANYOPS", "pipeline": "2708476651", "COLD": "4604380870", "NP1": "4606437102", "NP2": "4606437103", "NP3": "4606437104",
                      "DEAD_NOPICKUP": "4606438081", "DEAD_WRONGNUM": "4606438079", "DEAD_NOTINT": "4606438080", "DEAD_WRONGFIT": "4606438078"},
    "MAIN_HEALTH":   {"portal": "MAIN", "pipeline": "2632187606", "COLD": "4460814053", "NP1": "4460814056", "NP2": "4499641026", "NP3": "4499641027",
                      "DEAD_NOPICKUP": "4499641032", "DEAD_WRONGNUM": "4498791119", "DEAD_NOTINT": "4499641031", "DEAD_WRONGFIT": "4460814072"},
    "RAT_RAP":       {"portal": "RAT", "pipeline": "2575252183", "COLD": "4332503773", "NP1": "4332503774",     # RAT has ONE No Pickup stage: Cold -> No Pickup -> Dead
                      "DEAD_NOPICKUP": "4332503792", "DEAD_WRONGNUM": "4332503790", "DEAD_NOTINT": "4332503791", "DEAD_WRONGFIT": "4332503789"},
}
PORTAL_KEY = {"MAIN": "HUBSPOT_KEY_MAIN", "COMPANYOPS": "HUBSPOT_KEY_COMPANYOPS", "RAT": "HUBSPOT_KEY_RAT"}
ROLE_LABEL = {"COLD": "Cold / first call stage", "NP1": "No Pickup 1", "NP2": "No Pickup 2", "NP3": "No Pickup 3", "DEAD_NOPICKUP": "Dead / no pickup",
              "DEAD_WRONGNUM": "Dead / wrong number", "INTERESTED": "Interested", "DEAD_NOTINT": "Dead / not interested", "DEAD_WRONGFIT": "Dead / wrong fit"}
LADDER_ROLES = ["COLD", "NP1", "NP2", "NP3", "DEAD_NOPICKUP"]      # each unanswered call moves one rung right (rungs a pipeline lacks are skipped)
CALLING_ROLES = {"COLD", "NP1", "NP2", "NP3"}
# Ozonetel disposition (lower-case) -> (kind, target role).  Applied ONLY while the deal is still at a calling stage, so a deal a human
# already moved further down the funnel is never dragged back.  'callback requested' and the generic answered ones never move a stage.
DISPO_STAGE = {"interested": ("INTERESTED", "INTERESTED"), "not interested": ("NOTINTERESTED", "DEAD_NOTINT"),
               "wrong fit": ("WRONGFIT", "DEAD_WRONGFIT"), "wrong number": ("WRONGNUMBER", "DEAD_WRONGNUM")}


class Portal:
    """One HubSpot pipeline (kept the old class name): its portal token + stage-id <-> role lookups.  `name` is the PIPES key."""
    def __init__(self, name):
        c = PIPES[name]; self.name = name; self.portal = c["portal"]; self.pipeline = c["pipeline"]
        self.headers = {"Authorization": "Bearer " + env[PORTAL_KEY[c["portal"]]], "Content-Type": "application/json"}
        self.stage = {r: c[r] for r in ROLE_LABEL if r in c}; self.role = {v: k for k, v in self.stage.items()}
        self.ladder = [r for r in LADDER_ROLES if r in self.stage]
        self.labels = {}
    def label(self, stage_id):
        return self.labels.get(stage_id) or ROLE_LABEL.get(self.role.get(stage_id), stage_id)
    def calling(self, stage_id): return self.role.get(stage_id) in CALLING_ROLES


# HubSpot deal owner id -> (PIPES key, Ozonetel outbound campaign).  Owner ids are per portal.  One vertical per rep.
OWNER_CAMPAIGN = {
    "95472647":  ("MAIN_CODING", "out_bhanu_coding"),              # Bhanu Enamala (test seat)
    "168572330": ("MAIN_CODING", "out_shagufta_coding"),           # Shagufta Khan (on leave 25 Nov)
    "169969435": ("MAIN_CODING", "out_swastik_coding"),            # Swastik Palit
    "171259734": ("MAIN_CODING_AJAY", "out_ajay_coding"),          # Ajay D: his own pipeline 'Coding - Ajay' (MAIN 2791526136)
    "168341981": ("CO_CODING", "out_vaishnavi_coding"),            # Vaishnavi Kannan: Coding pipeline lives in COMPANYOPS
    # CAD
    "170075017": ("MAIN_CAD", "out_sagnik_cad"),                   # Sagnik Debnath (renamed from out_sagnik_engineering 25 Nov)
    "168015679": ("CO_CAD", "out_amisha_cad"),                     # Amisha Pujari: CAD since 25 Nov (renamed from out_amisha_finserv)
    "168829625": ("RAT_RAP", "out_rohan_cad"),                     # Rohan Danny Machado: RAT portal, Rapid Action Team
    # Financial services
    "169098409": ("CO_FINSERV", "out_pratyush_finserv"),           # Pratyush Anand (COMPANYOPS)
    "171919288": ("MAIN_FINSERV", "out_sakshi_finserv"),           # Sakshi Pere
    # Medical / healthcare
    "171259735": ("MAIN_HEALTH", "out_dhanush_medical"),           # Dhanush Settipalli
    "96573782":  ("MAIN_HEALTH", "out_yuktha_medical"),            # Yuktha Anand
}
# Ozonetel dispositions that mean "nobody spoke to the lead" (case-insensitive).
NO_CONTACT_DISPO = {"busy", "no answer", "left voicemail", "left live message"}


def log(kind, **kw):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"), "kind": kind, **kw}) + "\n")


def hs(portal, method, path, body=None):
    r = requests.request(method, HS + path, headers=portal.headers, json=body, timeout=60)
    if r.status_code == 429:
        time.sleep(3); r = requests.request(method, HS + path, headers=portal.headers, json=body, timeout=60)
    return r


def india_mobile(raw):
    """Return a bare 10-digit Indian mobile (starts 6-9) from +91 / 91 / 0 / plain forms, else None.  Push gate: +91 numbers only."""
    d = re.sub(r"\D", "", raw or "")
    if len(d) == 12 and d.startswith("91"): d = d[2:]
    elif len(d) == 11 and d.startswith("0"): d = d[1:]
    return d if re.fullmatch(r"[6-9]\d{9}", d) else None


def deal_info(portal, deal_id):
    r = hs(portal, "GET", f"/crm/v3/objects/deals/{deal_id}?properties=dealname,dealstage,pipeline,hubspot_owner_id")
    if r.status_code != 200: raise SystemExit(f"deal {deal_id}: HTTP {r.status_code}")
    p = r.json()["properties"]
    a = hs(portal, "GET", f"/crm/v4/objects/deals/{deal_id}/associations/contacts").json().get("results", [])
    contact = None
    if a:
        cid = a[0]["toObjectId"]
        c = hs(portal, "GET", f"/crm/v3/objects/contacts/{cid}?properties=firstname,lastname,phone,mobilephone").json()
        contact = {"id": cid, **c.get("properties", {})}
    return p, contact


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"done_ucids": []}


def owner_route(pipe_name, deal_owner):
    """-> campaign when this owner is mapped to this pipeline, else None (owner ids are per portal, so a match on the wrong pipeline is ignored)."""
    pn, camp = OWNER_CAMPAIGN.get(deal_owner or "", (None, None))
    return camp if pn == pipe_name else None


def cmd_push(a):
    for did in a.deal:
        portal = Portal(a.pipeline)
        p, c = deal_info(portal, did)
        if p["pipeline"] != portal.pipeline: print(did, f"SKIP not in pipeline {portal.name}"); continue
        if not portal.calling(p["dealstage"]): print(did, "SKIP stage", portal.label(p["dealstage"]), "is not a calling stage"); continue
        camp = owner_route(portal.name, p.get("hubspot_owner_id"))
        if not camp: print(did, "SKIP owner", p.get("hubspot_owner_id"), f"has no Ozonetel campaign mapped for {portal.name}"); continue
        num = india_mobile((c or {}).get("mobilephone")) or india_mobile((c or {}).get("phone"))
        if not num: print(did, "SKIP no +91 mobile on the associated contact"); continue
        name = f"{(c.get('firstname') or '')} {(c.get('lastname') or '')}".strip()
        body = {"campaignName": camp, "phoneNumber": num, "name": str(did), "userName": OZO_USER, "action": "start",
                "CustomFields1": p["dealname"][:80], "CustomFields2": name[:80], "CustomFields3": portal.label(p["dealstage"]),
                "priority": 1, "checkDuplicate": False}
        shown = {**body, "phoneNumber": num[:2] + "******" + num[-2:]}
        print(("PUSH " if a.apply else "DRY  "), did, f"[{portal.name}] ->", camp, json.dumps(shown))
        if a.apply:
            r = requests.post(OZO + "/ca_apis/AddCampaignData", headers=ozo_headers("ca_apis"), json=body, timeout=60)
            print("   Ozonetel:", r.status_code, r.text[:300]); log("push", portal=portal.name, deal=did, campaign=camp, status=r.status_code, resp=r.text[:300])


def fetch_cdr(day, campaign):
    body = {"fromDate": f"{day} 00:00:00", "toDate": f"{day} 23:59:59", "userName": OZO_USER, "campaignName": campaign}
    r = requests.request("GET", OZO + "/ca_reports/fetchCDRDetails", headers=ozo_headers("ca_reports"), json=body, timeout=120)
    try: j = r.json()
    except Exception: raise SystemExit(f"CDR: non-JSON answer HTTP {r.status_code}: {r.text[:200]}")
    if j.get("status") not in ("success", "Success"):
        raise SystemExit(f"CDR: {j.get('status')} - {j.get('message')}")
    return j.get("details", [])


def classify(row):
    """-> ('NOPICKUP'|'WRONGNUMBER'|'ANSWERED', why).  Answered means the customer leg really connected."""
    st = (row.get("Status") or "").lower(); cust = (row.get("CustomerDialStatus") or "").lower(); dis = (row.get("Disposition") or "").strip().lower()
    if dis in DISPO_STAGE: return DISPO_STAGE[dis][0], dis       # wrong number / interested / not interested / wrong fit
    if dis == "callback requested": return "CALLBACK", dis       # no stage move (rep set a callback time in Ozonetel)
    if st != "answered" or cust not in ("answered", ""): return "NOPICKUP", f"status={row.get('Status')} customer={row.get('CustomerDialStatus')}"
    if dis in NO_CONTACT_DISPO: return "NOPICKUP", "disposition " + dis
    return "ANSWERED", dis or "no disposition"


def cmd_sync(a):
    day = a.date or date.today().isoformat()
    st = load_state(); done = set(st["done_ucids"]); moves = 0
    for pn, camp in sorted(set(OWNER_CAMPAIGN.values())):
        portal = Portal(pn)
        if a.pipeline and a.pipeline != pn: continue
        try: rows = fetch_cdr(day, camp)
        except SystemExit as e: print(f"{camp} [{pn}] {day}: skipped - {e}"); continue
        print(f"{camp} [{pn}] {day}: {len(rows)} CDR rows")
        for r in sorted(rows, key=lambda x: (x.get("CallDate", ""), x.get("StartTime", ""))):
            ucid = str(r.get("UCID") or r.get("CallID"))
            deal = re.sub(r"\D", "", str(r.get("UUI") or ""))
            if not deal: print("  skip", ucid, "no UUI (not a bridge-pushed call)"); continue
            if a.deal and deal not in a.deal: continue
            if ucid in done: print("  skip", ucid, "already processed"); continue
            kind, why = classify(r)
            p, _c = deal_info(portal, deal); cur = p["dealstage"]
            if p["pipeline"] != portal.pipeline: print(f"  {ucid} deal {deal} SKIP not in the {pn} Coding pipeline"); continue
            line = f"  {ucid} deal {deal} [{portal.label(cur)}] {r.get('StartTime')} -> {kind} ({why})"
            new = None; role = portal.role.get(cur)
            if kind == "NOPICKUP" and role in portal.ladder[:-1]: new = portal.stage[portal.ladder[portal.ladder.index(role) + 1]]
            elif kind in ("WRONGNUMBER", "INTERESTED", "NOTINTERESTED", "WRONGFIT") and role in CALLING_ROLES:
                new = portal.stage.get(DISPO_STAGE[why][1])    # None where the pipeline has no such stage (e.g. no 'Interested'): note only
            print(line, "=> stage", portal.label(new) if new else "unchanged", "" if a.apply else "(dry run)")
            if not a.apply: continue
            if new:
                u = hs(portal, "PATCH", f"/crm/v3/objects/deals/{deal}", {"properties": {"dealstage": new}})
                log("stage", portal=pn, deal=deal, ucid=ucid, old=cur, new=new, http=u.status_code); moves += 1
            if kind != "ANSWERED":      # answered calls are logged by Ozonetel's own HubSpot connector; we only add notes for the rest
                txt = (f"Ozonetel call {r.get('CallDate')} {r.get('StartTime')} - {kind.lower()} ({why}). Agent {r.get('AgentID')}. "
                       f"Duration {r.get('Duration')}." + (f" Deal moved to {portal.label(new)}." if new else ""))
                n = hs(portal, "POST", "/crm/v3/objects/notes", {"properties": {"hs_note_body": txt, "hs_timestamp": datetime.now().astimezone().isoformat()},
                       "associations": [{"to": {"id": deal}, "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 214}]}]})
                log("note", portal=pn, deal=deal, ucid=ucid, http=n.status_code)
            done.add(ucid)
    if a.apply:
        st["done_ucids"] = sorted(done); STATE.write_text(json.dumps(st))
        print("stage moves applied:", moves, "| log:", LOG)


def cmd_verify(a):
    """Check every stage id in PIPES against the LIVE pipeline definition and print its real label.  Exit 1 on any missing id."""
    bad = 0
    for name in PIPES:
        P = Portal(name)
        r = requests.get(HS + "/crm/v3/pipelines/deals/" + P.pipeline, headers=P.headers, timeout=60)
        if r.status_code != 200: print(f"{name}: HTTP {r.status_code} for pipeline {P.pipeline}"); bad += 1; continue
        live = {x["id"]: x["label"] for x in r.json()["stages"]}
        print(f"{name} [{P.portal} {P.pipeline} '{r.json()['label']}']")
        for role, sid in P.stage.items():
            ok = sid in live; bad += (not ok)
            print(f"   {'ok ' if ok else 'MISSING'} {role:14s} {sid} {live.get(sid, '')}")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("push"); p1.add_argument("--pipeline", choices=list(PIPES), default="MAIN_CODING"); p1.add_argument("--deal", nargs="+", required=True); p1.add_argument("--apply", action="store_true"); p1.set_defaults(fn=cmd_push)
    p2 = sub.add_parser("sync"); p2.add_argument("--pipeline", choices=list(PIPES)); p2.add_argument("--date"); p2.add_argument("--deal", nargs="*"); p2.add_argument("--apply", action="store_true"); p2.set_defaults(fn=cmd_sync)
    p3 = sub.add_parser("verify"); p3.set_defaults(fn=cmd_verify)
    a = ap.parse_args(); a.fn(a)
