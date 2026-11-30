#!/usr/bin/env python3
"""
Advocate Readiness Score

Decides which customers are ready for an advocacy invitation, using data
customer success teams already have: health score, engagement, support
tickets, survey answers, and CSM sentiment.

Each account gets:
  - a tier: Invite now / Nurture / Hold
  - a 0-100 readiness score with a points breakdown
  - a suggested first ask that fits its signals

Usage:
  python score.py
  python score.py --accounts data/accounts.csv --out output/readiness.csv
  python score.py --renewal-hold 60      # optional: hold accounts renewing within 60 days

Standard library only. No installs needed.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent

INVITE, NURTURE, HOLD = "Invite now", "Nurture", "Hold"


def load_config(path=HERE / "config.json"):
    with open(path) as f:
        return json.load(f)


def to_int(value, default=None):
    value = (value or "").strip()
    return int(value) if value else default


def load_accounts(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            for key in (
                "health_score", "open_tickets_high", "open_tickets_total", "webinars_90d",
                "events_90d", "community_posts_90d", "days_to_renewal",
            ):
                r[key] = to_int(r[key], 0)
            r["survey_score"] = to_int(r["survey_score"])
            r["usage_trend"] = r["usage_trend"].strip().lower()
            r["csm_sentiment"] = r["csm_sentiment"].strip().lower()
            r["advocate_status"] = r["advocate_status"].strip().lower()
            rows.append(r)
    return rows


def gate_reasons(acct, gates):
    """Hard stops. Any reason here puts the account on Hold, whatever its score."""
    reasons = []
    if acct["health_score"] < gates["min_health"]:
        reasons.append(f"health {acct['health_score']} is below {gates['min_health']}")
    if gates["block_open_high_priority_tickets"] and acct["open_tickets_high"] > 0:
        reasons.append(f"{acct['open_tickets_high']} open high-priority ticket(s)")
    if gates["block_negative_csm_sentiment"] and acct["csm_sentiment"] == "negative":
        reasons.append("CSM sentiment is negative")
    hold_days = gates.get("renewal_hold_days")
    if hold_days is not None and acct["days_to_renewal"] <= hold_days:
        reasons.append(f"renewal in {acct['days_to_renewal']} days")
    return reasons


def readiness(acct, pts):
    """Return (score 0-100, breakdown dict)."""
    b = {}
    b["health"] = round(pts["health_max"] * acct["health_score"] / 100)
    b["webinars"] = min(acct["webinars_90d"] * pts["webinar_each"], pts["webinar_cap"])
    b["events"] = min(acct["events_90d"] * pts["event_each"], pts["event_cap"])
    b["community"] = min(acct["community_posts_90d"] * pts["community_post_each"], pts["community_cap"])

    s = acct["survey_score"]
    if s is None:
        b["survey"] = 0
    elif s >= 9:
        b["survey"] = pts["survey_promoter"]
    elif s >= 7:
        b["survey"] = pts["survey_passive"]
    else:
        b["survey"] = 0

    b["usage"] = {"up": pts["usage_up"], "flat": pts["usage_flat"]}.get(acct["usage_trend"], 0)
    b["csm"] = pts["csm_positive"] if acct["csm_sentiment"] == "positive" else 0
    b["tickets"] = max(acct["open_tickets_total"] * pts["open_ticket_penalty_each"], pts["open_ticket_penalty_cap"])

    total = max(0, min(100, sum(b.values())))
    return total, b


def suggested_ask(acct, tier=INVITE):
    """Match the first ask to the signals the customer is already showing."""
    quiet = acct["webinars_90d"] + acct["events_90d"] + acct["community_posts_90d"] == 0
    if tier == NURTURE and quiet:
        return "Warm up first: invite to a webinar or the community"
    if acct["survey_score"] is not None and acct["survey_score"] >= 9:
        return "Review (they just told you they're happy)"
    if acct["webinars_90d"] + acct["events_90d"] >= 3:
        return "Speaker or panel slot (they already show up)"
    if acct["community_posts_90d"] >= 3:
        return "Community spotlight or peer mentor"
    if acct["usage_trend"] == "up" and acct["health_score"] >= 85:
        return "Case study interview"
    return "Reference call or product feedback group"


def tier_for(score, gated, tiers):
    if gated:
        return HOLD
    if score >= tiers["invite_now"]:
        return INVITE
    if score >= tiers["nurture"]:
        return NURTURE
    return HOLD


def evaluate(accounts, config):
    results = []
    for a in accounts:
        if a["advocate_status"] == "active":
            continue  # already in the program
        gated = gate_reasons(a, config["gates"])
        score, breakdown = readiness(a, config["points"])
        tier = tier_for(score, gated, config["tiers"])
        results.append({
            "account_id": a["account_id"],
            "account_name": a["account_name"],
            "segment": a["segment"],
            "score": score,
            "tier": tier,
            "suggested_ask": suggested_ask(a, tier) if tier != HOLD else "",
            "hold_reasons": "; ".join(gated),
            "breakdown": breakdown,
        })
    order = {INVITE: 0, NURTURE: 1, HOLD: 2}
    results.sort(key=lambda r: (order[r["tier"]], -r["score"]))
    return results


def write_csv(results, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["account_id", "account_name", "segment", "tier", "score", "suggested_ask", "hold_reasons", "breakdown"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in results:
            row = dict(r)
            row["breakdown"] = " | ".join(f"{k} {v:+d}" for k, v in r["breakdown"].items())
            w.writerow(row)


def print_summary(results):
    for tier in (INVITE, NURTURE, HOLD):
        group = [r for r in results if r["tier"] == tier]
        print(f"\n{tier.upper()} ({len(group)})")
        for r in group:
            line = f"  {r['score']:>3}  {r['account_name']:<30}"
            if tier == HOLD and r["hold_reasons"]:
                line += f"  {r['hold_reasons']}"
            elif tier == HOLD:
                line += "  score below nurture threshold"
            else:
                line += f"  -> {r['suggested_ask']}"
            print(line)
    print()


def main(argv=None):
    p = argparse.ArgumentParser(description="Score accounts for advocacy readiness.")
    p.add_argument("--accounts", default=str(HERE / "data" / "accounts.csv"))
    p.add_argument("--config", default=str(HERE / "config.json"))
    p.add_argument("--out", default=str(HERE / "output" / "readiness.csv"))
    p.add_argument("--renewal-hold", type=int, help="Hold accounts renewing within N days")
    args = p.parse_args(argv)

    config = load_config(args.config)
    if args.renewal_hold is not None:
        config["gates"]["renewal_hold_days"] = args.renewal_hold

    results = evaluate(load_accounts(args.accounts), config)
    print_summary(results)
    write_csv(results, Path(args.out))
    print(f"Full results written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
