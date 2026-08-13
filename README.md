# Voron_2_4



Backup of live Klipper/Moonraker config for a Voron 2.4 350mm (BigTreeTech Octopus + Nitehawk SB).



**Printer:** http://192.168.100.73 (Mainsail/Moonraker)



## SSH access (passwordless)

A dedicated key lives on your PC at `%USERPROFILE%\.ssh\id_voron` (not in this repo). SSH config alias: **`ssh voron`**.

**One-time** — copy the public key to the Pi (enter the Pi password when prompted):

```powershell
.\scripts\install-ssh-key.ps1
```

Do not commit passwords or private keys. Moonraker sync below does not need SSH.

## Pull latest config from the printer



```powershell

.\scripts\sync-from-printer.ps1

```



Downloads the active `.cfg` / `.conf` files from Moonraker’s `config` folder into this repo (no SSH required).



## Files in this repo



| File | Role |

|------|------|

| `printer.cfg` | Main Klipper config (includes below) |

| `macros.cfg`, `mainsail.cfg`, `timelapse.cfg`, `tacho_macros.cfg` | Included from `printer.cfg` |

| `nitehawk-sb.cfg` | Nitehawk reference (settings merged into `printer.cfg` on printer) |

| `moonraker.conf`, `crowsnest.conf`, `sonar.conf` | Host services |

| `Voron2_Octopus_Config_default.cfg` | Voron stock reference (not synced from printer) |

| `tap_klipper_instructions.md` | Tap setup notes |

| `HARDWARE.md` | Hardware state, pin map, and wiring notes — **read before editing pins** |

| `TESTING.md` | Commissioning checklist for the Eco Turbo + SFS changes |



## Reference sources



- https://github.com/VoronDesign/Voron-Tap/tree/main

- https://github.com/VoronDesign/Voron-2/tree/Voron2.4/firmware/klipper_configurations

