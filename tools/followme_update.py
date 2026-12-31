#!/usr/bin/env python3
"""Reads FollowMe's public vessel list (API v6) and updates boats-status.json.
Runs on GitHub Actions; the API key comes from the FOLLOWME_KEY secret."""
import json, os, sys, time, urllib.request

KEY = os.environ.get("FOLLOWME_KEY", "").strip()
if not KEY:
    print("No FOLLOWME_KEY secret yet - nothing to do."); sys.exit(0)

OURS = {17956:"falakee-3-k-7",8962:"nasru-speed-cr7",19200:"kinan-express",8580:"seafly-express-thaa-atoll-ferry",4990:"laser",18942:"dmma-express-10",18029:"bonus-2",18090:"asurumaa-k7",11461:"verona",17448:"kandu-roadhi",
 6794:"nafa-n-10",14910:"sea-queen",18043:"nasru-1",11190:"nasru-5",17675:"raasthaa",19065:"aailaa",5912:"black-coral",11129:"mas-roadhi",
 12901:"udhuhey-thari",18477:"hmhi-travels-07",18316:"haisam",17821:"ummeedhu-n-13",14587:"beach-cruiser",12013:"green-line",
 6985:"kaamiyaabu-7",18684:"bbc-supply",15586:"bankaru-express",11081:"hivvaru-4",18409:"azum-4",18506:"coral-searex",
 18472:"detour-jupiter",8989:"dream-speed-2",18747:"dream-speed-4",10757:"endheri-goma",14155:"ishqu-baaru",
 19248:"maal-express-n-12",17888:"magufahi",18811:"nasru-speed-12",9700:"noofaru-express",11680:"ramzu-2",14208:"senora-wake",17894:"thaaj-boat",17381:"violet-boat",19371:"misraab",13565:"khazaana-ferry-maamigili",18871:"neo-queen"}
# Follow-up checks (hourly run): only the boats heading to Malé, once their approx. arrival time + 1 hour has passed;
# keep checking them each hour after that until they are in Malé. Nothing due -> do nothing.
ONLY_HEADING = os.environ.get("ONLY_HEADING") == "1"
DUE = set()
if ONLY_HEADING:
    import re as _re
    _st = json.load(open("boats-status.json"))
    try:  # speedboats are never followed as "heading to Malé" (user, 26 Dec)
        _h = open("boats.html", encoding="utf-8").read()
        _SPD = {_re.sub(r"^-|-$", "", _re.sub(r"[^a-z0-9]+", "-", n.lower())) for n, t in _re.findall(r'"n": "([^"]+)"[^}]*?"t": "([^"]*)"', _h) if "speed" in t.lower()}
    except Exception:
        _SPD = set()
    _now = time.time() * 1000
    for _k, _v in _st.items():
        if not isinstance(_v, dict) or _k in _SPD or _v.get("dir") != "to-male" or not _v.get("at"): continue
        _m = _re.search(r"(\d+(?:\.\d+)?)\s*km/h", _v.get("note", ""))
        _spd = float(_m.group(1)) if _m else 0
        _eta = _v["at"] + (_v["dm"] * 1.15 / _spd * 3600e3 if _spd >= 3 and _v.get("dm") else 0)
        if _now >= _eta + 3600e3: DUE.add(_k)
    if not DUE:
        print("No boat heading to Malé is due for a follow-up check."); sys.exit(0)
    print("Follow-up check for:", sorted(DUE))
ISLANDS = "Bodufolhudhoo Feridhoo Gangehi Himandhoo Maalhos Mathiveri Rasdhoo Thoddoo Ukulhas Dhangethi Dhidhdhoo Dhigurah Fenfushi Hangnaameedhoo Kunburudhoo Mahibadhoo Mandhoo Omadhoo Bandidhoo Hulhudheli Kudahuvadhoo Maaenboodhoo Meedhoo Rinbudhoo Bileiydhoo Dharanboodhoo Feeali Magoodhoo Nilandhoo Guraidhoo Dhiggaru Kolhufushi Maduvvari Mulah Muli Naalaafushi Raiymandhoo Veyvah Buruni Dhiyamigili Gaadhiffushi Hirilandhoo Kandoodhoo Kinbidhoo Madifushi Thimarafushi Vandhoo Veymandoo Vilufushi Felidhoo Fulidhoo Rakeedhoo Thinadhoo".split()
PREFIX = {"HA":"HA.","HDH":"HDh.","SH":"Sh.","N":"N.","R":"R.","B":"B.","LH":"Lh.","K":"K.","AA":"AA.","ADH":"ADh.","AD":"ADh.",
 "V":"V.","M":"M.","F":"F.","DH":"Dh.","TH":"Th.","L":"L.","GA":"GA.","GDH":"GDh.","GN":"Gn.","S":"S."}
PHONES = {18566: "7806070"}
SPEED = {18566, 18871}  # speed launches: letters and small items only  # other boats' numbers we know (FollowMe ID: phone)
ATOLL = {}
for a, names in {"AA.":"Bodufolhudhoo Feridhoo Gangehi Himandhoo Maalhos Mathiveri Rasdhoo Thoddoo Ukulhas",
 "ADh.":"Dhangethi Dhidhdhoo Dhigurah Fenfushi Hangnaameedhoo Kunburudhoo Mahibadhoo Mandhoo Omadhoo",
 "Dh.":"Bandidhoo Hulhudheli Kudahuvadhoo Maaenboodhoo Meedhoo Rinbudhoo", "F.":"Bileiydhoo Dharanboodhoo Feeali Magoodhoo Nilandhoo",
 "M.":"Dhiggaru Kolhufushi Maduvvari Mulah Muli Naalaafushi Raiymandhoo Veyvah",
 "Th.":"Buruni Dhiyamigili Gaadhiffushi Hirilandhoo Kandoodhoo Kinbidhoo Madifushi Thimarafushi Vandhoo Veymandoo Vilufushi",
 "V.":"Felidhoo Fulidhoo Rakeedhoo Thinadhoo", "K.":"Guraidhoo"}.items():
    for n in names.split(): ATOLL[n] = a + " " + n
def male_name(loc):
    l = loc.lower()
    for k, v in (("north", "Malé North Harbour"), ("south", "Malé South Harbour"), ("sw", "Malé SW Harbour")):
        if k in l and "male" in l: return v
    return {"male harbour": "Malé Harbour", "hulhumale": "Hulhumalé", "k. thilafushi": "K. Thilafushi", "thilafushi": "K. Thilafushi"}.get(l, loc)
import math
MALE = (4.1755, 73.5093)
def km(a, b, c, d):
    p = math.pi / 180
    h = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))
def brg(a, b, c, d):
    p = math.pi / 180
    y = math.sin((d - b) * p) * math.cos(c * p)
    x = math.cos(a * p) * math.sin(c * p) - math.sin(a * p) * math.cos(c * p) * math.cos((d - b) * p)
    return (math.atan2(y, x) / p + 360) % 360
STALE_H = 12   # a position older than this is not trusted
MOVING_KN = 3  # faster than this = under way, not available

def place_code(loc):
    l = loc.lower()
    if "hulhumal" in l: return "hulhumale"
    if "thilafushi" in l: return "thilafushi"
    if "male" in l or "malé" in l:
        if "north" in l: return "north"
        if "south" in l or "sw" in l or "west" in l: return "sw"
        if "." not in loc.split()[0] or l.startswith("k.") or l.startswith("male"): return "male"
    return None

FIX = {"gulhi falhu":"K. Gulhifalhu","gulhifalhu":"K. Gulhifalhu"}
def tidy(loc):
    loc = " ".join(loc.split())
    if loc.lower() in FIX: return FIX[loc.lower()]
    if "." in loc.split()[0]:
        p, rest = loc.split(".", 1)
        p = PREFIX.get(p.strip().upper(), p.strip() + ".")
        return p + " " + rest.strip().title()
    return loc

req = urllib.request.Request("https://followme.mv/api/v6/public/", headers={"Authorization": "Bearer " + KEY, "User-Agent": "southcentral-logistics"})
try:
    raw = json.load(urllib.request.urlopen(req, timeout=60))
except urllib.error.HTTPError as e:
    body = e.read()[:500].decode("utf-8", "replace")
    print("FollowMe API error", e.code, e.reason, "| answer:", body)
    print("Boat Board left unchanged (last checked places kept).")
    sys.exit(1)

def vessels(o):
    if isinstance(o, list) and o and isinstance(o[0], dict) and "id" in o[0]: return o
    if isinstance(o, dict):
        for v in o.values():
            r = vessels(v)
            if r: return r
    return None
V = vessels(raw)
if isinstance(raw, dict): print("FollowMe account info:", {k: v for k, v in raw.items() if not isinstance(v, (list, dict))})
if V: print("FollowMe fields:", sorted(V[0].keys()))
if not V:
    print("Unexpected API answer:", str(raw)[:300]); sys.exit(1)

now_ms = int(time.time() * 1000)
def age_h(v):
    t = v.get("time")
    try:
        t = float(t); t = t / 1000 if t > 1e11 else t
        return (time.time() - t) / 3600
    except Exception:
        return 0

st = json.load(open("boats-status.json"))
byid = {int(v["id"]): v for v in V if str(v.get("id", "")).isdigit()}
seen = []
for vid, slug in OURS.items():
    if ONLY_HEADING and slug not in DUE: continue
    v = byid.get(vid)
    loc = (v or {}).get("location") or ""
    prev = st.get(slug) or {}
    HN = {"north": "Malé North Harbour", "sw": "Malé SW Harbour", "male": "Malé Harbour", "hulhumale": "Hulhumalé", "thilafushi": "K. Thilafushi"}
    if v and not loc.strip() and age_h(v) <= STALE_H and v.get("lat") and float(v.get("speed") or 0) > MOVING_KN:
        # under way between places: FollowMe gives no place name, only a position
        last = HN.get(prev.get("s")) or (prev.get("note", "").replace("near ", "") if prev.get("s") == "away" and not prev.get("note", "").startswith(("left", "under way")) else "")
        doc = {"s": "away", "note": ("left " + last if last else "under way") + f" · {round(float(v.get('speed') or 0) * 1.852)} km/h"}
    elif not v or not loc.strip() or age_h(v) > STALE_H:
        doc = {"s": "none", "note": ""}           # Position not identified
    else:
        code = place_code(loc)
        moving = float(v.get("speed") or 0) > MOVING_KN
        if code and not moving:
            doc = {"s": code, "note": ""}
        else:
            doc = {"s": "away", "note": ("near " if moving else "") + tidy(loc)}
    # direction: heading to Malé or going out (course if FollowMe gives it, else distance change since last check)
    if v and v.get("lat") and (v.get("lon") is not None or v.get("lng") is not None) and age_h(v) <= STALE_H:
        try:
            la, lo = float(v.get("lat")), float(v.get("lon") if v.get("lon") is not None else v.get("lng"))
            dm = km(la, lo, *MALE)
            doc.update({"lat": round(la, 5), "lon": round(lo, 5), "dm": round(dm, 1)})
            spd = float(v.get("speed") or 0)
            crs = next((v.get(k) for k in ("course", "cog", "heading", "hdg", "direction", "bearing") if v.get(k) not in (None, "")), None)
            d = ""
            if spd > MOVING_KN and dm > 3:
                if crs is not None:
                    try:
                        diff = abs((float(crs) - brg(la, lo, *MALE) + 180) % 360 - 180)
                        d = "to-male" if diff <= 45 else ("from-male" if diff >= 135 else "")
                    except Exception: d = ""
                if not d and prev.get("dm") is not None:
                    ch = dm - float(prev["dm"])
                    d = "to-male" if ch < -2 else ("from-male" if ch > 2 else prev.get("dir", ""))
            doc["dir"] = d
        except Exception:
            pass
    # last place the boat stopped at (for "heading to Malé from …")
    if doc["s"] != "away" and doc["s"] != "none":
        doc["lp"] = HN.get(doc["s"], doc["s"])
    elif doc["s"] == "away" and doc.get("note") and not doc["note"].startswith(("near ", "left", "under way")):
        doc["lp"] = doc["note"]
    else:
        pn = prev.get("note", "")
        doc["lp"] = prev.get("lp") or HN.get(prev.get("s"), "") or (pn if prev.get("s") == "away" and pn and not pn.startswith(("near ", "left", "under way")) else "")
    doc.update({"at": now_ms, "by": "FollowMe API"})
    st[slug] = doc
    seen.append(f"{slug}: {doc['s']} {doc['note']}")

maybe = []
for vid, v in byid.items():
    if vid in OURS: continue
    loc = v.get("location") or ""
    if not loc or not place_code(loc) or float(v.get("speed") or 0) > MOVING_KN or age_h(v) > STALE_H: continue
    nm = str(v.get("name", ""))
    hit = next((i for i in ISLANDS if i.lower() in nm.lower()), None)
    if hit:
        maybe.append({"id": vid, "n": nm, "p": PHONES.get(vid, ""), "where": male_name(loc), "isl": ATOLL.get(hit, hit), "sp": vid in SPEED})
if not ONLY_HEADING: st["_maybe"] = {"at": now_ms, "boats": maybe}

json.dump(st, open("boats-status.json", "w"), indent=1, ensure_ascii=False)
print("\n".join(seen)); print("may be used:", len(maybe))
