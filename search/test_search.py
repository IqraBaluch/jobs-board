import unittest
from unittest import mock

import search as s

BASE = {"title": "Data Engineer", "company": "Acme", "location": "Remote", "link": "https://x.y/1", "source": "t",
        "text": "You bring 2+ years of experience with Python, SQL, Databricks and Azure."}


class Rules(unittest.TestCase):
    def job(self, **kw):
        return s.judge({**BASE, **kw})

    def test_years(self):
        self.assertEqual(s.years_asked("3-5 years of experience")[0], 3)
        self.assertEqual(s.years_asked("3 to 5 years experience")[1], "3 to 5")
        self.assertEqual(s.years_asked("We are 20 years old")[0], None)
        self.assertEqual(s.years_asked("experience: 2 years SQL, and 6+ years experience in data")[0], 6)

    def test_good_fit(self):
        self.assertEqual(self.job(location="Lahore, Pakistan")["fit"], "apply")

    def test_plain_remote_is_only_possible(self):
        self.assertEqual(self.job()["fit"], "maybe")

    def test_rejected(self):
        self.assertIsNone(self.job(title="Senior Data Engineer", location="Worldwide"))
        self.assertIsNone(self.job(title="Account Manager", location="Worldwide"))
        self.assertIsNone(self.job(location="Remote - United States"))
        self.assertIsNone(self.job(location="Worldwide", text="7+ years of experience in Python, SQL, Azure"))
        self.assertIsNone(self.job(location="Worldwide", posted="2020-01-01"))

    def test_visa(self):
        t = BASE["text"]
        self.assertIn("relocation", self.job(location="Berlin", text=t + " We offer visa sponsorship.")["pakistan"])
        self.assertIsNone(self.job(location="Berlin", text=t + " We do not offer visa sponsorship."))

    def test_same_job_same_id(self):
        self.assertEqual(s.key("Acme, Inc", "Data Engineer"), s.key("acme inc", "data  engineer"))

    def test_himalayas_and_funding(self):
        feed = {"jobs": [{"title": "Data Engineer", "companyName": "A", "description": "<p>Python &amp; SQL</p>",
                          "locationRestrictions": [], "timezoneRestrictions": [5], "applicationLink": "https://a.b",
                          "guid": "https://himalayas.app/x", "pubDate": 1798754129000, "expiryDate": None}]}
        with mock.patch.object(s, "get", return_value=s.json.dumps(feed).encode()), mock.patch.object(s.time, "sleep"):
            j = next(s.from_himalayas())
        self.assertEqual((j["location"], j["text"], j["posted"]), ("Remote, Worldwide", "Python & SQL", "2026-12-31"))
        self.assertEqual(j["hours"], "UTC+5")
        self.assertEqual(s.zones([-5, -4, -3.5, 0, 1]), "UTC-5 to UTC+1")
        self.assertEqual(s.zones(None), "")
        rss = b"""<rss><channel><item><title>AI startup Foo raises $12M to fix data</title><link>https://t.c/1</link>
          <pubDate>Tue, 29 Dec 2026 23:23:56 +0000</pubDate></item><item><title>Fintech VC Ribbit Capital raises $1.5B</title></item>
          </channel></rss>"""
        with mock.patch.object(s, "get", return_value=rss):
            found = list(s.from_feed("x"))
        self.assertEqual([(f["company"], f["amount"], f["raised"]) for f in found], [("Foo", "$12M", "2026-12-29")])


if __name__ == "__main__":
    unittest.main()
