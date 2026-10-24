# Mega ProtoShield V3 evidence report

> Current model: see `protoshield-v3-model.md`. The former 192-pad sketch has
> been replaced by a photo-derived reference reconstruction with explicit
> confidence limits. `protoshield-v3-audit.md` records the historical audit.

## Selected board variant

This project targets the **Keyestudio KS0005 MEGA ProtoShield V3**, and the
unbranded black/yellow boards that use the same layout.  It is not the Arduino
Mega Proto Shield Rev3.  The latter is a useful reference for the Arduino Mega
header pattern only; it has a different outline and a different proto area.

All dimensions below use the component side as the front.  They are a model of
the KS0005 substrate, not a claim that every board sold as a "Mega ProtoShield
V3" is interchangeable.

## Sources and comparison

| Feature | Keyestudio KS0005 documentation | Official/product imagery | Arduino Mega Proto Shield Rev3 comparison | Confidence |
| --- | --- | --- | --- | --- |
| Selected variant | Names KS0005 and MEGA ProtoShield V3 | KS0005 product page uses the same black/yellow layout | Different, green Arduino product | High |
| Overall board size | 106 x 56 x 19 mm | Dimensioned front drawing says 106 mm x 56 mm | 101.5 mm x 53.3 mm product listing | High |
| Proto-hole pitch | Not dimensioned | Repeating grid and all headers are 0.1 in class | Arduino shield footprint uses 2.54 mm headers | Medium |
| 170-point breadboard | 10 columns x 17 rows | Product photo shows its footprint centered on the proto field | N/A | High |
| 28-pin IC land pattern | "can weld with 28PIN chip" | Pinout labels pins 1--28 | Different implementation | High |
| Headers / ICSP / reset / LEDs | Explicit feature list | Visible and labelled in pinout artwork | Mega header geometry is compatible | High |
| Exact manufactured proto copper | Says both connected and unconnected holes | Back photo is not sufficiently perpendicular/resolved to trace every net | Different topology; cannot substitute | Low |

Primary references:

1. [Keyestudio KS0005 documentation](https://docs.keyestudio.com/projects/KS0005/en/latest/docs/KS0005%20keyestudio%20MEGA%20ProtoShield%20V3%20with%20Tiny%20Breadboard.html)
2. [Keyestudio product page and product photographs](https://www.keyestudio.com/products/free-shipping-keyestudio-mega-protoshield-prototype-expansion-board-v3-for-arduinobreadboard)
3. [Keyestudio legacy wiki](https://wiki.keyestudio.com/Ks0005_keyestudio_MEGA_ProtoShield_V3_with_Tiny_Breadboard)
4. [Arduino Mega Proto Shield Rev3 reference schematic](https://www.arduino.cc/en/uploads/Main/arduino-mega-proto-Shield-reference-design.pdf)

The first three are pages from the same manufacturer; they are not independent
corroboration. The
last source is deliberately comparison-only: it must not be copied into the
KS0005 connectivity model.

## Observed fixed features

- Arduino Mega 2560 R3-compatible header pattern; all control and power pins
  are broken out.
- 2x3 ICSP header at the top-left of the front view.
- A reset pushbutton at the lower-left, plus power and D13 indicators.
- 5 V, 3.3 V, VIN, and GND breakout pads/rails, as labelled in the Keyestudio
  pinout image.
- A 28-pin SMD IC interface with associated through-hole breakout pads. A
  separate DIP-28 area has not been established.
- A central area intended for the bundled 10 x 17 (170 point) breadboard.

## What the sources do *not* prove

Neither Keyestudio nor the available distributor material provides a schematic,
CAD file, drill map, layer artwork, or a perpendicular high-resolution back
scan.  Consequently, the following must remain explicitly provisional until a
board is measured or scanned:

- exact count and boundary of every isolated proto hole;
- every internally joined proto-pad group;
- exact copper path and extent of the 5 V / GND / 3.3 V / VIN buses;
- mounting-hole count, diameters, and coordinates;
- exact SMD land geometry and reset/LED footprints;
- component-body clearance dimensions.

The existing sketch has not established physical hole locations. Unknown
electrical joins must remain unknown; leaving pads without nets does not
establish that they are isolated on the physical substrate.

## Physical validation checklist

- [ ] Measure the outline: 106.0 mm x 56.0 mm nominal.
- [ ] Confirm each mounting-hole center and finished diameter.
- [ ] Confirm all Mega-header centers against the target board.
- [ ] Count the central grid rows and columns and verify its 2.54 mm pitch.
- [ ] Confirm the 28-pin pattern's hole centers and numbering direction.
- [ ] Continuity-test every labelled power/GND rail and each connected proto
      group before using it as an electrical net.
- [ ] Photograph/scan the bare solder side square-on to establish copper joins.
- [ ] Confirm the reset, D13 LED, power LED, ICSP, and SMD-area clearances.

## Independent comparison and discrepancies

| Feature | Selected KS0005 primary evidence | Independent comparison | Resolution / confidence |
| --- | --- | --- | --- |
| Nominal dimensions | Keyestudio: 106 x 56 mm | Flux Workshop: 105 x 56 mm | Retain manufacturer nominal 106 mm; 1 mm length discrepancy unresolved pending measurement |
| Header pitch | Repeated hole pattern in both Keyestudio images | Flux Workshop: 2.54 mm pin pitch | Use 2.54 mm; high confidence for pitch, lower for absolute registration |
| General grid inventory | 316 counted positions in 14 x 32 interrupted mask | Two distinct manufacturer photographs agree, but share publisher | Medium confidence; independent physical check still needed |
| SMD area | Manufacturer 28-pin sequence and 14 lands per side in photos | Flux Workshop lists a 14-pin SMD chip | Use photographed 28-land KS0005 variant; do not substitute another revision |
| Mounting holes | No large mounting holes visible | Flux Workshop explicitly lists no mounting holes | No mounting drills copied; confirm on user's board |
| Arduino comparison dimensions | Selected KS0005 is nominally 106 x 56 mm | Arduino's store specifies 101.5 x 53.3 mm | Different substrate, not interchangeable CAD |
| Parallel header rows | KS0005 photographs show contacts/adjacent apertures with height-dependent projection | Official Arduino Eagle has parallel rows at 2.54 mm | Supports the construction hypothesis only; 46 concealed socket positions remain inferred for KS0005 |
| Copper groups | KS pinout labels supply signals and SMD fanout | Arduino Eagle describes a different prototype topology | Never transfer Arduino copper groups into the KS0005 model |

Additional references:

- [Flux Workshop KS0005 listing](https://fluxworkshop.com/collections/microcontrollers-arduino-compatible-shields/products/ccaa100026-mega-prototype-shield-keyestudio-black)
- [Arduino official Mega Proto Shield Rev3 product specifications](https://store.arduino.cc/products/arduino-mega-proto-shield-rev3-pcb)
- [Arduino official Eagle reference ZIP](https://www.arduino.cc/en/uploads/Main/arduino-mega-proto-Shield-reference-design.zip)

The official ZIP was downloaded and its XML Eagle board inspected. Its ICSP,
SMD pattern, reset location and prototype copper are demonstrably different
from KS0005. Only common Mega contact geometry is a useful comparator.
