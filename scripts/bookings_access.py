#!/usr/bin/env python3
"""
Chalet Fortuna platform guests from the BOOKINGS sheet, as an access list (CSV on stdout).
Runs on Olivier's Mac:  python3 bookings_access.py "<path>/Margarita.xlsx"

This is the only source for Booking.com, whose emails carry no guest name or reservation number.
Read-only. Family stays are listed without login so that merge_access.py knows those nights are taken.
"""
import csv, datetime as dt, sys
import openpyxl

PLATFORMS = {"airbnb": "Airbnb", "airbnb luxe": "Airbnb", "vrbo": "VRBO", "homeaway": "VRBO", "abritel": "VRBO",
             "booking": "Booking", "booking.com": "Booking"}
HEAD = "login,password,access_from,access_until,arrival,departure,guest,platform,bookings_row,status".split(",")

ws = openpyxl.load_workbook(sys.argv[1], data_only=True, read_only=True)["BOOKINGS"]
rows = ws.iter_rows(min_row=1, max_row=5000, max_col=40, values_only=True)
head = [str(h or "").strip().upper() for h in next(rows)]
col = {n: head.index(n) for n in ("MAISON", "ARRIVE", "DEPART", "NAME", "RESA", "PLATFORM", "STATUS")}
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(HEAD)
for n, r in enumerate(rows, 2):
    g = lambda k: str(r[col[k]] if r[col[k]] is not None else "").strip()
    a, b = r[col["ARRIVE"]], r[col["DEPART"]]
    if g("MAISON").lower() != "fortuna" or not isinstance(a, dt.datetime) or not isinstance(b, dt.datetime):
        continue
    a, b, status = a.date(), b.date(), g("STATUS").lower()
    if b < dt.date.today() - dt.timedelta(days=2) or b <= a:
        continue
    cancelled = "cancel" in status or "annul" in (status + g("NAME").lower())
    if not cancelled and status not in ("booking", "special"):
        continue
    platform = PLATFORMS.get(g("PLATFORM").lower())
    if not platform:
        if not cancelled and "esnou" in g("NAME").lower():
            out.writerow(["", "", "", "", a, b, g("NAME"), "Family", n, "special"])
        continue
    code = g("RESA")[:-2] if g("RESA").endswith(".0") else g("RESA")
    out.writerow(["", code, a - dt.timedelta(days=30), b + dt.timedelta(days=1), a, b, g("NAME"), platform, n,
                  "cancelled" if cancelled else "scheduled"])
