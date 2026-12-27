# Local axial CAD torsion — BETA 0.29.36
Base 0.29.35 (SHA-256 fd97e6bbedabb673706be774133ed83d6abad85848bd2a4ca2afddab4801cbfe). David confirmed broad success of global torsion, including real heart piece; original cone failed while a related design succeeded at 180°. User approved moving on to local torsion.

## Workflow
J, T (Torsión suave localizada): select an ordinary complete solid in the tree. Choose global X/Y/Z (through bounding-box centre), angle (±720°), start and end of the axial interval as %, and whether the interval is a transition or local peak. Default Z, 20–80%, 0°. Reverse changes the axial direction and angle reference; the interval percentages are relative to that direction. Blue markers denote the start and end of the interval, yellow marker the peak when both ends fixed. Calcular y validar CAD builds and caches the result; OK creates an independent copy. Reset/Cancel retains the source. Same limits as .35 for input topology, containers and valid single-shell BRep. Selecting a face or section uses the existing routes, including radial scale and editable legacy objects. To open the new panel on a complex piece select the whole solid rather than a face.

## Mathematical behaviour
A quintic smoothstep in normalized axial coordinate gives a smooth transition with zero first and second derivatives at the joins. Transition mode: below interval fixed, above it rotates as a rigid region. Local peak mode: rotation rises to the requested angle at the midpoint and returns to zero at the end; both outside zones are fixed. Every transverse plane remains a rigid rotation; reversible and volume invariant analytically. The *CAD approximation* may deviate slightly even in regions mathematically unchanged when a single original face crosses a boundary. Exact preservation of the untouched portions of such faces is not claimed. No automatic subdivision at influence planes or change in fitting/tolerances in this release. Narrow intervals and large angles may be slow or fail.
Source BOP preflight blocks real self-intersections. Reuse .35 original-trim fitting, optional conforming-grid fallback, validation and warnings. No mesh fallback. Existing full/global panel was changed only to make the transaction/result labels reusable; no global field change.

## Test evidence
Linux FreeCAD 1.0 / OCCT 7.8.1. Windows 26.3 manual confirmation pending.
- Six local math/dispatch tests passed (transition, peak, inverse and sections, smooth joins, invalid interval, existing proxy routing). Offscreen Qt/FreeCAD native shapes with stub drawing: ranges, axes, reverse, cache, cancellation and global panel regression passed.
- Historical tests: 57 run, 35 passed, 22 skipped (OCP/external fixtures unavailable), including global, localized, curved, general modifier, column and loading tests. No failures.
- Five synthetic CAD cases: closed valid results, source unchanged and same boundary Euler. 
  * 30° box transition 6→6 faces, sampled error 0.00068590 mm; BOP clean.
  * 30° box peak 6→6, 0.00870425 mm; BOP clean.
  * 30° tube transition 4→10, 0.00085779 mm; classified InvalidCurveOnSurface warnings.
  * 30° cone with eccentric hole transition 4→10, 0.00103085 mm; classified InvalidCurveOnSurface warnings.
  * 45° X-axis box peak 6→6, 0.01776337 mm; BOP clean.
  * Volume deviation below 0.0011% in these cases. Native compute times about 9–31 s. Not a performance guarantee.
- Original Goma carburador.FCStd: saved BRep read without recomputation. Revolution (8 faces) and AdditiveLoft (11) pass BOP; AdditivePipe (13) is basic valid but reports BOPAlgo SelfIntersect, as do Revolution001 (20), Fillet (24), and Body (24). Therefore the defect is present before our workbench and before final fillet. No repair or tolerances changed.
- Original Pieza cono Pocket001: 10 faces, basic valid, BOP clean on Linux, stored tolerance ~5e-6 mm. Cannot conclude original is defective; likely CAD reconstruction limitation. No new deformation test on that source or the Goma because they are known difficult/problematic. 
- Chaining: global 30° about Z followed by local 20° peak about X, 6→6 faces, error 0.00742935 mm, volume deviation -0.00025764%, BOP clean. Run independently before adding to native regression script.
