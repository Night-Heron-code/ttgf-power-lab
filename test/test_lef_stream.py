"""Check that the GF26d LEF resolves to the submitted GDS during stream-out."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import klayout.db as db


ROOT = Path(__file__).resolve().parents[1]
MACRO = "tt_um_gf180_powerlab"


class LefStreamTest(unittest.TestCase):
    def test_wrapper_references_physical_tile(self):
        gds = ROOT / "gds" / f"{MACRO}.gds"
        lef = ROOT / "lef" / f"{MACRO}.lef"
        reference = db.Layout()
        reference.read(str(gds))
        layout = db.Layout()
        options = db.LoadLayoutOptions()
        options.cell_conflict_resolution = db.LoadLayoutOptions.RenameCell
        options.lefdef_config.read_lef_with_def = False
        options.lefdef_config.lef_files = [str(lef)]
        with TemporaryDirectory() as directory:
            definition = Path(directory) / "wrapper.def"
            definition.write_text(
                'VERSION 5.8 ;\nDIVIDERCHAR "/" ;\nBUSBITCHARS "[]" ;\n'
                'DESIGN wrapper ;\nUNITS DISTANCE MICRONS 1000 ;\n'
                'DIEAREA ( 0 0 ) ( 400000 200000 ) ;\nCOMPONENTS 1 ;\n'
                f'- tile {MACRO} + FIXED ( 0 0 ) N ;\nEND COMPONENTS\nEND DESIGN\n',
                encoding="ascii",
            )
            layout.read(str(definition), options)
        wrapper = layout.cell("wrapper")
        for cell in list(layout.each_cell()):
            if cell != wrapper and not cell.name.startswith("VIA"):
                cell.clear()
        layout.read(str(gds), options)
        instances = list(wrapper.each_inst())
        self.assertEqual(len(instances), 1)
        tile = instances[0].cell
        self.assertEqual(tile.name, MACRO)
        self.assertEqual(tile.bbox(), reference.top_cell().bbox())
        self.assertGreater(tile.bbox().area(), 0)
        for layer in reference.layer_infos():
            with self.subTest(layer=layer.to_s()):
                expected = db.Region(reference.top_cell().begin_shapes_rec(reference.layer(layer)))
                actual = db.Region(tile.begin_shapes_rec(layout.layer(layer)))
                self.assertEqual((actual ^ expected).merged().count(), 0)


if __name__ == "__main__":
    unittest.main()
