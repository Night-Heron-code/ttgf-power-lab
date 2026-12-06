"""Add the NH_INCOMING mask and the byline as isolated Metal4 polygons inside the reserved window."""
from pathlib import Path
import argparse
import klayout.db as db

def region(layout, layer):
    return db.Region(layout.top_cell().begin_shapes_rec(layout.layer(*layer)))

def center(mask, x, y):
    b = mask.bbox()
    return mask.moved(x - (b.left + b.right)//2, y - (b.bottom + b.top)//2)

def build(tile, bird, output):
    chip = db.Layout()
    chip.read(str(tile))
    source = db.Layout()
    source.read(str(bird))
    assert chip.dbu == source.dbu == 0.001
    art = region(source,(0,0)).merged().transformed(db.ICplxTrans(0.30,0,False,0,0))
    art = center(art,196000,65800)
    letters = db.TextGenerator.default_generator().text("by BYH",chip.dbu,6)
    # Quantize all mask edges onto the GF180 manufacturing grid.
    letters = center(letters,196000,52000).snapped(5,5)
    ink = (art + letters).merged()
    canvas = db.Region(db.Box(181000,47000,211000,77000))
    assert (ink-canvas).is_empty()
    for n in [34,35,36,38,42,40,46,41,81]:
        assert (canvas & region(chip,(n,0))).is_empty()
    chip.top_cell().shapes(chip.layer(46,0)).insert(ink)
    chip.write(str(output))
    return ink
if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for key in ['tile','bird','output']:p.add_argument(key,type=Path)
    a=p.parse_args()
    build(a.tile,a.bird,a.output)
