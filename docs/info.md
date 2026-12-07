## How it works

Set a voltage, change the load, and measure how well the source holds its output. The MCU controls the experiment over SPI. Both analog nodes stay inside the tile.

![Source, load and readback paths.](powerlab-block.png)

The voltage loop senses VTEST after a series limiter. The current loop adjusts a sink transistor until the drop across its nominal 4 kΩ resistor reaches the programmed reference. The ADC measures VTEST or the sense voltage, VSENSE. The latter gives the load-branch current. The bleed, bias and digital circuits draw additional current outside the sense resistor.

### Settings and readback

| Quantity | Ideal scale | At 3.30 V |
| --- | --- | --- |
| VSET, 0–31 | VDD × (16 + VSET) / 64 | 0.825 to 2.423 V |
| ISET, 0–31 | VDD × ISET / (256 × Rsense) | 3.22 µA/step, up to 99.9 µA |
| Voltage ADC, 0–63 | VDD / 64 per count | 51.6 mV/count |
| Current ADC, 0–63 | VDD / (512 × Rsense) per count | 1.61 µA/count |

Multiply each raw ADC code by its scale for the nominal lower edge of its bin. Supply, resistance, headroom and offset affect accuracy. VSET zero still requests a regulated voltage. Use the control word or PERMIT to turn the source off.

### Protection and recovery

PERMIT is an independent active-high input. Pulling it low disarms the source and load even if the core clock has stopped. Re-arming requires PERMIT high and a fresh keyed control write. With the core running at 10 MHz, the 20-bit watchdog disarms the outputs after about 104.86 ms without a control-register refresh. Setpoint writes and SPI reads do not refresh it.

During sustained undervoltage, the analog circuit limits current. A recovery path restarts the voltage loop and delays the load until the source is ready. The status bits expose the synchronized undervoltage and recovery indications while the source is enabled.

![Extracted-layout simulations comparing recovery after a sustained short and a nanosecond short.](short-recovery.png)

At this simulated operating point the 20 µs fault recovers to 90% in 1.26 µs. The 6 ns fault releases before shutdown fully engages, giving a 1.178 V peak from 0.916 V. Across twelve simulated 20 µs faults, 90% recovery took 1.26–20.25 µs with no positive overshoot above the pre-fault level. The 1 Ω short is a simulation fixture. On the board, use programmable load steps.

## How to test

### First SPI transaction

Select the tile, start the 10 MHz core clock, and reset with PERMIT low and CS_N high. Use 500 kHz SPI, mode 0, MSB first. Hold CS_N low across both bytes. The tested timing includes 1 µs before the first clock, 1 µs after the last clock and at least 1 µs with CS_N high between frames.

Connect MCU chip select, clock and MOSI to ui[0], ui[1] and ui[2]. Drive PERMIT on ui[3]. Read MISO on uio[0] (released when CS_N is high) and DRDY on uo[0].

Send the address for reads or 0x80 plus the address for writes. Byte 2 carries the data. With PERMIT low, send `07 00`: the second byte should return `53` hex, identifying the chip before the source is armed.

### Register map

| Address | On read | On write |
| --- | --- | --- |
| 0x00 | Requested source, load and sampling enables in bits 0, 1 and 2 | 0xA0 plus enable bits. 0xA7 enables all three and refreshes the watchdog. 0x00 shuts down. |
| 0x01 | Staged 5-bit voltage setting | Stage VSET. |
| 0x02 | Committed 5-bit current setting | Commit staged VSET and new ISET together. |
| 0x03 | Status bits listed below | Reserved. |
| 0x04 | Snapshot sequence, modulo 256 | Any value copies the latest complete pair and its sequence into a snapshot. |
| 0x05 | Snapshot voltage, bits 5 to 0 | Reserved. |
| 0x06 | Snapshot current, bits 5 to 0 | Reserved. |
| 0x07 | Device ID, 0x53 | Reserved. |

Status bit 0 means ADC busy and bit 1 means at least one valid pair has been published since reset. Bits 2 and 3 show digital source and load enables after arming and PERMIT gating. Bit 4 signals undervoltage and bit 5 signals that the source is waiting for analog readiness. For example, bit 3 can be high while recovery still holds the physical load off. Bits 6 and 7 read zero.

### Experiment: step the load at fixed voltage

1. With PERMIT low, send `81 0F` to stage voltage code 15, then `82 08` to commit it with current code 8. Raise PERMIT and send `80 A7`. At nominal supply and resistance the targets are about 1.60 V and 25.8 µA.
2. On each DRDY transition, send four separate frames: `84 00`, `04 00`, `05 00`, `06 00`. Save a host timestamp, the sequence byte, the voltage code and the current code. The snapshot keeps both readings from the same conversion pair while SPI clocks them out.
3. After collecting several pairs, send `82 18` to request current code 24, about 77.3 µA, at the same voltage. Record more pairs. In the ideal transfer, the current reading moves from about 16 to 48 counts while the voltage stays near 31 counts. Mark the first pair after the write because its channels can straddle the step.
4. Refresh `80 A7` periodically while enabled, for example every 40 ms. At the end send `80 00` and pull PERMIT low. To plot the response, use time on the horizontal axis and keep separate voltage and current scales.

At 10 MHz, one pair is published every 16,384 core cycles (1.6384 ms, about 610 pairs/s). Current is sampled 22.4 µs after voltage. There is one latest pair and one snapshot. A sequence increment of two indicates a missed pair if fewer than 256 pairs elapsed between snapshots. The nanosecond-scale peak in the simulation figure is much faster than the on-chip sampling interval.

## External hardware

Use a Tiny Tapeout GF-compatible board and a 3.3 V logic MCU or SPI adapter with common ground. Supply clock and reset from the board or test controller. DRDY can use an interrupt or GPIO polling.

### Silicon artwork

A 22.50 µm wide night heron and the signature `by BYH` sit side by side in Metal4 along the lower tile edge. In the local GF26d whole-chip layout after metal fill, the top-metal supply straps and fill leave both outlines clear.
