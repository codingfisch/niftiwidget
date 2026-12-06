# python tests/smoke_test.py: the installed package has its viewer and turns images into NIfTI bytes
import struct

import numpy as np

import niftiwidget as nw
from niftiwidget import NiftiWidget, to_nifti

static = nw._STATIC
wasm = (static / 'niftiview.wasm').read_bytes()
assert wasm[:4] == b'\0asm', 'niftiview.wasm is not a wasm module'
print('viewer:', (static / 'SOURCE').read_text().strip())

# the widget's module: viewer.mjs (createViewer not exported) and widget.js (its default export)
w = NiftiWidget(np.zeros((4, 5, 6), bool), height=300, cmap='hot')
assert 'function createViewer' in w._esm and 'export function createViewer' not in w._esm
assert w._esm.rstrip().endswith('export default { render };')
assert w._wasm == wasm and w.height == 300 and w.options == {'cmap': 'hot'}
w.add_overlay(np.ones((4, 5, 6), np.uint8), atlas=True)
w.add_image(np.zeros((4, 5, 6)))
assert len(w._images) == 2 and w._overlays[0]['atlas']

# to_nifti: the header fields the viewer reads
a = np.arange(24, dtype=np.int16).reshape(2, 3, 4)
affine = np.diag([2., 3., 4., 1.]); affine[:3, 3] = [1, 2, 3]
b = to_nifti(a, affine)
assert struct.unpack_from('<i', b, 0)[0] == 348 and b[344:348] == b'n+1\0'
assert struct.unpack_from('<8h', b, 40)[:4] == (3, 2, 3, 4)
assert struct.unpack_from('<2h', b, 70) == (4, 16)  # int16
assert struct.unpack_from('<4f', b, 76)[1:] == (2, 3, 4)
assert np.allclose(np.array(struct.unpack_from('<12f', b, 280)).reshape(3, 4), affine[:3])
vox = int(struct.unpack_from('<f', b, 108)[0])
assert np.array_equal(np.frombuffer(b[vox:], '<i2').reshape(4, 3, 2).T, a)  # Fortran order
print('smoke test ok')
