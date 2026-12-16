# Hardware state & wiring notes

Living record of physical hardware on the printer and the config that backs it.
Update this file whenever hardware is added, moved, or rewired — pin assignments
are not derivable from the config alone once a cable is unplugged.

**Printer:** Voron 2.4, 350mm, CoreXY
**Main MCU:** BigTreeTech Octopus V1 (STM32F446)
**Toolhead MCU:** LDO Nitehawk-SB (RP2040), referenced as `nhk:` in config

---

## Pin map — non-obvious assignments

| Hardware | Board / port | Pin | Config section |
|---|---|---|---|
| Part cooling fan (BIQU Eco Turbo Kit) | Octopus FAN0 | `PA8` | `[fan]` |
| Hotend heatsink fan | Nitehawk HEF | `nhk:gpio5` | `[heater_fan hotend_fan]` |
| Chamber heater fan | Octopus FAN1 | `PE5` | `[heater_fan chamber_heater_fan]` |
| Chamber heater | Octopus | `PA2` | `[heater_generic chamber_heater]` |
| Chamber thermistor | Nitehawk | `nhk:gpio28` | `[heater_generic chamber_heater]` |
| SFS — green/black lead | Octopus STOP_3 / DIAG3 | `PG11` | `[filament_switch_sensor switch_sensor]` |
| SFS — red/blue lead | Octopus STOP_7 / DIAG7 | `PG15` | `[filament_motion_sensor encoder_sensor]` |
| Z0 front-left stepper | Octopus **MOTOR_5** | `PC13`/`!PF0`/`!PF1`, uart `PE4` | `[stepper_z]` |
| Z3 front-right stepper | Octopus **MOTOR_2** | `PF11`/`PG3`/`PG5`, uart `PC6` | `[stepper_z3]` |
| X sensorless homing | Octopus DIAG0 | `PG6` | `[tmc2209 stepper_x] diag_pin` |
| Y sensorless homing | Octopus DIAG1 | `PG9` | `[tmc2209 stepper_y] diag_pin` |
| Probe (Voron Tap) | Nitehawk | `nhk:gpio10` | `[probe]` |

Free / notable: `nhk:gpio6` (old Nitehawk part-cooling port) is **unused** since
the Eco Turbo moved to the Octopus.

### ⚠ OPEN ISSUE — bed heater produces no heat (found 2026-08-12)

Starting a print tripped `verify_heater` on **heater_bed**. Klipper commanded
0.60 power (the `max_power` cap) for the full check window and the bed moved
**0.02 °C** — 0.00 °C/min. Not slow heating; no heat input at all.

Across the entire klippy.log the bed has had a nonzero target exactly once (this
attempt) and never exceeded 38.9 °C, so it has not worked since the mainboard
bracket replacement — the same work that swapped the XY motor cables and crossed
the front Z cables.

**Ruled out:** thermistor (stable, plausible 38.8 °C), Klipper logic (commanded
power correctly), `max_power: 0.6` (60% of a working bed still climbs).

**Prime suspect:** `[heater_bed]` uses `heater_pin: PA3` = **HE1**. The stock
alternative `PA1` = **BED_OUT** is commented out right above it. If the SSR
control lead was reseated into BED_OUT during the bracket job, Klipper is
switching a pin with nothing attached — which matches the evidence exactly.
Check which header the SSR control pair is in before changing anything. Note
`chamber_heater` is on `PA2` = HE0, adjacent — a one-position shuffle would do
this.

⚠️ **Mains AC.** Power off at the wall before touching SSR or bed wiring.

**Test:** `FIRMWARE_RESTART`, `M140 S60`, watch the SSR input LED during the ~60 s
before it trips. LED lit → fault is on the mains/load side. LED dark → the
low-voltage control path from the Octopus.

### ⚠ OPEN ISSUE — XY motor cables swapped (found 2026-08-12)

**X axis is mirrored.** Verified on the machine: `_CLIENT_LINEAR_MOVE X=-100`
moves the head *right*; `Y=-100` moves it *front* (correct). Single-motor tests
confirm the cause:

| `FORCE_MOVE ... DISTANCE=20` | Observed | Correct |
|---|---|---|
| `stepper_x` | rear-**left** | rear-right |
| `stepper_y` | front-**left** | front-right |

That means `stepper_x` drives belt β inverted and `stepper_y` drives belt α
inverted (β = −sx, α = −sy) — the signature of **MOTOR_0 and MOTOR_1 being
swapped at the Octopus**, partly masked by the non-stock `dir_pin: PF12`
(Voron stock is `!PF12`).

**Cause:** the wires were disconnected to replace the mainboard mounting
bracket, and the two XY motor cables went back on the wrong ports. No print has
been run since.

**Fix applied 2026-08-12 — in config, not by re-seating the cables.** The pin
sets were exchanged between `[stepper_x]` and `[stepper_y]`, and both `dir_pin`
polarities flipped (swapping pins alone leaves both signs negative). `uart_pin`,
`diag_pin`, and `driver_SGTHRS` moved with their pin sets, so each motor stays
paired with its own driver and its own tuned stallguard threshold.

| | before | now |
|---|---|---|
| `[stepper_x]` | `PF13`/`PF12`/`!PF14`, uart `PC4`, diag `^PG6`, SGTHRS 66 | `PG0`/`PG1`/`!PF15`, uart `PD11`, diag `^PG9`, SGTHRS 78 |
| `[stepper_y]` | `PG0`/`!PG1`/`!PF15`, uart `PD11`, diag `^PG9`, SGTHRS 78 | `PF13`/`!PF12`/`!PF14`, uart `PC4`, diag `^PG6`, SGTHRS 66 |

> **If anyone ever re-seats the XY motor connectors "correctly" at the board,
> this config becomes wrong and the X axis mirrors again.** The physical
> alternative was to swap the MOTOR_0/MOTOR_1 connectors and change nothing in
> config (M1 on MOTOR_0 with non-inverted `PF12` gives α = +sx; M0 on MOTOR_1
> with inverted `!PG1` gives β = +sy). That option remains open — if you take
> it, revert both stepper sections to Voron stock.

**The front-Z swap below is genuine and must stay.** It was suspected of being
compensation for this X mirror, which would have made it wrong once X was fixed.
It is not. After the X fix, `QUAD_GANTRY_LEVEL` converged cleanly — probed range
0.495 → 0.020 → 0.0075 mm against a 0.0075 tolerance, in two retries. A wrong
point-to-motor mapping applies corrections to the wrong corners and diverges; it
cannot converge monotonically like that.

**Conclusion: the bracket replacement caused two independent wiring errors** —
the XY motor cables swapped *and* the front Z cables crossed. The 2026-08-11 fix
addressed the Z cross correctly; the X mirror went unnoticed until 2026-08-12.
Both are now corrected in config.

### Front Z motors are crossed at the board

The front-left and front-right Z cables are physically swapped at the Octopus.
Rather than re-route the loom, this was corrected in config on 2026-08-11:
`[stepper_z]` (front left) drives **MOTOR_5** and `[stepper_z3]` (front right)
drives **MOTOR_2**, with dir-pin inversions adjusted to match.

**Do not "fix" this by restoring the stock Voron pin order** — the stock order is
what's wrong for this machine's wiring. If QGL diverges or a front corner drives
the wrong way, suspect that someone reverted this.

Confirmed correct on 2026-08-12 by a clean QGL convergence *after* the separate
X-mirror fix, so this compensates a real crossed cable rather than the mirror.

---

## BIQU Eco Turbo Kit

Installed 2026-08. Nidec blower driven by the kit's **adapter board**, which has
its own onboard BLDC driver — the blower is *not* wired directly to the mainboard.

- Adapter board takes a dedicated **24V** feed; `PA8` carries only the PWM signal.
- **No tachometer** wire connected — no RPM readout or stall detection on the PCF.
- Docs: <https://global.bttwiki.com/Eco%20Turbo%20Kit.html>
  / <https://github.com/bigtreetech/Eco-Turbo-Kit>

### Why `[fan]` is tuned the way it is

| Parameter | Value | Reason |
|---|---|---|
| `off_below` | `0.15` | The BLDC driver will not spin the blower below 15% duty. Without this, low slicer fan percentages leave it stalled and buzzing. |
| `kick_start_time` | `0.100` | Breaks the blower away from standstill. |
| `cycle_time` | `0.010` | BTT specifies 10ms or greater for software PWM. |
| `hardware_pwm` | `False` | Per BTT guidance, paired with the above cycle time. |

### ⚠ The blower at 100% out-cools the hotend

Found 2026-08-12. Running `M106 S255` and then `PID_CALIBRATE HEATER=extruder
TARGET=245` tripped `verify_heater` and shut the printer down.

The log shows this was **not** a heater fault: `pwm=1.000` sustained, temperature
climbing smoothly 209.5 → 212.4 °C with clean thermistor readings. The rise rate
had decayed to ~0.1 °C/s at full power — heat loss had nearly caught up with
heater output, so the hotend was asymptoting far below the 245 °C target.

**Consequences:**

- **Do not PID tune with the part cooling fan running.** Tune with `M107` first.
- **There is a maximum sustainable fan percentage at print temperature.** Find it
  by stabilising at target with no fan, then stepping `M106` up and watching
  whether the hotend holds. Cap the slicer below that, or a real print of a
  high-temp material will hit the same shutdown mid-job.
**Root cause: there is no silicone sock on the heater block.** Checked
2026-08-12 — the duct is aimed correctly at the nozzle, but a lot of air passes
over the hotend. A bare block was fine with the stock 5015s; the Eco Turbo moves
far more air, so exposed metal now loses heat faster than the cartridge can
replace it.

**Measured 2026-08-12** — heater power required to hold 245 °C, sockless:

| Fan | Heater power |
|---|---|
| 0% | 0.43 |
| 29.4% (`M106 S75`) | 0.88 |
| 50.2% (`M106 S128`) | ≥0.99 (saturated; true demand higher) |

Slope ≈ **1.5 points of heater demand per point of fan**. Extrapolated to 100%
that is ~1.9× the heater's total output — hence the shutdown. Using the block as
a crude flow sensor, the Eco Turbo at 30% imposes about the same load as the old
5015 did at 100%, implying roughly a **3:1 airflow ratio** at full output. Treat
that as an order-of-magnitude figure: the old fan was never measured, block heat
loss is not the same as air delivered to the part, and convective loss scales
sub-linearly with velocity.

### ✅ RESOLVED — silicone sock fitted 2026-08-12

With a sock on the block, **100% fan holds 245.0 °C at 0.65–0.68 power.** Full
blast now costs less than 30% did bare — roughly a 3× reduction in fan-induced
load, leaving ~35% of the heater in reserve for extrusion.

**No fan cap is needed.** The Eco Turbo can run at 100%. PID was re-tuned with
the sock fitted (`Kp 23.259 / Ki 1.325 / Kd 102.051`).

**PID was tuned with the fan OFF, and should stay that way.** Verified good at
full fan: steady state holds 245.02 ±0.06 °C, and a worst-case instant step
(100% → 0% → 100%) deviates only +1.97 / −1.85 °C, recovering in ~50 s with no
hunting. Tuning at 100% instead would calibrate the gains for a lossy hotend and
cause overshoot whenever the fan is off (heat soak, first layer).

The sockless measurements above are kept as the record of why the sock is not
optional with this blower — if the sock is ever removed, the shutdown returns.

**Fit a sock.** Until then, expect not only the reduced ceiling above but
hotend temperature swings on every slicer fan change, which shows up as
layer-to-layer extrusion inconsistency rather than an obvious fault. Re-run the
PID tune and the fan-cap test after fitting one — full fan should become usable,
which is the reason for the kit in the first place.

### Wiring cautions (from BTT)

- The adapter board's **`FAN-` terminal is not ground.** Connecting it to GND
  will cause a malfunction.
- The adapter board and the mainboard **must share a PSU ground.** If fed from
  separate supplies, tie the grounds together.

---

## BTT Smart Filament Sensor (SFS)

> ### ⏸ IN PROGRESS — picking back up from the 2026-08-19 evening session
>
> **Where we stopped:** encoder confirmed physically non-functional (see
> below), disabled it, about to actually try printing again. No config
> changes pending beyond that disable — everything else described below is
> already live on the printer.
>
> **What's confirmed and deployed:**
> - `printer.cfg` and `macros.cfg` on the printer are byte-identical to this
>   repo's working tree (checked directly via Moonraker, not assumed).
> - `switch_sensor`'s polarity bug is fixed (`switch_pin: ^!PG11` — mind the
>   modifier order, `^!` not `!^`) **and it now works correctly**, confirmed
>   both in isolation (filament out → `false`, in → `true`) and live: during
>   a real motor-driven extrude that produced visible filament output, it
>   flipped to `true` right as material moved and held steady. Trust it.
> - `PRINT_START`/`PRINT_END` gate `encoder_sensor` off during
>   homing/heating and back on after. `TOGGLE_JAM_SENSOR` macro exists for
>   manually flipping it around a standalone load. Both deployed.
>
> **Root cause of the encoder false-triggers — now confirmed, not just
> hypothesized:** during a real, motor-driven 20mm extrude that produced
> visibly confirmed filament coming out of the nozzle, `encoder_sensor`'s
> `filament_detected` never changed — not once, across the entire move, well
> past its `detection_length: 3.0` several times over. `switch_sensor`,
> watched at the same time, reacted correctly. So this isn't a wiring-swap
> or polarity issue (that hypothesis is now dropped — the switch behaves like
> a switch) — the encoder mechanism itself isn't registering real motion.
> Most likely the little pinch wheel/roller on the SFS body isn't actually
> pressed against / spinning with the filament.
>
> **Update — `switch_sensor` also proved unreliable under a real print.**
> With the encoder disabled, a real print got much further, but
> `switch_sensor` (previously trusted from bench tests) started chattering
> during actual printing: 3 detected/not-detected flips in 3 seconds while
> the extruder was actively feeding — not one clean drop during a big
> retract. That's marginal physical contact at the lever under real print
> vibration, not a wiring fault (polarity is still correct; it does react to
> genuine filament motion, just not reliably enough to trust for auto-pause).
> Trip points across three pauses: 7.75mm, 13.93mm, 22.25mm, 28.95mm of
> `filament_used` — recurring roughly every 6-8mm, not a single fixed spot.
>
> **Deployed, 2026-08-19 night: BOTH SFS sensors now disabled at boot,
> config-level.** A live-only `SET_FILAMENT_SENSOR ENABLE=0` doesn't survive
> a Klipper restart — it bit us once already with the encoder alone (a
> restart silently re-armed it, which then re-triggered `PAUSE` on every
> `RESUME`'s auto-extrude, producing a fast extrude/park-at-rear-right loop
> until the printer was power-cycled to stop it). Fixed properly: renamed the
> `printer.cfg` delayed_gcode block to `[delayed_gcode DISABLE_SFS_SENSORS]`
> (right after the SFS sensor definitions) and it now disables *both*
> `encoder_sensor` and `switch_sensor` 2s after every Klipper start —
> confirmed working across a restart. Restarting to apply this drops
> whatever print was running/paused at the time (Klipper doesn't preserve
> print position across a restart) — that was the tradeoff, done knowingly.
>
> **Next steps, not yet done, both physical/daylight tasks:**
> - Encoder: with filament loaded, drag it back and forth by hand and watch
>   whether the small pinch wheel visibly turns. If not, it's a
>   tension/engagement fix.
> - Switch: re-seat/adjust the SFS body or the filament's position through it
>   for firmer, more vibration-resistant contact with the lever.
>
> Don't re-enable either sensor by just flipping it at runtime — with the
> `delayed_gcode` in place it'll silently disable itself again on the next
> restart. Once both are physically fixed and re-verified under an actual
> print (not just a bench test), delete the `DISABLE_SFS_SENSORS` block from
> `printer.cfg` entirely.
>
> **Also still pending, unrelated:** none of tonight's `HARDWARE.md`,
> `TESTING.md`, `printer.cfg`, or `macros.cfg` changes have been committed to
> git yet (`git status` still shows them modified).

Installed 2026-08. Two 2-pin leads into Octopus STOP ports. Configured as two
separate Klipper sections: a mechanical switch for runout, an encoder for jams.

**Lead mapping — VERIFIED 2026-08-12, polarity corrected 2026-08-19.** BTT
publishes no wire-colour documentation, so this was determined empirically:

- **green/black → PG11 = mechanical switch.** Pin identity confirmed
  2026-08-12. On 2026-08-19 the *logic* was found inverted: with filament
  loaded, Klipper read `filament_detected: false` while the SFS's own onboard
  LED showed blue (present); with filament removed, Klipper read `true` while
  the LED showed red (empty) — exactly backwards, confirmed both directions.
  The 2-pin JST lead isn't keyed, so it most likely got reseated 180° during
  the mainboard bracket work that also swapped the X/Y motor cables (see the
  `[stepper_x]` note in `printer.cfg`). Fixed by changing `switch_pin: ^PG11`
  → `!^PG11` in `printer.cfg`. Needs a push + Klipper restart to take effect
  on the printer, then re-verify with `QUERY_FILAMENT_SENSOR SENSOR=switch_sensor`.
- **red/blue → PG15 = encoder**, by elimination. Its *function* is still
  unproven — a motion sensor cannot be exercised without extrusion, so this
  awaits the jam test (TESTING.md Phase 4b). Note a `filament_motion_sensor`
  initialises to `filament_detected: true` and only changes on movement, so its
  idle reading carries no information. Given the switch's lead turned out to
  be reseat-able and inverted, the encoder's polarity should not be assumed
  correct either — re-verify it during the jam test rather than trusting the
  2026-08-12 elimination logic alone.

`detection_length: 3.0` — SFS V2.0 encoder resolution is 2.88mm; 3.0 adds margin.
If this is actually an SFS **V1.0**, that value must become `7`.

Both sections use `pause_on_runout: False` with an explicit `PAUSE` in
`runout_gcode`, so they route through the Mainsail PAUSE macro rather than
Klipper's internal pause. Depends on `[pause_resume]` from `mainsail.cfg`.

### Optional, not yet done

- `mainsail.cfg:40` has a commented `variable_runout_sensor`. Setting it to
  `"filament_switch_sensor switch_sensor"` makes RESUME refuse to run while
  filament is still missing. Left alone because `mainsail.cfg` is a vendor file
  that gets overwritten on update.
- **Cancel-during-heating gap:** `PRINT_START` disables `encoder_sensor` after
  its param validation and re-enables it after the final `M109`; `PRINT_END`
  also re-enables it as a safety net. But `CANCEL_PRINT` (in `mainsail.cfg`,
  also vendor) doesn't call `PRINT_END`, so cancelling a print while still
  heating/homing would leave the encoder disabled until the next successful
  `PRINT_START` run. Low-impact (switch_sensor/runout still works), but worth
  an explicit `CANCEL_PRINT` override in `macros.cfg` if it becomes annoying.

**2026-08-19 — encoder false-triggered on a real print.** A fresh manual load
+ print start tripped `encoder_sensor` (`no filament motion`) immediately,
which cascaded into `switch_sensor` also reading empty seconds later (the
PAUSE macro's retract pulled filament back out of the switch's short sensing
window). This was the exact risk called out above, just not yet wired up.
Fixed by adding the `SET_FILAMENT_SENSOR SENSOR=encoder_sensor ENABLE=0/1`
gating to `PRINT_START`/`PRINT_END` in `macros.cfg`. Residual risk: if the
slicer's own purge/prime line (outside `PRINT_START`'s control) still trips
it, the disable window needs to extend further — not yet tested.

Also added `TOGGLE_JAM_SENSOR` (visible in the Mainsail/Fluidd Macros panel)
to flip `encoder_sensor` on/off by hand before/after a manual filament load —
covers the case where you're loading filament outside of a print entirely.

---

## Config file gotchas

- **`nitehawk-sb.cfg` is NOT `[include]`d by `printer.cfg`.** The only includes
  are `mainsail.cfg`, `timelapse.cfg`, and `macros.cfg`. Klipper never loads it —
  its sections were copy-merged inline into `printer.cfg` instead (compare
  `[extruder]`, `[probe]`, `[adxl345]` in both files).

  This says nothing about the toolboard itself, which is still doing most of the
  work: extruder, hotend heater/thermistor, hotend fan, probe, LEDs, ADXL, and
  two temp sensors all live on `nhk:` pins. Only the part cooling fan left it.

  The file remains a useful LDO pinout reference, but **editing it changes
  nothing on the printer** — all live edits go in `printer.cfg`. Treat its
  contents as possibly out of date: its `[mcu nhk]` serial is the old one, the
  same string commented out at `printer.cfg:36` above the current serial.
- Never edit below the `#*# <---------------------- SAVE_CONFIG ---------->`
  block in `printer.cfg` — Klipper regenerates it.
- `scripts\sync-from-printer.ps1` pulls the printer's config **over** this repo.
  Any edit made here must be pushed to the printer first, or the next sync will
  silently discard it.

---

## Status of the current change

Updated 2026-08-12.

**Done:**
1. ~~Config uploaded to the printer~~ — verified byte-identical to this repo.
2. ~~`FIRMWARE_RESTART`, no config errors~~ — both SFS sections parsed and loaded.
3. ~~SFS switch/encoder assignment~~ — PG11 confirmed as the switch (see above).
4. ~~Eco Turbo blower across the duty range~~ — all four steps behaved as
   expected. `off_below` verified (S30 → Klipper reports 0.0, no air),
   `kick_start_time` verified (S45 spins up unassisted from a dead stop),
   no PWM whine, M107 returns to a true stop. Every fan parameter is now
   confirmed against hardware rather than taken from BTT's documentation.

5. ~~Re-tuning for the new toolhead~~ — input shaper re-run (X 81.0 → 91.2 Hz,
   Y 33.6 → 34.6 Hz) and hotend PID re-tuned with the sock fitted.
6. ~~X axis mirrored~~ — traced to swapped XY motor cables, corrected in config,
   verified by FORCE_MOVE and by G28 homing right.

**Still untested:**
7. Runout pause and jam detection during an actual print (Phase 4) — Klipper
   only fires `runout_gcode` while printing, so neither can be tested at idle.
6. Regression checks: G28, QGL, probe, ADXL (Phase 5).
7. Re-tuning for the new toolhead mass and airflow — input shaper and hotend
   PID are both stale (Phase 6).
