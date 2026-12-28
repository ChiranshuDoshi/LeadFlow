"""Send synthetic leads through the live pipeline, then simulate CRM outcomes.

    python3 scripts/simulate_leads.py --count 300
"""
import argparse
import random
import uuid

from client import N8N, call

SOURCES = ["demo_request", "webinar", "referral", "content_download", "paid_search"]
REGIONS = ["northeast", "southeast", "central", "west"]
FIRST = ["Alex", "Priya", "Marcus", "Lena", "Omar", "Grace", "Victor", "Nina", "Theo", "Ines"]
LAST = ["Hale", "Shah", "Bennett", "Vogel", "Rahman", "Kim", "Ortiz", "Petrov", "Walsh", "Sato"]
WORDS = ["harbor", "summit", "cedar", "granite", "beacon", "meridian", "juniper", "atlas",
         "northwind", "bluestone", "ironwood", "lakeshore"]
SUFFIXES = ["wealth", "advisors", "capital", "partners", "trust"]
# Assumed close rates for the simulation; the dashboard shows these, not real results.
CLOSE_RATE = {"demo_request": 0.34, "referral": 0.30, "webinar": 0.16,
              "paid_search": 0.11, "content_download": 0.07}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    run = uuid.uuid4().hex[:6]
    sent = converted = 0
    for i in range(args.count):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        word, suffix = rng.choice(WORDS), rng.choice(SUFFIXES)
        source = rng.choice(SOURCES)
        domain = "gmail.com" if rng.random() < 0.08 else f"{word}{suffix}.example"
        email = f"{first}.{last}.{run}{i}@{domain}".lower()
        status, body = call("POST", f"{N8N}/webhook/lead", {
            "submission_id": f"sim-{run}-{i}", "email": email, "first_name": first,
            "last_name": last, "company": f"{word.title()} {suffix.title()}",
            "source": source, "region": rng.choice(REGIONS),
        })
        if status != 200:
            print("lead failed", status, body)
            continue
        sent += 1
        if rng.random() < CLOSE_RATE[source]:
            call("POST", f"{N8N}/webhook/hubspot-stage", {"email": email, "stage": "converted"})
            converted += 1
    print(f"handed off {sent}/{args.count}, converted {converted}")


if __name__ == "__main__":
    main()
