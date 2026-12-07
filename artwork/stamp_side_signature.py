"""Place the final floating Metal4 artwork on an unsigned GF26d power-lab tile."""
import argparse
from pathlib import Path

import klayout.db as db


def stamp(tile_path, output_path):
    layout = db.Layout()
    layout.read(str(tile_path))
    artwork = db.Layout()
    artwork.read(str(Path(__file__).with_name("side-signature.gds")))
    if layout.dbu != 0.001 or artwork.dbu != layout.dbu:
        raise ValueError("The tile and artwork must use 1 nm database units")
    tile = layout.top_cell()
    if tile.name != "tt_um_gf180_powerlab" or tile.bbox() != db.Box(0, 0, 346640, 160720):
        raise ValueError("Expected the power-lab 1x1 tile")
    layer = layout.layer(46, 0)
    mask = db.Region(artwork.top_cell().begin_shapes_rec(artwork.layer(46, 0))).merged()
    if mask.bbox() != db.Box(262200, 1100, 315080, 15200):
        raise ValueError("Unexpected artwork bounds")
    metal = db.Region(tile.begin_shapes_rec(layer)).merged()
    old_window = db.Region(db.Box(181000, 47000, 211000, 77000))
    if not (metal & old_window).is_empty():
        raise ValueError("Use the unsigned tile as input")
    if not (mask.sized(300) & metal).is_empty():
        raise ValueError("Artwork is too close to existing Metal4")
    tile.shapes(layer).insert(mask)
    layout.write(str(output_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unsigned_tile", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stamp(args.unsigned_tile, args.output)
