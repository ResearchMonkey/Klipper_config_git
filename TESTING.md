# Commissioning checklist — Eco Turbo + SFS

Run in order. Each phase assumes the previous one passed. All commands go in the
**Mainsail console**, not a shell.

Related: [HARDWARE.md](HARDWARE.md) for the pin map and wiring notes.

---

## Phase 0 — Get the config onto the printer

The edited `printer.cfg` currently exists **only in this repo**. Nothing below
will work until it is on the Pi.

> **Rebased 2026-08-12.** The live printer config had two changes the repo was
> missing — the crossed front-Z motor remap (2026-08-11) and `[force_move]`.
> Those have been merged in, so the repo copy is now live-plus-our-two-sections
> and is safe to upload. Verified: the only remaining differences from the
> printer are the `[fan]` block and the two SFS sections.

- [ ] Review the diff: `git diff printer.cfg`
- [ ] Copy `printer.cfg` to the printer (Mainsail → Machine → upload, or scp).
- [ ] Do **not** run `scripts\sync-from-printer.ps1` first — it pulls the
      printer's copy over this repo and would discard the edits.

> If more time has passed and you are unsure whether the printer has drifted
> again, re-check before uploading rather than assuming:
> `curl -s http://192.168.100.73/server/files/config/printer.cfg -o live.cfg`
> then diff it against this repo. Uploading a stale file silently reverts
> whatever was fixed on the printer in the meantime.

> Keep the printer's previous `printer.cfg` somewhere recoverable until Phase 5
> passes.

---

## Phase 1 — Config parses

```
FIRMWARE_RESTART
```

- [ ] **Expect:** Mainsail shows *Klipper state: Ready*. No red banner.

**If it fails, likely causes:**

| Error text | Cause | Fix |
|---|---|---|
| `Section 'fan' is not a valid config section` / duplicate | Printer's live config still has an old `[fan]` elsewhere | Remove the duplicate |
| `Unable to parse pin description PA8` | Typo or wrong board variant | Recheck against Octopus V1 pinout |
| `Option 'off_below' is not valid` | Very old Klipper | Update Klipper, or drop the line and use slicer minimums |
| `Unknown config object 'pause_resume'` | `mainsail.cfg` not loaded | Confirm `[include mainsail.cfg]` |

Then confirm the new sections actually registered:

```
QUERY_FILAMENT_SENSOR SENSOR=switch_sensor
```

- [ ] **Expect:** a response naming the sensor. An `Unknown sensor` error means
      the section did not load.

---

## Phase 2 — Eco Turbo blower (cold, no filament, no motion)

Safe to run with everything cold. Watch **and listen** at the toolhead.

- [ ] **At boot / after restart, the blower is stopped.** If it spins on its own,
      stop and recheck wiring — `shutdown_speed: 0` should hold it off.

```
M106 S30
```
- [ ] **Expect: blower stays OFF.** S30 = 11.8% duty, below `off_below: 0.15`, so
      Klipper forces it to zero. **If it instead buzzes or twitches without
      spinning, `off_below` is not taking effect** — verify the value loaded.

```
M106 S45
```
- [ ] **Expect: blower spins immediately at its slowest speed** (17.6%). This is
      the key `kick_start_time` test — it must break away from a dead stop with
      no nudge. If it stalls or needs a poke, raise `kick_start_time` to `0.200`.

```
M106 S128
```
- [ ] **Expect:** clearly faster (~50%).

```
M106 S255
```
- [ ] **Expect:** full speed. Should be noticeably stronger than the old 5015s.

```
M107
```
- [ ] **Expect:** spins down to a full stop.

**Also check:**
- [ ] No high-pitched PWM whine at mid speeds. If present, try `cycle_time: 0.020`.
- [ ] Mainsail's fan slider tracks the actual speed.
- [ ] No `MCU shutdown` or ADC/fan errors in the console.

> The adapter board has its **own small cooling fan** with stepped behavior
> (off below 10%, half speed 10–50%, full above 50%). Hearing a second fan jump
> in steps rather than ramp smoothly is normal and is not the blower.

---

## Phase 3 — Identify the SFS leads *(resolves the open assumption)*

Filament loaded through the sensor, printer idle, hotend cold.

```
QUERY_FILAMENT_SENSOR SENSOR=switch_sensor
```
- [ ] Note the result.

Now **remove the filament** from the sensor and repeat the same command.

- [ ] Note the result again.

**Interpret:**

| Behavior | Meaning | Action |
|---|---|---|
| Reads *detected* with filament, *not detected* without | Correct | Nothing — delete the UNVERIFIED block in HARDWARE.md |
| Reads *not detected* with filament, *detected* without | Right pin, inverted logic | Change `^PG11` → `!^PG11` |
| Does not change at all | Leads are **swapped** | Exchange `PG11` and `PG15` between the two sections, `FIRMWARE_RESTART`, retest |

Only the mechanical switch responds to presence alone with no filament movement —
that is what makes this test decisive.

- [ ] After any change: `FIRMWARE_RESTART` and re-run this phase.

---

## Phase 4 — Runout and jam behavior *(requires an actual print)*

Klipper only fires `runout_gcode` while a print is **active** — you cannot test
this at idle. Use a small throwaway print (a 20mm cube is plenty).

### 4a. Runout

- [ ] Start the test print, let it reach steady state.
- [ ] Pull the filament out through the sensor (or snip above it and let it feed
      through).
- [ ] **Expect:** console shows `SFS: filament runout detected - pausing`, the
      print pauses, and the toolhead parks.
- [ ] Reinsert filament → **expect** `SFS: filament inserted`.
- [ ] `RESUME` → print continues without a blob or shifted layer.

### 4b. Jam / clog

- [ ] With the print running, **gently pinch the filament** just above the sensor
      so it cannot feed. Hold only a few seconds.
- [ ] **Expect:** within roughly 3mm of commanded extrusion, console shows
      `SFS: no filament motion (jam/clog) - pausing` and the print pauses.
- [ ] Release, `RESUME`.

> Don't hold longer than needed — sustained resistance grinds filament in the
> extruder gears. If nothing triggers after ~10mm, `detection_length` is too
> large or the encoder lead is on the wrong pin (back to Phase 3).

**False triggers?** If the encoder pauses during purge lines or retractions,
gate it in `macros.cfg` with `SET_FILAMENT_SENSOR SENSOR=encoder_sensor ENABLE=0`
before the purge and `ENABLE=1` after.

---

## Phase 5 — Regression checks

Nothing here should have changed, but the pin edits make these cheap insurance.

```
G28
```
- [ ] **Expect:** sensorless X/Y homing works as before. `PG11`/`PG15` don't
      collide with the `PG6`/`PG9` diag pins, but confirm.

```
QUAD_GANTRY_LEVEL
```
- [x] **Passed 2026-08-12** — converged 0.495 → 0.020 → 0.0075 mm in two
      retries, meeting `retry_tolerance: 0.0075`. This also confirms the crossed
      front-Z remap is correct and survived the upload. If QGL ever diverges or a
      front corner moves the wrong direction, the Z pin swap in
      `[stepper_z]`/`[stepper_z3]` was lost — see HARDWARE.md.

```
PROBE_ACCURACY
```
- [ ] **Expect:** range consistent with before the change (Tap probe untouched).

```
ACCELEROMETER_QUERY
```
- [ ] **Expect:** returns values — confirms the Nitehawk ADXL still responds.

- [ ] Heat the hotend past 50°C → **expect** the hotend heatsink fan spins
      (`nhk:gpio5`, unchanged).
- [ ] Chamber heater fan still responds (`PE5`, unchanged).

---

## Phase 6 — Re-tune for the new hardware

The Eco Turbo changes both toolhead mass and airflow. These are not optional if
you want your old tuning to remain valid.

- [ ] **Input shaper — re-run.** The saved values (`3hump_ei` 81.0 X, `mzv` 33.6 Y)
      were measured with the old fan assembly. Different mass, different
      resonance.
  ```
  SHAPER_CALIBRATE
  ```
  Then `SAVE_CONFIG`.

- [ ] **Hotend PID — re-run with the fan OFF.**
  ```
  M107
  ```
  ```
  PID_CALIBRATE HEATER=extruder TARGET=245
  ```
  Then `SAVE_CONFIG`.

  > **Do not tune with the fan at 100%.** Tried on 2026-08-12 and it tripped
  > `verify_heater` and shut the printer down — the Eco Turbo removes more heat
  > than the hotend can produce, so it never reaches target. See HARDWARE.md.

- [x] **Maximum sustainable fan percentage** — resolved by fitting a silicone
      sock. 100% fan holds 245 °C at 0.65 power with ~35% headroom, so **no
      slicer fan cap is required**. If the sock is ever removed this must be
      re-tested; see HARDWARE.md for the sockless numbers.

- [ ] **Slicer fan percentages — reconsider.** The Eco Turbo moves substantially
      more air than stock 5015s. Settings tuned for the old fan may over-cool:
      warping on ABS/ASA, poor layer adhesion. Consider capping maximum fan
      around 60–70% and re-testing an overhang benchmark.

- [ ] **First layer check.** More airflow near the bed can affect adhesion.

---

## When everything passes

- [ ] Delete the **UNVERIFIED** block in `HARDWARE.md` and record which lead
      turned out to be which.
- [ ] Update the "Status of the current change" section in `HARDWARE.md`.
- [ ] Commit.
- [ ] Run `scripts\sync-from-printer.ps1` to pull back the `SAVE_CONFIG` results
      from the shaper and PID runs.
