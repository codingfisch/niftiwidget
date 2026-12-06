# NiftiWidget

NiftiWidget brings the 3D image viewing capabilities of [NiftiView](https://github.com/codingfisch/niftiview-app) into [Jupyter](https://jupyter.org/) notebooks 👩‍💻

NiftiWidget runs the NiftiView app itself inside the notebook (WebAssembly, nothing leaves your machine), allowing users to
- View **multiple** 3D images in a **beautiful layout** 🧩
- Add **overlays** and **atlases**, crosshair, colorbar... 📑
- Save the view as a **high-quality figure** (PNG or SVG) 💾
- ...and much more...

![NiftiWidget: four images in a grid, slicing and contrast, then an atlas with crosshair and colorbar](https://raw.githubusercontent.com/codingfisch/niftiwidget/assets/niftiwidget.webp)

Install it via `pip install niftiwidget` 🛠️ It works in JupyterLab, Jupyter Notebook, VS Code and Colab.
## Usage 💡
Pass a filepath or a list of filepaths (shown side by side) to `NiftiWidget`
```python
from niftiwidget import NiftiWidget

filepaths = ['/path/to/nifti1.nii.gz', '/path/to/nifti2.nii.gz']
NiftiWidget(filepaths)
```
Alternatively, pass `nibabel` images or NumPy arrays directly
```python
import nibabel as nib
import numpy as np

NiftiWidget([nib.load('/path/to/nifti1.nii.gz'), np.random.rand(64, 64, 64)])
```
Add **overlays**, e.g. masks or atlases (one color per label), at creation or later
```python
widget = NiftiWidget('/path/to/nifti1.nii.gz', overlays=['/path/to/mask.nii.gz'])
widget.add_overlay('/path/to/atlas.nii.gz', atlas=True)
widget
```
Start exploring by trying **different settings** (`cmap`, `crosshair`, `radiological`, `coord_sys`, `cbar`,
`coordinates`, `header`, `fpath`, `fontsize`, `linewidth`, `linecolor`, `sidebar`) and the widget's `height`...
```python
widget = NiftiWidget(filepaths, height=600, cmap='hot', crosshair=True)
widget.set_options(cmap='turbo', cbar=True)
```
...or interacting with the widget itself: scroll through slices, right-drag to set the intensity window, press `p`
for the sidebar ([all shortcuts](https://github.com/codingfisch/niftiview-app#usage-))!
