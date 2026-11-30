# Advocate Readiness Score

A simple, transparent model that decides which customers are ready for an advocacy invitation, using data your customer success team already has.

Think of it like a traffic light for advocacy asks:

- 🟢 **Invite now**: healthy, engaged, and recently happy. Ask them this week.
- 🟡 **Nurture**: in good standing but not engaged enough yet. Warm them up first.
- 🔴 **Hold**: something is wrong (low health, a serious open ticket, an unhappy CSM). Don't ask.

> All accounts in this repo are invented.

## The problem it solves

In a lot of companies, every advocacy ask waits on a CSM to say "yes, this customer is fine to contact." CSMs are busy, so asks stall and advocacy programs grow slowly.

This model lets the data do the first check. CSMs still get a say on edge cases, but they no longer have to approve every single invitation.

## How it works

```mermaid
flowchart LR
    D[Account data] --> G{Any red flags?}
    G -- yes --> H[🔴 Hold<br/>with the reason]
    G -- no --> S[Readiness score 0-100]
    S -- 70+ --> I[🟢 Invite now<br/>+ suggested first ask]
    S -- 30 to 69 --> N[🟡 Nurture<br/>+ suggested next step]
    S -- under 30 --> H
```

### Red flags (automatic Hold)

| Flag | Default |
|---|---|
| Health score below 50 | on |
| Any open high-priority support ticket | on |
| CSM sentiment is negative | on |
| Renewal coming up soon | **off** (see below) |

**About the renewal rule:** some teams avoid advocacy asks close to renewal, and others see a happy customer near renewal as the perfect time to ask. That's a policy decision for each team, so it's off by default. Turn it on with `--renewal-hold 60` (or any number of days).

### Readiness score

| Signal | Points |
|---|---|
| Health score | up to 40 (scaled from the 0 to 100 health score) |
| Webinars attended, last 90 days | 5 each, up to 15 |
| Events attended, last 90 days | 5 each, up to 10 |
| Community posts, last 90 days | 1 each, up to 5 |
| Latest survey score | 15 for 9 or 10, 8 for 7 or 8 |
| Usage trend | 10 if rising, 5 if flat |
| CSM sentiment is positive | 5 |
| Open support tickets (any priority) | minus 2 each, down to minus 10 |

Every number lives in `config.json`, so a team can tune it without touching the code.

### Suggested first ask

The model also suggests what to ask for, based on what the customer is already doing:

| If the customer... | Suggest |
|---|---|
| Just gave a 9 or 10 on a survey | A review |
| Attends a lot of webinars and events | A speaking or panel slot |
| Posts in the community | A community spotlight or peer mentor role |
| Has rising usage and very high health | A case study interview |
| Is in Nurture with no recent engagement | A warm-up: invite them to a webinar or the community |
| Anything else | A reference call or product feedback group |

Matching the ask to the behavior makes a yes far more likely.

## Try it

You need Python 3.8 or newer. Nothing to install.

```bash
python score.py
```

Sample output:

```
INVITE NOW (5)
   91  Northwind Health Partners       -> Review (they just told you they're happy)
   81  Granite Bank                    -> Speaker or panel slot (they already show up)
...
NURTURE (10)
   38  Cedar Point Logistics           -> Warm up first: invite to a webinar or the community
...
HOLD (3)
   20  Brightwell Clinics              1 open high-priority ticket(s)
```

The full results, including a points breakdown for every account, go to `output/readiness.csv`. That breakdown matters: anyone can see exactly why a customer landed where they did.

Other commands:

```bash
python score.py --renewal-hold 60                  # turn on the renewal rule
python score.py --accounts my_export.csv           # use your own data
python -m unittest discover -s tests               # run the tests
```

## Using your own data

Export accounts from your customer success platform with the same columns as `data/accounts.csv`. Leave `survey_score` blank if a customer hasn't answered a survey. Accounts marked `advocate_status = active` are skipped because they're already in the program.

## Where this came from

At my last company, I mapped customer success health scores, webinar attendance, and open support tickets into our advocacy platform, so advocate invitations could go out without waiting on a CSM to approve each one. The program reached 170+ referenceable customers in its first 90 days and grew to 400+ advocates.

This repo is a portfolio version of that idea, rebuilt from scratch with invented data so anyone can read and adapt it.

## License

MIT
