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
    # Lay out separate upper- and lowercase glyphs. KLayout's default
    # mask font maps lowercase characters onto uppercase outlines.
    # Coordinates are in 600 nm strokes. The open counters in the two
    # lowercase glyphs have full-width stems through every corner.
    def stroke(x0,y0,x1,y1):
        return db.Region(db.Box(600*x0,600*y0,600*x1,600*y1))
    lower_b = stroke(0,0,1,7) + (stroke(0,0,5,5) - stroke(1,1,4,4))
    lower_y = (stroke(6,2,7,5) + stroke(6,1,11,2) + stroke(10,-2,11,5)
               + stroke(7,-2,11,-1))
    upper = db.TextGenerator.default_generator().text("BYH",chip.dbu,6)
    upper = upper.moved(9000-upper.bbox().left,-upper.bbox().bottom)
    letters = (lower_b+lower_y+upper).merged()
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
