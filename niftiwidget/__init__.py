"""NiftiWidget: the NiftiView app as a Jupyter widget.

The whole viewer (sidebar, layouts, colormaps, overlays, export...) runs in the browser: the app's
niftiview.wasm and its platform layer viewer.mjs (both from niftiview-app, see static/SOURCE),
embedded by static/widget.js. Python only sends image bytes and options.
"""
import os
import struct
from pathlib import Path

import anywidget
import numpy as np
import traitlets

__all__ = ['NiftiWidget', 'to_nifti']
__version__ = '0.1.0.dev0'

_STATIC = Path(__file__).parent / 'static'


# one module: viewer.mjs (its createViewer in scope, not exported) and the widget
def _bundle():
    viewer = (_STATIC / 'viewer.mjs').read_text()
    viewer = viewer.replace('export function createViewer', 'function createViewer', 1)
    return viewer + '\n' + (_STATIC / 'widget.js').read_text()


class NiftiWidget(anywidget.AnyWidget):
    """`images`: one image or a list (a grid). An image is a path (any format the viewer reads:
    .nii, .nii.gz, .nii.zst, ...), a NumPy array or a nibabel image. `overlays`: images drawn over
    every image of the grid. `options`: viewer settings as in the app's config (cmap, crosshair,
    coord_sys, radiological, sidebar, ...). Without images the template ch2 is shown."""
    _esm = _bundle()
    _wasm = traitlets.Bytes().tag(sync=True)
    _images = traitlets.List().tag(sync=True)  # [{name, data}]
    _overlays = traitlets.List().tag(sync=True)  # [{name, data, atlas}]
    options = traitlets.Dict().tag(sync=True)
    height = traitlets.Int(500).tag(sync=True)

    def __init__(self, images=None, overlays=(), height=500, **options):
        super().__init__(_wasm=(_STATIC / 'niftiview.wasm').read_bytes(), height=height,
                         options=options)
        if images is not None:
            self.show(images)
        for o in overlays:
            self.add_overlay(o)

    def show(self, images):
        """Replace what is shown by `images` (one image or a list); the overlays are removed."""
        images = images if isinstance(images, list) else [images]
        entries = [_entry(im, f'image{i}') for i, im in enumerate(images)]
        with self.hold_sync():
            self._overlays = []
            self._images = entries

    def add_image(self, image, name=None):
        """Add an image to the grid."""
        self._images = [*self._images, _entry(image, name or f'image{len(self._images)}')]

    def add_overlay(self, image, atlas=False, name=None):
        """Draw `image` over every image of the grid; `atlas`: one colour per label value."""
        e = _entry(image, name or f'overlay{len(self._overlays)}')
        self._overlays = [*self._overlays, {**e, 'atlas': bool(atlas)}]

    def clear_overlays(self):
        self._overlays = []

    def set_options(self, **options):
        """Change viewer settings, e.g. `w.set_options(cmap='hot', crosshair=True)`."""
        self.options = {**self.options, **options}


def _entry(src, default_name):
    if isinstance(src, (str, os.PathLike)):
        path = Path(src)
        return {'name': path.name, 'data': path.read_bytes()}
    if hasattr(src, 'dataobj') and hasattr(src, 'affine'):  # nibabel
        name = Path(src.get_filename()).name if src.get_filename() else default_name + '.nii'
        return {'name': name, 'data': to_nifti(np.asanyarray(src.dataobj), src.affine)}
    if isinstance(src, np.ndarray):
        return {'name': default_name + '.nii', 'data': to_nifti(src)}
    raise TypeError(f'not an image: {type(src).__name__} (a path, NumPy array or nibabel image)')


# NIfTI-1 datatype codes
_DTYPES = {np.uint8: 2, np.int16: 4, np.int32: 8, np.float32: 16, np.float64: 64, np.int8: 256,
           np.uint16: 512, np.uint32: 768, np.int64: 1024, np.uint64: 1280}


def to_nifti(array, affine=None):
    """`array` (3D or 4D) as the bytes of an uncompressed NIfTI-1 file. Without `affine` the voxels
    are 1 mm with the centre at the world origin."""
    a = np.asanyarray(array)
    if a.dtype == bool:
        a = a.astype(np.uint8)
    if a.dtype.type not in _DTYPES:
        a = a.astype(np.float32)
    if not 1 <= a.ndim <= 7:
        raise ValueError(f'{a.ndim}D array: NIfTI holds 1 to 7 dimensions')
    if affine is None:
        affine = np.eye(4)
        affine[:3, 3] = -(np.array((a.shape + (1, 1))[:3]) - 1) / 2
    affine = np.asarray(affine, dtype=np.float64)
    zooms = np.sqrt((affine[:3, :3] ** 2).sum(0))
    hdr = bytearray(348)
    struct.pack_into('<i', hdr, 0, 348)
    struct.pack_into('<8h', hdr, 40, a.ndim, *a.shape, *[1] * (7 - a.ndim))  # dim
    struct.pack_into('<2h', hdr, 70, _DTYPES[a.dtype.type], a.dtype.itemsize * 8)  # datatype, bitpix
    struct.pack_into('<8f', hdr, 76, 1, *zooms, *[1] * 4)  # pixdim
    struct.pack_into('<2f', hdr, 108, 352, 1)  # vox_offset, scl_slope
    struct.pack_into('<h', hdr, 254, 1)  # sform_code: scanner
    struct.pack_into('<12f', hdr, 280, *affine[:3].ravel())  # srow_x, srow_y, srow_z
    hdr[344:348] = b'n+1\0'
    data = np.asarray(a, a.dtype.newbyteorder('<')).tobytes(order='F')
    return bytes(hdr) + bytes(4) + data
