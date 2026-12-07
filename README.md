# SPI power and load laboratory

What happens to a regulated voltage when its load suddenly asks for three times the current? This GF180 chip puts both sides of that experiment on one Tiny Tapeout tile. A host MCU sets the source voltage and sink current over SPI, then reads back pairs of 6-bit measurements. The entire analog circuit fits behind a digital pinout.

![Signal paths through the source, sink, measurement circuit and SPI registers](docs/powerlab-block.png)

**Start at the bench.** Clock the tile at 10 MHz, hold PERMIT low, and send `07 00` in SPI mode 0 at 500 kHz. Expect `53` in the second byte. The project chapter has the pin connections, register map, byte-by-byte startup and a load-step experiment. [Read the project chapter](docs/info.md) · [Machine-readable pinout](info.yaml)

## A load step in four numbers

Set VSET to 15 and step ISET from 8 to 24. At 3.30 V with the nominal sense resistor, that holds the target near **1.60 V** and steps the load from **25.8 to 77.3 µA**. The ideal readback is about **31 voltage counts** and **16 to 48 current counts**. Plot the measured codes to see how closely the source holds its output as the load changes.

At 10 MHz the chip publishes about **610 voltage/current pairs per second**. DRDY toggles when a pair arrives. One SPI write captures the latest pair and its sequence number for coherent readback. A sequence gap identifies missed data. The voltage sample leads the current sample by 22.4 µs.

## When the output is shorted

The voltage loop has a physical series limiter, undervoltage detection and automatic restart. The load waits for analog readiness. A separate PERMIT pin lets the host disarm both outputs even when the clock is stopped.

![Simulated output voltage after release of a 20 microsecond short and a 6 nanosecond short](docs/short-recovery.png)

These are ngspice waveforms from the extracted layout before the isolated Metal4 artwork was added. Both plots use a 1 Ω internal fault, the lowest voltage and load codes, fast devices, a 3.63 V supply and −20 °C. The left trace returns to 90% in about 1.26 µs. In the right trace, the output rises from a pre-fault 0.916 V to **1.178 V**. The different time scales explain why the MCU can follow a programmed load sweep while a nanosecond fault peak needs transient simulation.

## Layout and verification

| Item | Result |
| --- | --- |
| Project | GF26d #6804, 1×1 tile, 346.64 × 160.72 µm, zero external analog pins |
| Implementation | GF180 devices in three analog macros with guard rings, 769 digital standard cells, SPI-only readback |
| Project verification | Official GF180 precheck passed all 13 checks on hardware revision `3485d733`. The local tile LVS matched with the signed artwork present. |
| SPI activity during sampling | Post-layout simulation at 3.30 V, 25 °C, VSET 15 and ISET 16 returned **31 / 31** for voltage / current both at SPI idle and during two 500 kHz reads. Supplies and substrate were ideal in this experiment. |
| Sustained short recovery | Twelve simulated conditions with a 20 µs fault recovered to 90% in **1.26–20.25 µs**. All settled back to their pre-fault values. |

The electrical numbers are simulations and nominal design scales. Bench calibration and measured silicon results can be compared with these predictions when the chip returns. [Tiny Tapeout project](https://app.tinytapeout.com/projects/6804) · [Project checks](https://github.com/Night-Heron-code/ttgf-power-lab/actions/workflows/gds.yaml)

## A night heron in Metal4

BYH's **「我来了」** (“Here I come”) is drawn in floating Metal4 along the lower edge of the tile. The bird spans 22.50 × 14.10 µm, with the 17.28 × 4.86 µm signature on its right. The complete group spans 52.88 µm. A local rerun of the GF26d whole-chip fill script kept all the strokes clear of the Metal5 power grid and dummy fill. The closest clearances were 1.15 µm to a power strap and 2.26 µm to fill. The preview shows the resulting mask geometry.

<img src="docs/night-heron.png" width="600" alt="The Metal4 night heron with by BYH on its right after whole-chip fill">

## Design files

- [Final GDS](gds/tt_um_gf180_powerlab.gds) and [LEF abstract](lef/tt_um_gf180_powerlab.lef) for the tile.
- [Analog device netlists](analog/macros.spice) for the regulated source, current sink and ADC front end.
- [Control RTL](rtl/) and [SPI implementation and upstream license](rtl/spi_ip/). The [integration netlist](src/project.v) contains mapped digital cells and the analog macro interfaces.
- [Final Metal4 art mask](artwork/side-signature.gds) and [placement script](artwork/stamp_side_signature.py) for the unsigned tile.

## 中文导读

这是一个只带数字接口的片内电源实验室。最容易复现的实验是把电压设为约 1.60 V，再把负载从约 26 µA 加到 77 µA，观察电压读数是否下垂。两路读数来自同一个已锁存的采样对，采样时刻相差 22.4 µs。手册给出了每一帧 SPI 字节、读数换算和漏采判断。图中的纳秒过冲来自版图提取仿真，片上 ADC 的采样速度适合记录较慢的电源和负载变化。[阅读项目手册](docs/info.md)

### GF26d routing abstract

The tile exposes 43 signal pins on the top edge and nine Metal4 straps for each supply. The checked-in LEF is generated from the Metal4 conductors, port rectangles and labels in the submitted GDS. To reproduce it, install the KLayout Python module and run the following from the project root.

```sh
python tools/build_gds_lef.py gds/tt_um_gf180_powerlab.gds lef/tt_um_gf180_powerlab.lef
```

The generator checks each port for a unique label and complete conducting-metal coverage. Near the ports it preserves the actual Metal4 fanout as obstructions, including the straps at `ui_in[3]` and `uio_oe[0]`. Outputs `uo_out[1]` and `uo_out[2]` share one intentional tie-low net, driven by the same `gf180mcu_fd_sc_mcu7t5v0__tiel` cell. The data-ready output is `uo_out[0]`.

The LEF `FOREIGN` statement binds the macro to its physical GDS cell when the shuttle is assembled. Run `python test/test_lef_stream.py` to check that a wrapper referencing the macro receives its complete physical geometry. The GF26d integration regression used the routed top-level DEF, project macros and pinned LibreLane stream-out script. The original LEF reproduced 49,202 whole-chip XOR differences against the archived Magic stream. The corrected LEF produced zero differences on the same inputs.
