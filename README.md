# IS_P232-TEMPOMAT

A DIY cruise control module for a manual-converted Lexus IS200, built around an ESP32.

> **Status:** hardware v1.0 is finished (schematic, PCB, BOM). The firmware is **not written yet**, and nothing has been tested in a car.
>
> **Safety:** this project emulates the accelerator pedal signals of a drive-by-wire engine. A mistake can cause unintended acceleration. Bench-test everything first, keep the hardware brake release intact, and use it at your own risk (see [LICENSE](LICENSE)).

## Background

The car is a 1999 pre-facelift **Lexus IS200** (1G-FE, early ETCS-i drive-by-wire) that was converted from automatic to a **J160 6-speed manual**. It runs a **manual ECU on the automatic wiring harness**. The manual ECU has no cruise control, and combining the automatic and manual ECUs was investigated and rejected as not feasible.

## How it works

The box sits between the accelerator pedal sensor (APPS) and the ECU and emulates the two pedal signals, **VPA** and **VPA2**, while cruise is active.

- **Resting state, or box unpowered:** a DPDT relay passes the real pedal straight through to the ECU.
- **Cruise engaged:** the relay switches and the ECU receives the outputs of a dual DAC. A PI loop uses the vehicle speed signal to set a virtual pedal position.
- **Override:** while cruising, output = max(pedal, cruise), so pressing the gas to overtake works.
- **Brake:** the relay coil is fed from the brake switch **NC contact (ST1−)**, so braking drops the relay in hardware, independent of the software.
- **Controls:** the factory steering-column cruise stalk (CCS resistor ladder). The dash CRUISE lamp does not work, because it is bus-driven.
- **No new wires** in the engine bay or through the firewall. All connections are made at the ECU plugs by de-pinning or tapping existing wires. The harness is never cut and every change is reversible.
- **No clutch switch.** Rule for the driver: press CANCEL or the brake before clutching.

VPA and VPA2 must always stay consistent with each other. An inconsistent pair sets P1120/P1121 and puts the ECU in cable limp mode, so the firmware has to follow the measured VPA→VPA2 curve of the real pedal.

## Hardware

| Part | Function |
|---|---|
| ESP32-D1-MINI (MH-ET LIVE MiniKit layout) | controller, only the inner 2×10 header rows are used |
| MCP4922 | dual 12-bit SPI DAC, supplied and referenced from the ECU's VC, so the output is ratiometric and can never exceed VC |
| 74HCT125 | 3.3 V → 5 V level shifter for the DAC SPI lines |
| ADS1115 module | measures VPA, VPA2, VC and E2 (±4.096 V range) |
| LM393 | conditions the speed (SPD) and brake lamp (STP) signals: high impedance, works with square and sine waves |
| Omron G5V-2 (12 V) | DPDT relay, pedal ↔ DAC |
| BC337-40 | relay driver |
| TRACO TSR1-2450 | 12 V → 5 V supply, with series Schottky diode and a P6SMB24CA TVS |

Design decisions that deviate from earlier drafts: no op-amp buffer after the DAC (the MCP4922 output is already buffered, 220 Ω series resistors are enough), no 4.70 V clamp (4.7 V is already full throttle, so it protected nothing), and no optocouplers (the LM393 does the job).

### Connectors (Molex Micro-Fit 3.0, 90° PCB headers)

**X1, 6-pin 43045-0600: pedal signals (ECU plug E5)**

| Pin | Signal |
|---|---|
| 1 | VPA in, from the pedal/harness (de-pinned from E5-15) |
| 2 | VPA2 in (de-pinned from E5-16) |
| 3 | VPA out, to the ECU (new terminal into E5-15) |
| 4 | VPA2 out (new terminal into E5-16) |
| 5 | VC (E5-2) |
| 6 | E2 (E5-18) |

**X2, 8-pin 43045-0800: 12 V side**

| Pin | Signal |
|---|---|
| 1 | +B (E2-16, via a 1 A inline fuse) |
| 2 | GND (E1 / E5-17) |
| 3 | ST1− (E3-12, brake switch NC contact) |
| 4 | STP (E3-6, brake lamp) |
| 5 | CCS (E3-22, cruise stalk) |
| 6 | SPD (E3-28, vehicle speed) |
| 7, 8 | free |

For driving without the box, use a **bypass plug**: a 43020-0600 housing with pins **1–3 and 2–4 jumpered**. Without the box and without the bypass plug the ECU gets no pedal signal and goes into limp mode.

### ESP32 pin map

| GPIO | Function |
|---|---|
| 26 | RELAY, through 1 k into the BC337 base with a 100 k pull-down (relay stays off during boot/reset) |
| 18 / 23 / 19 | SPI SCK / MOSI / CS → 74HCT125 → MCP4922 |
| 21 / 22 | I2C SDA / SCL → ADS1115 (address 0x48) |
| 36 | CCS ADC (1 k pull-up to 3.3 V, 100 k series, 100 nF) |
| 17 | SPD_OUT from the LM393 (open collector, **enable the internal pull-up**) |
| 16 | STP_OUT from the LM393 (open collector, **enable the internal pull-up**) |

ADS1115 channels: A0 = VPA/2, A1 = VPA2/2, A2 = VC/2, A3 = E2.

### Cruise stalk

Resistance at the switch connector: RES/ACC 220–260 Ω, SET/COAST 600–660 Ω, CANCEL 1500–1600 Ω, MAIN = short, neutral = open. With the 1 k pull-up to 3.3 V this reads about 0.6 / 1.3 / 2.0 / 0 / 3.3 V.

## Firmware requirements (not implemented yet)

- MCP4922: unbuffered VREF (BUF=0), gain 1× (GA=1), LDAC low, SHDN high. With VREF = VC: `code = ratio × 4096`, `ratio = V_target / VC`, both measured by the ADS1115.
- Learn the VPA→VPA2 curve from the real pedal and always output a consistent pair.
- **Bumpless engage:** set the DAC to the current pedal value before energising the relay.
- **Override:** output = max(pedal, cruise).
- **Ramp limit** on rising output and a configurable upper throttle limit.
- **Trip immediately (relay off)** on: STP active, speed signal lost, VPA/VPA2 implausible, CANCEL or MAIN/OFF pressed, output at the upper limit while speed keeps dropping (clutch pressed or hill too steep), watchdog.
- Task/RTC watchdog, so a hung CPU resets and releases the relay.
- Speed from the SPD pulses (PCNT), calibrated in pulses/km against GPS. Bluetooth logging is planned.

## Test plan

1. **Bench:** a pot simulates the pedal, a signal generator or a second ESP32 simulates the speed signal. Check relay switching, override and every trip condition.
2. **Car, engine off, ignition on:** scope the ECU input while the relay switches, then read the DTCs.
3. **Idle:** same checks, plus the throttle override.
4. **Empty road, with a passenger and logging:** trips first (brake, CANCEL, deceleration protection), then PI tuning on a flat road, then uphill and downhill.

## Repository layout

| Path | Content |
|---|---|
| `netlist.py` | single source of truth for the circuit: parts, values, nets |
| `build.py` | part placement + nets → KiCad board (`tempomat.kicad_pcb`) |
| `check.py` | courtyard overlap and board-edge check, placement PNG |
| `router.py`, `make_routed.py` | custom grid A* router with rip-up, GND planes, stitching vias |
| `silk.py` | silkscreen texts and outlines |
| `render.py` | readable PNG render of a board |
| `schematic.py` | schematic drawing (schemdraw, net-label style) generated from `netlist.py` |
| `lib.pretty/` | custom KiCad footprint for the ESP32 (inner rows only) |
| `out/` | finished outputs: KiCad board, JLCPCB Gerber zip (`*_gerber_JLCPCB.zip`), schematic (`*_schematic.pdf/png`), assembly drawing (`*_assembly.pdf`), PCB images (`*_PCB_*.png`), BOM cart file |
| `CLAUDE.md` | detailed project notes (car/ECU facts, design rationale, open items) |

### PCB

100 × 64 mm, 2 layers. B.Cu is an almost solid GND plane, signals run on F.Cu with a GND pour and stitching vias, with a copper keep-out under the ESP32 antenna. Tracks 0.3 mm (signal) and 0.5–0.6 mm (power), 0.25 mm clearance, 0.8/0.4 mm vias. All parts are through-hole except the SMB TVS. KiCad 7 DRC: 0 unconnected, 0 clearance errors.

### Regenerating the board

Needs KiCad 7 (`kicad-cli`, `pcbnew` Python module) and Python with numpy, scipy, matplotlib (and `schemdraw` for the schematic). The scripts were developed on Ubuntu with `apt install kicad kicad-footprints kicad-symbols`.

```sh
python3 build.py              # placement + nets from netlist.py -> tempomat.kicad_pcb
python3 check.py              # courtyard overlap / out-of-board check
python3 make_routed.py        # router + GND planes + silk -> tempomat_routed.kicad_pcb
python3 render.py tempomat_routed.kicad_pcb routed.png
python3 schematic.py          # -> schematic.svg (or: schematic.py out.png / out.pdf)
kicad-cli pcb export gerbers -o gerber/ --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask tempomat_routed.kicad_pcb
kicad-cli pcb export drill -o gerber/ --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th tempomat_routed.kicad_pcb
```

The router is deterministic and takes about 15 s per run.

## Bill of materials

`out/hestore_rendeles.xml` is a cart import file for the Hungarian shop HESTORE (cart → export/import, multiplier 1) for exactly one unit, about 13k HUF net. Not included: the 1 A inline fuse and holder, the enclosure, and the ECU terminals (the terminal type must be identified on the car first).

## Open items

1. Verify the ESP32 board pinout against the received board (inner rows: left RST, IO36, IO26, IO18, IO19, IO23, IO5, 3V3, IO13, SD3; right TX, RX, IO22, IO21, IO17, IO16, GND, 5V, TD0, SD0; USB end towards the PCB edge).
2. Verify the ADS1115-M header order (VDD, GND, SCL, SDA, ADDR, ALRT, A0–A3, pin 1 = VDD at the top of the PCB).
3. Measure on the car: APPS curve (VPA vs VPA2 in XY mode, plus VC and E2), SPD waveform/level and pulses/km, stalk resistances, ST1−/STP levels, ECU terminal type. Note that the ECU pinout drawings are ECU-side views; the harness plug is their mirror image.
4. Write the firmware (ESP-IDF or Arduino).

## Car notes

See [docs/car-notes.md](docs/car-notes.md): whether the box can speed up ETCS-i throttle response, a diagnosis plan for the intermittent P1126 (magnetic clutch) at start-up, and Toyota connector part numbers (throttle body, ECU plugs, fog lights).

## Sources

- Lexus IS200 service manual RM684E and wiring diagram EWD452E.
- Similar project with a relay bypass and a 4.70 V ceiling: <https://github.com/rimidalv333/lexus-is200-dossier>

## License

Apache License 2.0, see [LICENSE](LICENSE).
