"""FreeCAD Python binding adapter for explicit-station pipe shells."""


def pipe_factory(part):
    # FreeCAD 26.3 registers the C++ wrapper in the BRepOffsetAPI submodule.
    factory = getattr(getattr(part, 'BRepOffsetAPI', None), 'MakePipeShell', None)
    if callable(factory):
        return factory
    # Accept a legacy/direct export if a distribution provides one.
    factory = getattr(part, 'BRepOffsetAPI_MakePipeShell', None)
    if callable(factory):
        return factory
    raise ValueError('No se encuentra Part.BRepOffsetAPI.MakePipeShell en esta instalación de FreeCAD.')


def build_pipe(part, spine, records, solid, frenet, transition, vertex_at, frame=None):
    pipe = pipe_factory(part)(spine)
    if frame is None:
        pipe.setFrenetMode(bool(frenet))
    elif frame[0] == 'binormal':
        if not callable(getattr(pipe,'setBiNormalMode',None)):
            raise ValueError('Esta versión de FreeCAD no admite binormal fija.')
        pipe.setBiNormalMode(frame[1])
    elif frame[0] == 'guide':
        if not callable(getattr(pipe,'setAuxiliarySpine',None)):
            raise ValueError('Esta versión de FreeCAD no admite guía auxiliar.')
        pipe.setAuxiliarySpine(frame[1],True,0)
    else:
        raise ValueError('Modo de orientación desconocido.')
    pipe.setTransitionMode(int(transition))
    for _, (_, shape, point) in records:
        pipe.add(shape, vertex_at(point), False, False)
    if not pipe.isReady():
        raise ValueError('El núcleo geométrico no acepta estas secciones.')
    pipe.build()
    if solid and not pipe.makeSolid():
        raise ValueError('No se pudo cerrar el barrido como sólido.')
    return pipe.shape()
