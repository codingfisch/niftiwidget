// The Jupyter widget: one viewer of niftiview-app (viewer.mjs, put in front of this file by
// niftiwidget/__init__.py, so `createViewer` is in scope) per view of the model. The wasm and the
// images come from the Python model; templates and atlases from the public niftiview repository.
const publicData = "https://raw.githubusercontent.com/codingfisch/niftiview/v2.0.0/bindings/python/niftiview/data/niftis/";
const library = {
  templates: ["ch2", "mni152", "T1"],
  atlases: ["aal3", "hammers", "ibsr", "julichbrain", "lpba40", "mori", "neuromorphometrics", "Schaefer2018_100Parcels_17Networks_order", "suit"],
};
const bytes = dv => new Uint8Array(dv.buffer, dv.byteOffset, dv.byteLength);   // a synced bytes trait (DataView)
const compiled = new WeakMap();   // model -> its compiled wasm, shared by the model's views

async function fetchData(kind, name) {
  const res = await fetch(`${publicData}${kind}/${name}.nii.gz`);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return new File([await res.arrayBuffer()], name + ".nii.gz");
}

async function render({ model, el }) {
  if (!compiled.has(model)) compiled.set(model, WebAssembly.compile(bytes(model.get("_wasm"))));
  const X = (await WebAssembly.instantiate(await compiled.get(model), {})).exports;
  const box = document.createElement("div");
  box.style.cssText = "position:relative; width:100%; background:#000";
  el.append(box);
  const setHeight = () => { box.style.height = document.fullscreenElement === box ? "100%" : model.get("height") + "px"; };
  setHeight();
  const v = createViewer(box, X, { fetchData });
  v.canvas.style.display = "block"; v.canvas.style.width = v.canvas.style.height = "100%";
  v.setLibrary(library);

  // the model's state: images (none: the template ch2), overlays, options. Changes in one message
  // reload once
  const files = list => list.map(e => new File([bytes(e.data)], e.name));
  let loading = Promise.resolve(), pending = false;
  const reload = () => {
    if (pending) return;
    pending = true;
    loading = loading.then(async () => {
      pending = false;
      let images = files(model.get("_images"));
      if (!images.length) try { images = [await fetchData("templates", "ch2")]; } catch (err) { box.title = "ch2: " + err.message; }
      await v.openFiles(images, false);   // in the given order
      for (const o of model.get("_overlays")) await v.addOverlay(files([o])[0], o.atlas);
      applyOptions();
    });
  };
  const applyOptions = () => {
    const o = model.get("options");
    if (Object.keys(o).length && v.applyConfig(JSON.stringify(o))) console.warn("niftiwidget: options not applied", o);
  };
  const onOptions = () => applyOptions();
  model.on("change:_images", reload);
  model.on("change:_overlays", reload);
  model.on("change:options", onOptions);
  model.on("change:height", setHeight);
  document.addEventListener("fullscreenchange", setHeight);
  reload();
  return () => {   // the view is removed: release its viewer
    model.off("change:_images", reload);
    model.off("change:_overlays", reload);
    model.off("change:options", onOptions);
    model.off("change:height", setHeight);
    document.removeEventListener("fullscreenchange", setHeight);
    loading.then(() => v.close());
  };
}

export default { render };
