"""Generate the GF26d macro abstract from the signed-off GDS (requires klayout.db)."""
from collections import defaultdict
from pathlib import Path
import argparse
import hashlib

import klayout.db as db


def pin_spec():
    signals = {"clk": "INPUT", "ena": "INPUT", "rst_n": "INPUT"}
    for name, direction in (("ui_in", "INPUT"), ("uio_in", "INPUT"),
                            ("uo_out", "OUTPUT"), ("uio_out", "OUTPUT"), ("uio_oe", "OUTPUT")):
        signals.update({f"{name}[{i}]": direction for i in range(8)})
    return signals


def format_box(box):
    return "      RECT " + " ".join(f"{v / 1000:.3f}" for v in
        (box.left, box.bottom, box.right, box.top)) + " ;"


def generate(gds, dest):
    layout = db.Layout()
    layout.read(str(gds))
    top = layout.top_cell()
    if top.name != "tt_um_gf180_powerlab" or layout.dbu != 0.001:
        raise ValueError("Unexpected top cell or database unit")
    die = top.bbox()
    if die != db.Box(0, 0, 346640, 160720):
        raise ValueError(f"Unexpected 1x1 tile bounds: {die}")
    mark = list(top.shapes(layout.layer(46, 10)).each())
    boxes = [s.box for s in mark if s.is_box()]
    labels = [s.text for s in mark if s.is_text()]
    m4 = db.Region(top.begin_shapes_rec(layout.layer(46, 0))).merged()
    pins = defaultdict(list)
    pad_area = db.Region()
    if len(labels) != len(boxes) or len(boxes) != 61:
        raise ValueError("Expected 43 signals and 18 supply port rectangles")
    for b in boxes:
        names = [label.string for label in labels if b.contains(label.trans.disp)]
        if len(names) != 1 or not (db.Region(b) - m4).is_empty():
            raise ValueError(f"Unlabelled, ambiguous or missing Metal4 at {b}: {names}")
        if not (db.Region(b) & pad_area).is_empty():
            raise ValueError(f"Overlapping port markers at {b}")
        pins[names[0]].append(b)
        pad_area.insert(b)

    directions = pin_spec()
    supplies = {"VGND": "GROUND", "VPWR": "POWER"}
    if set(pins) != set(directions) | set(supplies):
        raise ValueError("GDS terminal names differ from the Tiny Tapeout interface")
    for n in directions:
        if len(pins[n]) != 1 or pins[n][0].top != die.top:
            raise ValueError(f"Invalid top-edge terminal {n}")
    for n in supplies:
        if len(pins[n]) != 9:
            raise ValueError(f"Missing Metal4 strap on {n}")

    lines = ['VERSION 5.8 ;', 'BUSBITCHARS "[]" ;', 'DIVIDERCHAR "/" ;',
             f'MACRO {top.name}', '  CLASS BLOCK ;', f'  FOREIGN {top.name} 0 0 ;',
             '  ORIGIN 0 0 ;',
             '  SIZE 346.640 BY 160.720 ;', '  SYMMETRY X Y ;']
    for name in sorted(pins):
        lines += [f'  PIN {name}', f'    DIRECTION {directions.get(name, "INOUT")} ;',
                  f'    USE {supplies.get(name, "SIGNAL")} ;']
        for box in sorted(pins[name], key=lambda b: (b.left, b.bottom)):
            lines.extend(['    PORT', '      LAYER Metal4 ;', format_box(box), '    END'])
        lines.append(f'  END {name}')

    # Keep the interior private. In each pin neighbourhood model only real
    # non-port Metal4, including the shared tie-low strap and signal fanout.
    interior = db.Region(die) - pad_area.sized(1500)
    obs = (interior | (m4 - pad_area)).merged()
    lines.append('  OBS')
    for layer in ('Metal1', 'Metal2', 'Metal3'):
        lines.extend([f'    LAYER {layer} ;', format_box(die)])
    lines.append('    LAYER Metal4 ;')
    reconstructed = db.Region()
    for polygon in obs.decompose_trapezoids_to_region().each():
        b = polygon.bbox()
        if polygon.area() != b.area():
            raise ValueError(f"Nonrectangular obstruction: {polygon}")
        lines.append(format_box(b))
        reconstructed.insert(b)
    if not (reconstructed ^ obs).is_empty() or not (reconstructed & pad_area).is_empty():
        raise ValueError("Rectangle representation changed the obstruction geometry")
    if not (m4 - (reconstructed | pad_area)).is_empty():
        raise ValueError("An unmodelled Metal4 conductor would be exposed")
    lines.extend(['  END', f'END {top.name}', 'END LIBRARY', ''])
    dest.write_bytes('\n'.join(lines).encode('ascii'))
    print(f"{len(pins)} terminals, {len(boxes)} ports, {reconstructed.count()} Metal4 OBS rectangles")
    print('GDS sha256', hashlib.sha256(gds.read_bytes()).hexdigest())
    print('LEF sha256', hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds", type=Path)
    parser.add_argument("lef", type=Path)
    args = parser.parse_args()
    generate(args.gds, args.lef)
