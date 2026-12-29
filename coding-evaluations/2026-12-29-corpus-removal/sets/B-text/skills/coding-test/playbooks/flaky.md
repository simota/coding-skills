# Flaky — tests that lie

**Never make a flake pass by retrying it, sleeping longer, or skipping it.**
Each of those converts a known unreliable signal into an unknown one. Quarantine
is not passing: it is allowed only as an `UNVERIFIED` residual that holds the run
at `PARTIAL` (§ Repairing a red suite honestly).

## Find the difference between runs

| Suspect | Symptom | How to confirm |
|---|---|---|
| Timezone or locale | Fails in CI, passes locally | Re-run under a 45-minute, DST-observing zone and a non-ASCII locale. Use `TZ=Pacific/Chatham LC_ALL=tr_TR.UTF-8`, after `locale -a` confirms the locale is installed: a missing one silently leaves a C program in the C locale unless it checks what `setlocale` returned (Python 3.7+ coerces it to `C.UTF-8`, or under `LC_ALL` stays in `C` with UTF-8 mode; its own `locale.setlocale(LC_ALL, "")` raises either way). Note `TZ=` with no value means UTC, which is what CI already runs |

## Fixing by cause

| Cause | Fix |
|---|---|
| Race in the code, not the test | This is a real bug. The test found it. Hand it to `coding-debug` instead of stabilising the test |

## Repairing a red suite honestly

4. Anything unfixable in this run is quarantined, with an `UNVERIFIED` entry in
   `open` naming what is no longer covered, and it counts as
   `PARTIAL`. A skipped test is not a passing test
