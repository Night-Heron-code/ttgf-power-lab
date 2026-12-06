## How it works

This tile is a power-supply experiment with its own instruments. An MCU sets a voltage, applies a programmable current load, and reads back what happened to both quantities. For example, hold the voltage setting fixed, triple the load, and plot the measured voltage against measured current. All analog connections are on the die. The board carries only clock, reset and digital I/O.

![Signal paths from the host to the source and load, and back through the ADC.](powerlab-block.png)

The voltage loop senses the internal output node VTEST after a series limiter. The current loop adjusts a sink transistor until the drop across its nominal 4 kΩ resistor reaches the programmed reference. The ADC selects either VTEST or that resistor's voltage, VSENSE. The current channel measures the load branch. The output bleed, analog bias circuits and digital logic draw additional current outside that measurement.

### Settings and readback

Both settings use 5 bits (0 to 31). Each measurement uses 6 bits (0 to 63). At nominal 3.30 V supply, the ideal design scales are as follows.

| Quantity | Ideal transfer | Example at 3.30 V |
| --- | --- | --- |
| Voltage setting | VDD × (16 + VSET) / 64 | Code 0: 0.825 V. Code 31: 2.423 V. |
| Load setting | VDD × ISET / (256 × Rsense) | About 3.22 µA per step, up to 99.9 µA. |
| Voltage readback | V code × VDD / 64 | About 51.6 mV per count. |
| Current readback | I code × VDD / (512 × Rsense) | About 1.61 µA per count. |

These conversions use the ADC bin's lower threshold and nominal resistor value. Supply voltage, resistance, loop headroom and comparator offset affect the physical result. A zero voltage setting still requests a regulated voltage. Use the control register or PERMIT to turn the source off. Store the raw codes alongside any converted values.

### Protection and recovery

PERMIT is an independent active-high input. Pulling it low disarms the source and load even if the core clock has stopped. Re-arming requires PERMIT high and a fresh keyed control write. With the core running at 10 MHz, the 20-bit watchdog disarms the outputs after about 104.86 ms without a control-register refresh. Setpoint writes and SPI reads do not refresh it.

During sustained undervoltage, the analog circuit limits current. A recovery path restarts the voltage loop and delays the load until the source is ready. The status bits expose the synchronized undervoltage and recovery indications while the source is enabled.

![Extracted-layout simulations comparing recovery after a sustained short and a nanosecond short.](short-recovery.png)

The two plots use the same simulated operating point and different time units. In the 20 µs case the output recovered to 90% in about 1.26 µs. The 6 ns fault released before the shutdown path fully responded. Its peak was 1.178 V from a pre-fault level of 0.916 V. Across twelve 20 µs fault simulations the 90% recovery time ranged from 1.26 to 20.25 µs, with no positive overshoot relative to the pre-fault voltage. The 1 Ohm short was applied to an internal node in simulation. The MCU can exercise programmed load steps on the board.

## How to test

### First SPI transaction

Select the tile. Keep PERMIT low and CS_N high during reset, and run the core clock at 10 MHz through reset and normal operation. Start with a 500 kHz SPI clock, mode 0 (idle low), MSB first. Hold CS_N low across both bytes. Allow at least 1 µs from CS_N falling to the first clock, after the last clock before releasing CS_N, and with CS_N high between frames. These are the tested host timings.

| Tile pin | MCU connection |
| --- | --- |
| ui[0], ui[1], ui[2] | CS_N, SCLK, MOSI, all driven by the MCU |
| ui[3] | PERMIT, driven by an independent MCU GPIO |
| uio[0] | MISO, received by the MCU. The tile releases it when deselected by CS_N. |
| uo[0] | DRDY, toggles on every published pair. Observe both edges. |

Each transaction is exactly two bytes. Byte 1 is the register address for a read, or 0x80 plus the address for a write. Byte 2 carries write data or clocks out the read result. Hex bytes `07 00` should return `53` in the second byte even with PERMIT low. This identifies the SPI path before energizing the analog circuit.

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

Use a Tiny Tapeout GF-compatible board and a 3.3 V logic MCU or SPI adapter with common ground. Supply clock and reset from the board or test controller. DRDY can use an interrupt or GPIO polling. The source, load and sense resistor are already connected internally.
