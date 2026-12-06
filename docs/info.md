## How it works

A regulated source drives a programmable current sink on the same die. A 6-bit successive-approximation ADC samples the source voltage and the load current in sequence. SPI exposes the latest sample pair, an 8-bit sequence number and protection status. All analog signals stay inside the tile.

The source has a physical series limiter. A sustained undervoltage engages automatic restart, with the load held off during recovery. In post-layout simulations, a 20 µs, 1 Ω short cleared without overshoot in the twelve tested cases. Recovery to 90% of the pre-fault voltage took 1.26 to 20.25 µs. At the low voltage setting, a 6 ns short in the fast, cold, light-load case produced a 262 mV overshoot. These are simulated values.

## How to test

Supply a 10 MHz core clock and reset the tile. Use SPI mode 0, MSB first. Start with a 500 kHz SPI clock. Pull CS low for exactly two bytes and raise it between transactions. The first byte contains the register address, with bit 7 set for a write. The second byte carries the data. For a read, send a dummy zero and take the response on MISO in the second byte.

1. Read register 7 with `07 00`. Expect `53` hex.
2. Write `81 0F` then `82 10` to commit voltage code 15 and current code 16. Both codes range from 0 to 31.
3. Raise PERMIT, then write `80 A7` to enable the source, load and sampling. Refresh the control word well within the 104.86 ms watchdog interval at 10 MHz. Dropping PERMIT immediately disarms the source and load.
4. On either edge of DRDY, write `84 00` to capture the latest pair. Read registers 4, 5 and 6 for the sequence number, voltage code and current code. At 10 MHz a pair is published about 610 times per second. The channels are sampled 22.4 µs apart.
5. Write `80 00` to shut down. Register 3 exposes ADC busy and valid flags on bits 0 and 1, source and load requests gated by the hardware permit on bits 2 and 3, undervoltage on bit 4, and recovery in progress on bit 5.

## External hardware

Use an MCU with SPI and a GPIO for PERMIT. DRDY can be polled or connected to an interrupt input. All source and load connections are on chip.
