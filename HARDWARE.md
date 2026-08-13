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

### Front Z motors are crossed at the board

The front-left and front-right Z cables are physically swapped at the Octopus.
Rather than re-route the loom, this was corrected in config on 2026-08-11:
`[stepper_z]` (front left) drives **MOTOR_5** and `[stepper_z3]` (front right)
drives **MOTOR_2**, with dir-pin inversions adjusted to match.

**Do not "fix" this by restoring the stock Voron pin order** — the stock order is
what's wrong for this machine's wiring. If QGL diverges or a front corner drives
the wrong way, suspect that someone reverted this.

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

### Wiring cautions (from BTT)

- The adapter board's **`FAN-` terminal is not ground.** Connecting it to GND
  will cause a malfunction.
- The adapter board and the mainboard **must share a PSU ground.** If fed from
  separate supplies, tie the grounds together.

---

## BTT Smart Filament Sensor (SFS)

Installed 2026-08. Two 2-pin leads into Octopus STOP ports. Configured as two
separate Klipper sections: a mechanical switch for runout, an encoder for jams.

> **UNVERIFIED:** BTT publishes no wire-colour documentation, so the mapping of
> *which lead is the switch and which is the encoder* is an assumption.
> Current config assumes **PG11 = switch**, **PG15 = encoder**.
>
> To confirm — load filament, run `QUERY_FILAMENT_SENSOR SENSOR=switch_sensor`,
> then remove filament and run it again. If the reading tracks presence, the
> assignment is correct. If it does not change, the two are **swapped**:
> exchange `PG11` and `PG15` between the two sections in `printer.cfg`.
>
> Delete this block once verified.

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
- If the encoder false-triggers during purge or manual filament loading, gate it
  with `SET_FILAMENT_SENSOR SENSOR=encoder_sensor ENABLE=0` / `=1` around those
  sections of `PRINT_START` / `PRINT_END` in `macros.cfg`.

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

Eco Turbo `[fan]` tuning and both SFS sections were edited **in this repo only**
on 2026-08-12. They have not been applied to the printer and have not been
tested against live hardware. Remaining steps:

1. Copy `printer.cfg` to the printer (or paste the two sections via Mainsail).
2. `FIRMWARE_RESTART` and check for config errors.
3. Verify the SFS switch/encoder assignment per the procedure above.
4. Test the blower across the duty range — `M106 S38` (~15%) should spin,
   `M106 S255` full, `M107` off.
