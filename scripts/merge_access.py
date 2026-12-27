#!/usr/bin/env python3
"""
Merge every list of Chalet Fortuna platform guests into one, and raise the alarm for booked nights without a login.

  python3 scripts/merge_access.py --lists DRIVE.csv GMAIL.csv BOOKINGS.csv --direct DIRECT.csv --out MERGED.csv

- Same reservation number in several lists = one stay. The widest dates win, so access is never too short.
- Access always opens 30 days before arrival and closes 1 day after departure.
- "cancelled" in any list closes the stay.
- Login: the one given in a list, else the family name; compound names also work with the last word only.
- Prints WARN lines: booked nights in the next 30 days (availability.json) that no known stay covers,
  and stays that have no reservation number yet.
"""
import argparse, csv, datetime as dt, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
from build_guide import norm_name, norm_resno, zermatt_today

HEAD = "login,password,access_from,access_until,arrival,departure,guest,platform,bookings_row,status".split(",")
DAY = dt.timedelta(days=1)


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def date(s):
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def logins(name):
    words = re.sub(r"\(.*?\)", "", name).split()
    out = {" ".join(words[1:]) or name, words[-1]} if words else set()
    for w in list(out):
        out.add(w.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})))
    return {norm_name(w): w.lower() for w in out if norm_name(w)}


ap = argparse.ArgumentParser()
ap.add_argument("--lists", nargs="+", required=True)
ap.add_argument("--direct")
ap.add_argument("--out", required=True)
ap.add_argument("--availability", default=str(Path(__file__).resolve().parent.parent / "availability.json"))
ap.add_argument("--today")
a = ap.parse_args()
today = date(a.today) if a.today else zermatt_today()

stays, fixed, taken, nocode = {}, [], [], []
for path in a.lists:
    for r in read(path):
        arr, dep, code = date(r.get("arrival", "")), date(r.get("departure", "")), norm_resno(r.get("password", ""))
        if not (arr and dep):
            if r.get("login") and code:
                fixed.append(r)                       # permanent test login
            continue
        if r.get("platform") == "Family":
            taken.append((arr, dep)); continue
        if not code:
            nocode.append(r); continue
        s = stays.setdefault(code, dict(names={}, arr=arr, dep=dep, guest=r["guest"], platform=r["platform"], cancelled=False,
                                        code=r["password"], src=[]))
        s["arr"], s["dep"] = min(s["arr"], arr), max(s["dep"], dep)
        s["cancelled"] |= "cancel" in r.get("status", "").lower()
        s["src"].append(Path(path).stem)
        s["names"].update(logins(r["guest"]) if r.get("guest") else {})
        if r.get("login"):
            s["names"][norm_name(r["login"])] = r["login"]

with open(a.out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(HEAD)
    for r in fixed:
        w.writerow([r.get(h, "") for h in HEAD])
    for s in sorted(stays.values(), key=lambda s: s["arr"]):
        for login in s["names"].values():
            w.writerow([login, s["code"], s["arr"] - 30 * DAY, s["dep"] + DAY, s["arr"], s["dep"], s["guest"], s["platform"],
                        "", "cancelled" if s["cancelled"] else "scheduled"])
        if s["dep"] >= today:
            print(f"{'CANCELLED' if s['cancelled'] else 'ok':<10}{s['arr']} -> {s['dep']}  {s['guest']} "
                  f"({s['platform']}; in {', '.join(s['src'])})")

live = [s for s in stays.values() if not s["cancelled"]]
for r in nocode:
    if date(r["departure"]) >= today and "cancel" not in r["status"] and not any(
            s["arr"] == date(r["arrival"]) or logins(s["guest"]).keys() & logins(r["guest"]).keys() for s in live):
        print(f"WARN no reservation number: {r['guest']} ({r['platform']}) {r['arrival']} -> {r['departure']}")
taken += [(s["arr"], s["dep"]) for s in live]
if a.direct:
    taken += [(date(r["arrival"]), date(r["departure"])) for r in read(a.direct) if date(r.get("arrival", ""))]
booked = [(date(b["start"]), date(b["end"])) for b in json.loads(Path(a.availability).read_text())["booked"]]
gap = [d for d in (today + i * DAY for i in range(31))
       if any(x <= d < y for x, y in booked) and not any(x <= d < y for x, y in taken)]
while gap:
    n = 1
    while n < len(gap) and gap[n] == gap[0] + n * DAY:
        n += 1
    print(f"WARN booked but no login: nights {gap[0]} -> {gap[n-1] + DAY}")
    gap = gap[n:]
