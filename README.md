# Chalet Fortuna — Website

**Live site → https://chaletfortuna.github.io/Fortuna/** — Chalet Fortuna, holiday apartment in Zermatt with Matterhorn view.

Modern trilingual (EN/FR/DE) website for Chalet Fortuna, Zermatt, with a reservation calendar synced from Airbnb & VRBO.

## Files

- `index.html` — the whole public site (3 languages, gallery, Matterport 3D tour, calendar)
- `guest.html` — the guest area: login + the welcome guide
- `fortuna_appliances.html` — appliance manuals (Google Drive links), linked from the guest guide
- `fortuna.css` — **shared design system**: colours, fonts, nav, buttons, footer used by all three pages. Change the look here, once. After editing it, bump the `?v=` date in the `<link rel="stylesheet">` line of each page so browsers reload it.
- `legal.html` — legal notice (Impressum) and privacy policy (EN/FR/DE), linked from every footer
- `favicon.svg` — browser-tab icon
- `sitemap.xml` — the list of pages (EN/FR/DE) to submit to Google Search Console
- `images/` — optimized photos (from the old site, 27 MB → 3 MB)
- `images/guide/` — photos used in the welcome guide
- `guide/` — the **encrypted** welcome guide and guest logins (generated, safe to publish)
- `guide-src/` — the readable guide and the guest list (**git-ignored — never commit**)
- `availability.json` — booked dates shown in the calendar
- `scripts/sync_ical.py` — fetches Airbnb/VRBO iCal feeds and rewrites `availability.json`
- `scripts/build_guide.py` — encrypts the welcome guide and the guest logins
- `.github/workflows/sync-calendar.yml` — runs the calendar script daily and commits the result

## Guest area (welcome pack behind a login)

Guests open `guest.html` and sign in with **their family name** and **their reservation
number**. The guide itself is never served in readable form: it is encrypted with
AES-256-GCM, and each guest's name + reservation number derives (PBKDF2, 300 000
iterations) the key that unwraps the decryption key. A visitor without a valid pair only
ever downloads ciphertext. The name is matched loosely (case, accents, spaces and hyphens
are ignored), the reservation number ignores case and spaces.

### Who can log in: the access file on Google Drive

The guest list is **FORTUNA GUEST ACCESS.csv** in the "Fortuna website" folder of the
chalet.fortuna.zermatt@gmail.com Google Drive (never in this repo):

```
login,password,access_from,access_until,arrival,departure,guest,platform,bookings_row,status
smith,HMABC12345,2026-11-12,2026-12-20,2026-12-12,2026-12-19,John Smith,Airbnb,,scheduled
```

Only guests whose `access_from`–`access_until` window includes today (Zermatt date) are
written to `guide/guests.json`; a `status` containing "cancel" is always left out. A
Claude scheduled task ("Fortuna guest access – daily") reads the Drive file every night
and rebuilds and pushes `guide/guests.json`, so access opens and closes automatically.

To rebuild by hand (content key: "FORTUNA GUIDE KEY - PRIVATE.txt" in the same Drive folder):

```bash
pip install cryptography
python3 scripts/build_guide.py --guests "FORTUNA GUEST ACCESS.csv" --key content.key
python3 scripts/build_guide.py --check "Smith" HMABC12345      # test a login
git add guide/guests.json && git commit -m "Update guest access" && git push
```

### Edit the guide

Edit `guide-src/content.html` (each `<section data-title="…">` becomes a chapter in the
sidebar), then run `build_guide.py --guests … --content` and commit `guide/`. The readable
guide can always be recovered by decrypting `guide/content.enc.json` with the content key.

### Important

`guide-src/` (readable guide, access list, content key) is in `.gitignore` and must
**never** be pushed to GitHub. Changing the content key means
re-encrypting the guide and rebuilding the logins.

The access file also holds a permanent test login (see the file; never write it here: this repository is public).

## Publish on GitHub Pages

1. In the `ChaletFortuna/Fortuna` repo, delete the old files and upload everything in this folder (keep the folder structure, including `.github/`).
2. Go to **Settings → Pages → Source: Deploy from a branch → main → / (root)** → Save.
3. Your site will be live at `https://chaletfortuna.github.io/Fortuna/`.

## Calendar sync (already configured)

The Airbnb, VRBO and Booking.com iCal feeds are already set in `scripts/sync_ical.py`. After uploading to GitHub, go to the **Actions** tab → "Sync reservation calendar" → **Run workflow** once. It then runs automatically every day at 05:00 UTC and updates `availability.json`. You can also edit `availability.json` by hand at any time.

## Get found on Google ("fortuna zermatt")

The home page carries everything Google needs: the name "Chalet Fortuna Zermatt" in the title, the
main heading and the description; structured data (`VacationRental`); one address per language
(`/`, `/?lang=fr`, `/?lang=de`) declared with `hreflang`; and `sitemap.xml`. What is left can only be
done by the owner of the site:

1. **Google Search Console** — https://search.google.com/search-console → *Add property* →
   *URL prefix* → `https://chaletfortuna.github.io/Fortuna/`. Choose the **HTML tag** method, copy
   the `<meta name="google-site-verification" …>` line, paste it in `index.html` over the commented
   placeholder in the `<head>`, upload, then click *Verify*.
2. In Search Console: **Sitemaps** → add `sitemap.xml`; then **URL inspection** → paste the home
   page address → **Request indexing**. Indexing usually takes a few days to two weeks.
3. **Links to the site** (this is what makes it rank): the repository "About" box on GitHub
   (⚙ → Website), the old funvibes.com/fortuna pages (link or redirect to the new site), the
   Zermatt Tourism listing (ask them to add the website), and the "website" field of the VRBO /
   Booking.com owner profiles where one exists.
4. Same steps on **Bing Webmaster Tools** (it can import from Search Console in one click).

Note: `robots.txt` is not used — on a GitHub *project* site it would live under `/Fortuna/`, where
search engines do not look for it. `guest.html` and `fortuna_appliances.html` are kept out of Google
with a `noindex` tag instead.
