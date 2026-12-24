"""Step 1: find professors whose recent papers match your research interests."""
import csv
import os

import requests

# ---- Change these if you like ----
COUNTRIES = "us|ca"      # USA and Canada
SINCE = "2023-01-01"
TOPICS = [
    "assembly line balancing",
    "production scheduling optimization",
    "manufacturing system simulation",
    "supply chain optimization",
    "apparel production planning",
]
PAGES_PER_TOPIC = 10     # 100 papers per page

key = os.environ["OPENALEX_KEY"]
wanted = set(COUNTRIES.upper().split("|"))
people = {}

for topic in TOPICS:
    for page in range(1, PAGES_PER_TOPIC + 1):
        r = requests.get("https://api.openalex.org/works", timeout=60, params={
            "filter": f"title_and_abstract.search:{topic},"
                      f"from_publication_date:{SINCE},"
                      f"authorships.countries:{COUNTRIES}",
            "per_page": 100, "page": page, "api_key": key,
        })
        if r.status_code != 200:
            print("Error", r.status_code, r.text[:300])
            break
        for work in r.json()["results"]:
            authors = work.get("authorships") or []
            if not authors:
                continue
            # In engineering the last author is often the supervisor (not always)
            a = authors[-1]
            unis = [i for i in a.get("institutions", [])
                    if i.get("type") == "education" and i.get("country_code") in wanted]
            if not unis or not a["author"].get("id"):
                continue
            p = people.setdefault(a["author"]["id"], {
                "name": a["author"]["display_name"],
                "university": unis[0]["display_name"],
                "country": unis[0]["country_code"],
                "topics": set(), "papers": {},
            })
            p["topics"].add(topic)
            p["papers"][work["id"]] = (work.get("publication_year"),
                                       work.get("title") or "",
                                       work.get("doi") or work["id"])
    print("Searched:", topic)

ranked = sorted(people.items(),
                key=lambda kv: (len(kv[1]["topics"]), len(kv[1]["papers"])),
                reverse=True)[:3000]

with open("professors.csv", "w", newline="", encoding="utf-8-sig") as f:
    out = csv.writer(f)
    out.writerow(["name", "university", "country", "matched_topics", "matching_papers",
                  "recent_papers", "openalex_profile", "email", "verified", "status"])
    for author_id, p in ranked:
        recent = sorted(p["papers"].values(), key=lambda x: x[0] or 0, reverse=True)[:3]
        out.writerow([p["name"], p["university"], p["country"],
                      "; ".join(sorted(p["topics"])), len(p["papers"]),
                      " | ".join(f"{t} ({y}) {link}" for y, t, link in recent),
                      author_id, "", "", ""])

print(f"Saved {len(ranked)} people to professors.csv")

# Universities where your research topics are active
unis = {}
for p in people.values():
    u = unis.setdefault((p["university"], p["country"]), {"people": 0, "topics": set()})
    u["people"] += 1
    u["topics"] |= p["topics"]

with open("universities.csv", "w", newline="", encoding="utf-8-sig") as f:
    out = csv.writer(f)
    out.writerow(["university", "country", "topics_matched", "researchers", "program",
                  "min_ielts", "accepts_one_skill_retake", "funding", "deadline", "source_link"])
    for (name, country), u in sorted(unis.items(), reverse=True,
                                     key=lambda kv: (len(kv[1]["topics"]), kv[1]["people"])):
        out.writerow([name, country, len(u["topics"]), u["people"], "", "", "", "", "", ""])

print(f"Saved {len(unis)} universities to universities.csv")
