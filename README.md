# Service-Level Threshold Analysis

At what call volume and handle time does service level start to fail? This project maps the edge with Erlang C and turns it into simple triggers a supervisor can act on.

> **No real data is used.** The model is the standard Erlang C formula; staffing levels and targets are illustrative values for "Harborview Pet Health," a fictional company. This is a portfolio rebuild of an analysis I did at work.

## Method

For every combination of:

- **agents on phones:** 8, 10, 12, 14 or 16
- **calls per half hour:** 10 to 120
- **average handle time (AHT):** 4 to 11 minutes

the model calculates the share of calls answered within 30 seconds. The **trigger** is the most calls per half hour that still meets the 80/30 target.

## Findings

**Trigger table: the most calls per half hour that still meet 80/30**

| Agents | AHT 4:00 | 5:00 | 6:00 | 7:00 | 8:00 | 9:00 | 10:00 | 11:00 |
|---|---|---|---|---|---|---|---|---|
| 8 | 41 | 33 | 27 | 23 | 20 | 17 | 16 | 14 |
| 10 | 55 | 43 | 35 | 30 | 26 | 23 | 21 | 19 |
| 12 | 68 | 54 | 44 | 38 | 33 | 29 | 26 | 23 |
| 14 | 82 | 64 | 53 | 45 | 39 | 35 | 31 | 28 |
| 16 | 95 | 75 | 62 | 53 | 46 | 41 | 36 | 33 |

- **Service level falls off a cliff, not a slope.** With 12 agents and a 7-minute AHT, 38 calls a half hour meets target (80%). Just 10% more calls (42) drops it to **65%**.
- **Handle time is as powerful as headcount.** With 12 agents, each extra minute of AHT costs about 6 calls per half hour of capacity. Bringing AHT down from 7 to 6 minutes adds 6 calls of capacity (38 → 44), nearly as much as adding two agents (38 → 45).
- **Use it as a live trigger.** Post the row for today's staffing. When real-time volume passes the trigger for the current AHT, pull people back from off-phone work or open callbacks before service level drops.

![Service-level thresholds](output/sl_thresholds.png)

## Run it

```bash
pip install -r requirements.txt
python src/sl_thresholds.py
```

`output/sl_thresholds.xlsx` holds three sheets:

- **Triggers:** the table above at 30-second steps
- **Past the trigger:** service level at the trigger and at 10% over it
- **Full grid:** every combination, with service level and occupancy

## Skills shown

Queueing theory (Erlang C) · sensitivity analysis · operational triggers · Python · pandas · matplotlib
