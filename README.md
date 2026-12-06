# SPI power and load laboratory

A 1×1 Tiny Tapeout GF180 laboratory containing a programmable voltage source, a current sink and a two-channel 6-bit SAR readout. The MCU controls the lab through SPI. BYH's night heron and the signature `by BYH` occupy the reserved Metal4 window.

![Night heron and byline, rendered from the mask polygons](docs/night-heron.png)

[Pinout](info.yaml) · [SPI protocol and bench test](docs/info.md) · [Project GDS](gds/tt_um_gf180_powerlab.gds) · [LEF](lef/tt_um_gf180_powerlab.lef)

The custom-GDS workflow packages the checked-in layout and runs Tiny Tapeout's GF180 precheck. The Verilog integration netlist contains the implemented digital gates and black-box interfaces for the analog macros. Their device-level netlists are in [analog/macros.spice](analog/macros.spice). The original artwork and the geometry generator are in [artwork](artwork). The SPI RTL includes the upstream license in [rtl/spi_ip](rtl/spi_ip).
