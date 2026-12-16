# UC Sponsor Ranker

Which ulcerative colitis (UC) Phase 2 trial sponsors should a clinical trial design company talk to first?

This pipeline pulls every UC Phase 2 trial from the ClinicalTrials.gov API, turns them into one profile per sponsor, and ranks sponsors with a short reason for each.

📄 **Result:** [`output/top_sponsors.md`](output/top_sponsors.md) (data pulled 16 December 2026)

---

## The idea

Counting trials per sponsor puts big pharma on top. But big pharma has large in-house statistics teams and slow buying cycles, so it is not the best first customer.

So the ranking is built on one hypothesis:

> **The best prospects are small and mid-size companies running UC Phase 2 trials right now.**

Lean teams, high-stakes trials, and design decisions being made today.

## Results

384 trials → 242 sponsors → **4 in tier A**, 26 in tier B.

| Rank | Sponsor | Why |
|---|---|---|
| 1 | Spyre Therapeutics | 2 active trials, 2 started recently, small/mid-size company |
| 2 | Nanjing Immunophage Biotech | 1 active trial, started recently, works with collaborators, small/mid-size |
| 3 | iCell Gene Therapeutics | 1 active trial, started recently, works with collaborators, small/mid-size |
| 4 | Jina Pharmaceuticals | 1 active trial, started recently, works with collaborators, small/mid-size |

## How it works

```mermaid
flowchart LR
    A["ClinicalTrials.gov API"] --> B["Fetch<br/>384 trials"]
    B --> C["Clean + group<br/>242 sponsors"]
    C --> D["Add size proxy"]
    D --> E["Score + tier"]
    E --> F["Public A/B list"]
```

Every sponsor is scored on four questions:

| Question | Signals used |
|---|---|
| **Timing:** do they need help now? | Active trials, how recent their newest trial is |
| **Momentum:** will they keep running trials? | Trials started in the last 3 years, total UC trials |
| **Pain:** any signs of trial trouble? | Trials stopped in the last 3 years (only if still active) |
| **Fit:** would they buy? | Works with outside partners; company size; industry vs academic |

```
Score = (0.35 × Timing + 0.30 × Momentum + 0.20 × Pain + 0.15 × Fit) × size multiplier
```

- Each signal is scaled from 0 to 1 with a cap, so volume alone cannot win.
- **Size multiplier:** small/mid company × 1.0, large × 0.75, big pharma × 0.4, university or hospital × 0.5.
- **Company size** = the sponsor's total trials across all diseases (one extra API call each).
- **Tier A** = industry sponsor with score ≥ 0.40. **Tier B** = score ≥ 0.28.

All weights and cut-offs live in one Settings block in `score_sponsors.py`, so changing a rule means editing one place.

## What changed along the way

The first version ranked **Sanofi, Takeda, Eli Lilly, AbbVie and Pfizer** on top. The signals measured activity, and activity grows with company size, so the model was really saying "biggest first".

Adding a company size proxy fixed it. A nice check: the 22 sponsors with 500+ trials overall were exactly the well-known big pharma names.

Other calls made:
- Phase 1/2 and Phase 2/3 trials are included, since they still involve Phase 2 design decisions.
- Universities are kept but scored lower, not removed.
- Subsidiaries are merged only when the registry says so (e.g. Morphic into Eli Lilly).

## Is the ranking reliable?

I re-ranked under four different weightings (timing-heavy, momentum-heavy, pain-heavy, equal). The top 10 overlapped with the original **8 or 9 times out of 10**, and all four tier A sponsors stayed in the top 10 every time.

A spot check against public trial pages confirmed that Spyre, Nanjing Immunophage and Jina each have a Phase 2 UC trial listed as active or not yet recruiting. iCell's trial could not be confirmed from public pages. One useful catch: Jina's trial was planned to start in April 2025 but is still listed as "not yet recruiting", a reminder that registry statuses can be out of date.

## Limitations

- **Everything is a proxy.** The registry has no data on budgets, team size or vendor use.
- **The weights are a hypothesis.** With no sales data, they can be shown to be stable, not correct.
- **Company size is approximate.** It also counts trials where a company is only a collaborator.
- **Acquisitions are mostly not merged** (e.g. Genentech and Roche stay separate).

**Next steps:** learn the weights from real outreach outcomes, classify *why* trials stopped, and add related diseases like Crohn's.

## Run it

```bash
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
```

The first run takes a few minutes (size lookups are cached afterwards).

## Responsible data use

- Public data only, from the official API. No scraping.
- Raw data includes investigator contact details, so it stays local. Only the tier A and B list is published.
- No sponsor was contacted.

## Use of AI

I used Claude as a tutor and pair programmer: to explain new concepts, help write and structure the Python code, propose options and starting values (weights, caps, multipliers), and run the spot check above via web search. I made the calls between those options (which phases to include, keeping universities at a lower score, the 3-year window, adding the size proxy after the first ranking looked wrong, tier rules, what to publish), and I ran every step and reviewed every output myself.