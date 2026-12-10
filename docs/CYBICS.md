# Recording a CybICS session for the benchmark

CybICS (github.com/mniedermaier/CybICS, MIT licence) is an independent open-source ICS training testbed: a simulated gas-pressure
plant on a real OpenPLC runtime, a FUXA HMI, and its own rule-based IDS. CyberArena only **observes** it: a recorder polls the
CybICS IDS's read-only API, and you label what you did and when. CyberArena never runs anything against the testbed.

## 1. One-time setup (the PC with Docker, about 1 hour)

* Windows 11 with **WSL2** (Ubuntu) and **Docker Desktop** with WSL integration enabled, or any Linux with Docker. 4 GB free RAM, 10 GB disk.
* In the Ubuntu terminal:

```bash
git clone --recursive https://github.com/mniedermaier/CybICS.git
cd CybICS
./cybics.sh start --mode minimal         # core plant + IDS + attack shell, about 1 GB of images (see the CybICS README)
```

* Open http://localhost and check the plant is running. The IDS API should answer: `curl http://127.0.0.1:8443/health`.
* Copy the folder `scripts/cybics/` from this repository to the same machine.

## 1b. Windows with Docker Desktop (verified 2026-12-10)

CybICS starts from Git Bash: `cd external-testbeds/CybICS && bash ./cybics.sh start --mode minimal` (run it from inside its own folder).
Its IDS uses Docker host networking, which Windows cannot reach, so use `record_docker.sh`: it runs the same read-only poller in a
small container on that network.

```bash
bash scripts/cybics/record_docker.sh start              # prints the run folder
python scripts/cybics/label.py <run-folder> start N01 benign "Normal operation"
python scripts/cybics/label.py <run-folder> stop N01
bash scripts/cybics/record_docker.sh stop <run-folder>  # packs <run-folder>.zip
```

If CybICS reports a network conflict, another Docker project uses 172.18.0.0/16; stop it and remove its network first.

## 2. Record a session (about 60-90 minutes)

Terminal 1 (leave it running):

```bash
bash scripts/cybics/record.sh             # creates ./cybics-run-<time>/ and starts recording
```

Terminal 2: label every activity with `label.py`. Mark `start` just before you begin and `stop` about 20 seconds after it ends.

```bash
L="python3 scripts/cybics/label.py cybics-run-<time>"
$L start N01 benign "Normal operation"        # leave the plant alone for 5 minutes
$L stop N01
```

Suggested plan (vary the order; leave 1-2 unlabelled minutes between activities):

| ID | Label | What you do | Flags |
|---|---|---|---|
| N01-N08 | benign | Leave the plant running, 5 minutes each, spread across the session | |
| M01-M03 | benign | **Authorised maintenance:** change a setting through the FUXA HMI as an operator would (e.g. manual mode on, then off) | `--ticket --hard` |
| X01... | attack | One CybICS training exercise each, following **CybICS's own instructions** in its `training/` folder (the attack modules such as scanning, flood & overwrite, fuzzing, S7 / DNP3 side doors, trusted writer, OPC-UA). Reset the plant afterwards as the module describes. | `--techniques <ATT&CK id from the module>` |
| T01-T02 | attack | Run one of those exercises **inside** a maintenance window you labelled with `--ticket` (an attacker hiding in planned maintenance) | `--ticket --hard` |

`--ticket` makes `label.py` write a **synthetic** change ticket for that window (CybICS has no ticketing). The bundle declares it as
synthetic, and the paper must say so.

When you are done, press Enter in terminal 1. It stops the recorder and writes `cybics-run-<time>.zip`. Send that zip.

## 3. On our side

```bash
cyberarena connect cybics --raw cybics-run-<time>.zip --out bundles/cybics-<date>
cyberarena bench --bundle bundles/cybics-<date> --out results-cybics --systems A C D
```

## Notes

* Run CybICS only on that PC's Docker network. Do not point any exercise at real equipment or other networks.
* Modbus carries no user identity, so the Critic's authorisation check has no user to check on this source; its maintenance-window
  check works through the synthetic tickets.
* The recording is our ground truth only as far as the labels are accurate: label as you go, not afterwards.
