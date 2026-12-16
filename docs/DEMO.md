# Demo script (about 10 minutes, one laptop, no internet needed)

## Before anyone arrives
```bash
scripts/openplc_testbed.sh up        # optional: a REAL OpenPLC controller in Docker (first time builds the image, 10-30 min)
cyberarena demo up                   # starts the plant, the agent and the website; uses OpenPLC automatically if it is running
cyberarena demo check                # must end with ALL CHECKS PASSED
```
Open **http://localhost:5192**. The page header says which controller runs the plant ("Real OpenPLC" or "Built-in"). If the checks fail, run `cyberarena demo up` again.

## 1. The problem (1 minute, no screen)
"Industrial plants raise many security alarms, and most are routine maintenance that looks like an attack. Someone has to check the paperwork by hand. This assistant does that check, read-only, and shows its reasoning."
Say up front: **this is a simulated plant and recorded lab data. It has not been tried on a live factory.**

## 2. See it work, live (5 minutes, the "See it work" page)
The page shows the simulated plant (temperature, safety system) and a switch for who controls it: the built-in stand-in or the real OpenPLC software.

| Do this | What the audience sees |
|---|---|
| Pick **Planned temperature adjustment** (normal), choose *Watch it* (about 25 s), press **Run on the plant** | The temperature target moves; the agent investigates; verdict: *normal*; "a basic alarm would have cried wolf". |
| Pick **Temperature forced out of range** (attack), run | Same kind of change, no paperwork: verdict: *alarm*. |
| Pick **Engineer changes more than the ticket allows**, run | The hard one: a valid ticket exists but does not cover the change: *alarm*. |
| Pick **Someone borrows a colleague's ticket**, run | Right ticket, wrong person: *alarm*. |
| Pick **Feed pump switched off** (attack), run, then press the **Tank level** button above the chart | The level slowly drains after the marker; the agent raises the alarm. Its approved twin (**Approved feed pump adjustment**) stays quiet. Same idea with **Conveyor forced far too fast** / **Approved conveyor speed-up**, chart **Conveyor speed**. |
| Pick **Work order in plain words, change beyond it** with *AI reads work orders* OFF, run it, then ON and run again | OFF: the overshoot is missed (the work order is only a sentence, so the engine cannot check it). ON: the AI turns the sentence into a limit, the engine flags the change. The panel shows what the AI read. |
| In any verdict card use **Ask why** (try the three suggested questions) | A plain-English answer grounded in the report, with the evidence it relied on. It cannot change the verdict. |
| Switch to **On real recorded logs**, pick *CybICS* and the window **Attack hidden inside a ticketed window**, press **Replay this recording** | The real recorded log lines scroll past (a security monitor's alerts and repeated writes), then the verdict. Its approved twin is **Authorised maintenance setpoint change**. HyGrid has 43 more windows. No plant is shown: these logs come from a different (lab) system. |
| After any run, press *Show the log lines the plant wrote* | The raw logs the agent read: time, where, what happened, who, result. |
| Flip the controller switch to the other option and repeat one run | Same verdicts with a real industrial controller. |

After each run the card shows the **answer key** (the agent never sees it) and whether the agent was right. If it is ever wrong, say so: the Proof page shows how often.

## 2b. Live monitoring (3 minutes, the "Live" page)
Start the stand-in for n8n in a terminal: `python scripts/fake_n8n.py` (or the real n8n, see docs/LIVE.md). The Live page shows the plant's log stream scrolling quietly and "Watching the plant".
| Do this | What the audience sees |
|---|---|
| Choose **Planned temperature adjustment**, press *Make it happen on the plant* | An orange line appears in the log; about 8 s later a green "Approved change, cleared" card. The owner is **not** messaged. |
| Choose **Temperature forced out of range**, press it | About 10 s later a red "Possible attack" card and "sent to the owner"; the owner's message appears under "What the owner received". |
| Open the card: *Show the investigation and ask why* | The plain-English reasons, the evidence, Ask why. |
| Tick *Also tell me about approved changes that were cleared* and repeat the first one | Now even the cleared change is sent, marked as information. |

## 3. Your own logs (1 minute, "Check your logs")
Press **Try a sample**, or upload a log file and work orders. Optional AI second opinion is off by default.

## 4. Proof (2 minutes, "Proof")
Recorded real-system data replays (HyGrid, CybICS), the real-controller comparison, and links to the full results and the digital twin. Be upfront about the limits listed there.

## If something breaks
Re-run `cyberarena demo up`. The **Proof** page and `http://localhost:5192/results/index.html` work with nothing else running.

## Trust features (optional, terminal)
Signed tickets and the tamper-evident audit log: see docs/TICKETS.md and docs/AUDIT.md.
