# Translation / Traducciones

FreeForm Tools 3D reads FreeCAD's language preference at startup. Spanish preserves source strings; other languages use the English catalog. Restart FreeCAD when changing the language.

The catalog is `Resources/translations/en.json`: keys are original Spanish display strings; values are English. Add translations without changing geometry identifiers, persisted property names, enumeration keys or command IDs. Preserve printf format specifiers, placeholder indexes, units, and diagnostic codes (such as BOPAlgo_InvalidCurveOnSurface). Untranslated specialist diagnostics are displayed verbatim, not hidden. Object names/labels stored in existing documents and console diagnostics are intentionally not migrated.

The translator works only at display boundaries. The profile and sweep dropdowns keep canonical model values independently of their translated labels. No external service or additional library is required.

For testing: `PYTHONPATH=.:tests python -m unittest test_i18n_02624 -v` on Linux/macOS, or set `PYTHONPATH=.;tests` on Windows. The tests simulate the FreeCAD language and comboboxes; they do not replace real GUI verification.

Para contribuir, añade o corrige las traducciones en el catálogo, conserva los marcadores de formato y comprueba la interfaz en los dos idiomas. No traduzcas identificadores de comandos ni valores internos de geometría.
