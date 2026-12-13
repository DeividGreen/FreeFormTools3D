# Quick start (English)

The current UI is in Spanish. The toolbar groups expose related commands through their arrows. The workbench menu lists individual commands.

1. Create a box in Part. Select one vertex and use **Editar CAD** (J, M). Drag an XYZ arrow or enter increments. Enable **Preservar planitud** to preserve compatible planar faces. Accept with OK or cancel.
2. Select a solid, open **Jaula de deformación libre (FFD)**. Set X/Y/Z resolution (2–4 nodes per axis). Select nodes with Ctrl or select a complete layer with **Seleccionar capa**. Use **Mover nodos**, **Girar grupo** or **Escalar grupo**. Accept to reconstruct and validate. A new cage can use the current result.
3. In the direct editor's Move tab enable **Snap a vértices**. Choose a moving node and axis. Click **Elegir y alinear en visor**, then a target vertex. The target supplies a coordinate along that axis. Optional fusion is limited to connected coincident vertices on compatible planar solids.
4. Select a curved face and use **Copiar caras**. Hide the original if necessary. Optionally use **Desfase 3D** (native Part offset). Select a subelement on the copy or offset and use J, M. Compatible open patches, filled offsets and some single-pole patches are supported.
5. Select an appropriate end face for total twist (J, P) or localized twist (J, T). Adjust the angle and, where available, axial reach. Reconstruction is topology-dependent.

Keep originals and save regularly. A preview is not proof of valid CAD geometry. See [limitations](LIMITATIONS.md) and the [detailed Spanish guide](../GUIA_RAPIDA.md) for all tool families.
