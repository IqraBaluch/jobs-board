"""Daily job search: collect from public feeds, filter, score, and save to Supabase.

Needs only the Python standard library.
  python search/search.py --dry-run   prints what it would add and saves nothing
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

CFG = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))
for name in ("job_message", "startup_message"):  # personal wording comes from a secret, not from the public code
    CFG[name] = os.environ.get(name.upper(), "").strip() or CFG[name]
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.date().isoformat()
PAKISTAN = re.compile(r"pakistan|karachi|lahore|islamabad|rawalpindi", re.I)
WORLDWIDE = re.compile(r"worldwide|anywhere|global\b", re.I)
SPONSOR = re.compile(r"(visa|relocation) (sponsorship|support|assistance|package)|sponsor(s|ing)? (your |a |work )?visa", re.I)
NO_SPONSOR = re.compile(
    r"(no|not|unable to|cannot|can't|without|don't|doesn't)\W+(?:\w+\W+){0,5}?(sponsor|visa|relocation)", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|\u2013|to)\s*(\d{1,2})\s*\+?\s*)?(?:years?|yrs?)", re.I)


# ---------- reading ----------

def get(url, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": "personal-jobs-board/1.0", "Accept": "*/*"})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", 0)
            if n == tries - 1 or (code and code != 429 and code < 500):
                raise
            time.sleep(5 * (n + 1))


def text_of(markup):
    plain = re.sub(r"<[^>]+>", " ", html.unescape(markup or ""))
    return re.sub(r"\s+", " ", html.unescape(plain)).strip()


def day(ms):
    """Feeds give Unix time in milliseconds or seconds."""
    if not ms:
        return ""
    ms = float(ms)
    return dt.datetime.fromtimestamp(ms / 1000 if ms > 1e11 else ms, dt.timezone.utc).date().isoformat()


def zones(values):
    """Time zones come as numbers (5, -3.5) or as text ('UTC+5')."""
    out = [f"UTC{v:+g}" if isinstance(v, (int, float)) else str(v) for v in values or []]
    if len(out) >= 24:
        return "Any time zone"
    return f"{out[0]} to {out[-1]}" if len(out) > 4 else ", ".join(out)


def from_himalayas():
    """Remote jobs that accept people in Pakistan. Terms: keep the apply link and credit the source."""
    for q in CFG["searches"]:
        for page in (1, 2, 3):
            args = urllib.parse.urlencode({"q": q, "country": "PK", "ai_training": "hide", "sort": "relevant", "page": page})
            jobs = json.loads(get("https://himalayas.app/jobs/api/search?" + args)).get("jobs", [])
            for j in jobs:
                places = [p["name"] if isinstance(p, dict) else str(p) for p in j.get("locationRestrictions") or []]
                yield {
                    "title": j["title"], "company": j["companyName"], "text": text_of(j.get("description")),
                    "location": "Remote, " + (", ".join(places[:4]) if places else "Worldwide"),
                    "pakistan": "Yes, Pakistan is listed" if places else "Yes, listed worldwide",
                    "hours": zones(j.get("timezoneRestrictions")),
                    "link": j.get("applicationLink") or j["guid"], "source": "Himalayas",
                    "source_link": j["guid"] if str(j["guid"]).startswith("https://") else j.get("applicationLink", ""),
                    "posted": day(j.get("pubDate")), "expires": day(j.get("expiryDate")),
                }
            if not jobs:
                break
            time.sleep(1.5)


def from_greenhouse(board):
    for j in json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true")).get("jobs", []):
        yield {
            "title": j["title"], "company": j.get("company_name") or board, "text": text_of(j.get("content")),
            "location": (j.get("location") or {}).get("name") or "", "link": j["absolute_url"],
            "source": "Company site", "posted": (j.get("first_published") or "")[:10],
        }


def from_arbeitnow():
    """Jobs in Europe. Only kept when the post offers a visa or relocation."""
    for j in json.loads(get("https://www.arbeitnow.com/api/job-board-api")).get("data", []):
        yield {
            "title": j["title"], "company": j["company_name"], "text": text_of(j.get("description")),
            "location": j.get("location") or "", "link": j["url"], "source": "Arbeitnow",
            "source_link": j["url"], "posted": day(j.get("created_at")),
        }


# ---------- judging ----------

def years_asked(text):
    """The highest minimum the post asks for, e.g. '3 to 5 years of experience' gives (3, '3 to 5')."""
    found = []
    for m in YEARS.finditer(text):
        around = text[max(0, m.start() - 50):m.end() + 60].lower()
        low = int(m[1])
        if "experience" in around and low <= 15:
            found.append((low, f"{m[1]} to {m[2]}" if m[2] else f"{m[1]}+"))
    return max(found) if found else (None, "Not stated")


def open_to_pakistan(job):
    if job.get("pakistan"):
        return job["pakistan"], True
    if PAKISTAN.search(job["location"]):
        return "Yes, Pakistan is listed", True
    if WORLDWIDE.search(job["location"]):
        return "Yes, listed worldwide", True
    if SPONSOR.search(job["text"]) and not NO_SPONSOR.search(job["text"]):
        return "By relocation: the post mentions visa or relocation help", False
    if job["location"].strip().lower() in ("remote", "fully remote", "remote job"):
        return "Unclear, ask first", False
    return None, False


def judge(job):
    """Return a finished row, or None when the job does not fit."""
    title = job["title"]
    if not re.search(CFG["title_must_match"], title, re.I) or re.search(CFG["title_must_not_match"], title, re.I):
        return None
    oldest = (NOW.date() - dt.timedelta(days=CFG["max_age_days"])).isoformat()
    # A company's own page only lists open jobs, so age does not matter there.
    if job["source"] != "Company site" and job.get("posted") and job["posted"] < oldest:
        return None
    if job.get("expires") and job["expires"] < TODAY:
        return None
    pakistan, sure = open_to_pakistan(job)
    low, asked = years_asked(job["text"])
    if not pakistan or (low is not None and low > CFG["max_years"]):
        return None
    body = (title + " " + job["text"]).lower()
    skills = [s for s in CFG["skills"] if re.search(r"\b" + re.escape(s) + r"\b", body)]
    if len(skills) < 2:
        return None
    good = sure and low is not None and low <= CFG["good_fit_max_years"] and len(skills) >= 3
    row = {k: job.get(k, "") for k in ("title", "company", "location", "hours", "link", "source", "source_link", "expires")}
    row.update(
        id=key(job["company"], title), status="new", fit="apply" if good else "maybe", years=asked,
        pakistan=pakistan, added=TODAY, applied="",
        why="Mentions " + ", ".join(skills[:6]) + ". Scored by rules, so read the post before applying.",
        notes="Posted " + job["posted"] + "." if job.get("posted") else "",
        message=CFG["job_message"].format(title=title, company=job["company"], portfolio=CFG["portfolio"]),
    )
    return row


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def firm(s):
    """'RevenueBase Inc' and 'RevenueBase' are the same company."""
    return re.sub(r"( (inc|llc|ltd|limited|gmbh|corp|corporation|plc|pvt|co))+$", "", norm(s))


def key(*parts):
    return "a" + hashlib.sha1("|".join(map(norm, parts)).encode()).hexdigest()[:16]


# ---------- funded startups ----------

RAISED = re.compile(
    r"^(?P<who>.+?)\s+(?:raises|secures|lands|nabs|bags|closes|snags|grabs)\s+(?P<amount>\$[\d.,]+\s?(?:[MBK]\b|million|billion))", re.I)
NOT_A_STARTUP = re.compile(r"\b(vc|ventures|capital|partners|investors?|funds?)\b", re.I)


def from_feed(url):
    for item in ET.fromstring(get(url)).iter("item"):
        headline = (item.findtext("title") or "").strip()
        m = RAISED.search(headline)
        if not m or NOT_A_STARTUP.search(m["who"]):
            continue
        who = re.split(r"\b(?:startup|company|maker|platform|firm|app)\s+", m["who"], flags=re.I)[-1].strip(" ,'\u2019\u2018")
        link = item.findtext("link") or ""
        try:
            raised = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            raised = TODAY
        yield {
            "id": key("startup", who), "company": who, "status": "new", "hiring": "watch", "amount": m["amount"],
            "raised": raised, "pakistan": "Unclear", "proof": link if link.startswith("https://") else "",
            "what": headline + ". Found by headline only: check its careers page for a data role.",
            "message": CFG["startup_message"].format(company=who, portfolio=CFG["portfolio"]),
            "source": "Funding news", "added": TODAY,
        }


# ---------- saving ----------

class Store:
    def __init__(self):
        self.url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
        self.key = os.environ["SUPABASE_SECRET_KEY"]

    def call(self, method, path, body=None, prefer="return=minimal"):
        headers = {"apikey": self.key, "Content-Type": "application/json", "Prefer": prefer}
        if self.key.startswith("eyJ"):  # the older service_role key
            headers["Authorization"] = "Bearer " + self.key
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Supabase answered {e.code}: {e.read().decode(errors='replace')[:300]}") from None
        return json.loads(raw) if raw else None

    def all(self, table, cols):
        rows, step = [], 1000
        while True:
            part = self.call("GET", f"{table}?select={cols}&order=id&limit={step}&offset={len(rows)}")
            rows += part
            if len(part) < step:
                return rows

    def add(self, table, rows):
        if rows:
            self.call("POST", table + "?on_conflict=id", rows, "resolution=ignore-duplicates,return=minimal")
            self.call("POST", "seen?on_conflict=id", [{"id": r["id"]} for r in rows],
                      "resolution=ignore-duplicates,return=minimal")


def collect():
    jobs, startups, problems, worked = {}, {}, [], 0
    sources = [("Himalayas", from_himalayas), ("Arbeitnow", from_arbeitnow)]
    sources += [("Greenhouse " + b, lambda b=b: from_greenhouse(b)) for b in CFG["greenhouse_boards"]]
    for name, read in sources:
        try:
            seen = kept = 0
            for job in read():
                seen += 1
                row = judge(job)
                if row and row["id"] not in jobs:
                    jobs[row["id"]] = row
                    kept += 1
            worked += 1
            print(f"{name}: read {seen}, kept {kept}")
        except Exception as e:  # one broken feed must not stop the others
            problems.append(name)
            print(f"{name}: FAILED ({type(e).__name__}: {e})")
    for url in CFG["funding_feeds"]:
        try:
            startups.update({s["id"]: s for s in from_feed(url)})
        except Exception as e:
            problems.append("Funding news")
            print(f"Funding news: FAILED ({type(e).__name__}: {e})")
    return list(jobs.values()), list(startups.values()), problems, worked


def main():
    dry = "--dry-run" in sys.argv
    jobs, startups, problems, worked = collect()
    if dry:
        for j in sorted(jobs, key=lambda j: j["fit"]):
            print(f"[{j['fit']}] {j['title']} | {j['company']} | {j['location']} | {j['years']} | {j['pakistan']}")
        for s in startups:
            print(f"[startup] {s['company']} {s['amount']}")
        return 0 if worked else 1

    store = Store()
    seen = {r["id"] for r in store.all("seen", "id")}
    have = store.all("jobs", "id,title,company,link,status,expires")
    names = {(firm(r["company"]), norm(r["title"])) for r in have}
    links = {r["link"] for r in have if r["link"]}
    jobs = [j for j in jobs if j["id"] not in seen and j["link"] not in links
            and (firm(j["company"]), norm(j["title"])) not in names]
    known = {firm(r["company"]) for r in store.all("startups", "id,company")}
    startups = [s for s in startups if s["id"] not in seen and firm(s["company"]) not in known]
    store.add("jobs", jobs)
    store.add("startups", startups)
    for r in have:  # unreviewed jobs leave the list once the post has expired
        if r["status"] == "new" and r["expires"] and r["expires"] < TODAY:
            store.call("PATCH", "jobs?id=eq." + urllib.parse.quote(r["id"], safe=""), {"status": "closed"})
    added = len(jobs) + len(startups)
    store.call("POST", "runs", {"status": "ok" if worked else "failed", "added": added,
                                "note": "Could not read: " + ", ".join(problems) if problems else ""})
    print(f"Added {len(jobs)} jobs and {len(startups)} startups.")
    return 0 if worked else 1


if __name__ == "__main__":
    sys.exit(main())
