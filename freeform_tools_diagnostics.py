"""Distinguish errors inherited from input geometry from operation errors."""
def with_source_diagnostic(source,operation):
    try:
        return operation()
    except Exception as exc:
        try:
            from freeform_tools_organic_policy import bop
            issues=bop(source)
        except Exception as source_error:
            raise ValueError('El sólido ORIGINAL no supera la comprobación BOP. No se ha modificado.\nOriginal: %s\nOperación: %s'%(source_error,exc)) from exc
        if issues:
            raise ValueError('El sólido original es válido con avisos BOP; el fallo aparece durante la operación.\n%s'%exc) from exc
        raise ValueError('El sólido original supera BOP; el fallo aparece durante la operación.\n%s'%exc) from exc
