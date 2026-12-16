# OpenPLC: STATUS = VERIFIED for the control loop (2026-12-16); scenarios NOT re-run

What was run (macOS, Docker Desktop 29.2.1): the OpenPLC v3 runtime built from upstream source (thiagoralves/OpenPLC_v3, commit b5d4135, April 2026)
with `scripts/openplc_testbed.sh up`, running `plc/MixTankControl.st`. The sketch **did not compile as first written** (located variables cannot share a
VAR block with ordinary ones); that is fixed in the file. Verified by running:

* the program compiles with OpenPLC's own compiler and runs; Modbus/TCP answers on the container's port 502 (host port 1503);
* the controller responds correctly: measured 60 C against a 72 C setpoint gives heater_out 100; fed 80 C it falls to 0; register read-back equals what
  the bridge wrote (no overwrite by the scan loop);
* `cyberarena demo up --plc openplc` starts the range with the bridge, `cyberarena demo check` passes, and OpenPLC sees the plant's temperature change
  and a setpoint the Red agent wrote (93 C) driving the heater to 100 %.

**Not done:** the benchmark (sets 1, H, H2, H3) was run only on the built-in PLC. Scenarios were not re-run against OpenPLC and the evidence was not
compared with the built-in PLC, so nothing here says the verdicts are unchanged. The OpenPLC web UI was not used (the program was compiled and registered
from the command line, with auto-run switched on in its database). The container is `--privileged` as OpenPLC's Docker instructions require; keep it on 127.0.0.1.

## What exists

* `src/cyberarena/range/kaveri/plant/plc_bridge.py`: a Modbus/TCP client that, when `PLC_BACKEND=openplc`, plays the field I/O. It writes the
  process measurements into an external PLC every 200 ms and reads the actuator commands back, so the physics stays in Python and the
  controller is external. The register map is in the module docstring.
* `tests/test_bridge.py` **does pass**: it exercises the client against a small in-process Modbus/TCP stand-in. That proves the byte-level
  client logic only, not any OpenPLC behaviour.
* `plc/MixTankControl.st`: the Structured Text controller matching that map (compiles and runs on OpenPLC v3, see above).
* `docker-compose.yml`: a profile `openplc` that needs `OPENPLC_IMAGE` set by you (still untested; `scripts/openplc_testbed.sh` is the verified route).

## Switching from the website

`cyberarena demo up` uses the real controller automatically when `scripts/openplc_testbed.sh up` is running (otherwise the built-in one). On the **See it work** page a switch changes the plant's controller while it runs (`POST /agent/demo/controller`, backed by `plc_bridge.switch`). It refuses while a scenario is running and explains how to start OpenPLC if it is not reachable.

## Reproduce

```bash
scripts/openplc_testbed.sh up        # builds the image the first time (10-30 min), then compiles and starts the program
cyberarena demo up --plc openplc
scripts/openplc_testbed.sh status
scripts/openplc_testbed.sh down
```

## Controller comparison (2026-12-16): built-in PLC vs real OpenPLC, live physics

`python scripts/compare_plc.py run --backend builtin|openplc` then `compare results-plc` (tables in `results-plc/comparison.md`; shown in the agent console, Sources page).
The benchmark generator does not run the plant physics, so none of the benchmark cases contains an alarm or trip and the controller could not matter there; this
harness runs the physics in real time after each scenario (20 s warm-up, 120 s), one run per controller, seed 1, six scenarios (B01, B06, A06, A08, A07, A16).
The OpenPLC program was first brought to parity with the built-in controller (same PI gains, 85 C setpoint clamp, 90 C heater cut-out); the earlier sketch integrated
about 10x faster and had neither safeguard.

* Peak temperatures agree within 0.8 C in every scenario, and the engine's verdict (system D) is the same in all six.
* Evidence differs in one case, **A16 (an external write that switches the heater off)**: on the built-in controller the plant cools to 33.6 C and the engine sees
  five process events; on OpenPLC the temperature stays at 72 C and none is seen, because the real PLC re-asserts the coil every scan. The attack's physical effect is
  lost, and the verdict is still "incident" but with lower confidence (0.78 vs 0.90). This is a property of the bridge design (the plant, not the PLC, is the Modbus
  server the attacker talks to), not evidence about real controllers.
* A08 shows 4 process events on OpenPLC against 9 on the built-in controller (confidence 0.81 vs 0.92) with the same peak: event counts vary run to run.
* **Not covered:** scenarios that download new controller logic (A04, A10, B03): the external controller ignores the plant's logic parameters. One run per controller,
  six scenarios: indicative only.
