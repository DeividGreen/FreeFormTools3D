"""Exact multicontour sections and guided solid subtraction (no GUI imports)."""


def loops_and_face(part, shape):
    """One exterior, zero or more disjoint holes. Preserve original wire geometry."""
    wires = [shape] if shape.ShapeType == 'Wire' else list(shape.Wires)
    if not wires or sum(len(w.Edges) for w in wires) != len(shape.Edges):
        raise ValueError('El perfil contiene aristas sueltas o no tiene contornos.')
    faces = []
    for w in wires:
        if w.isNull() or not w.isValid() or not w.isClosed():
            raise ValueError('Todos los contornos deben ser cerrados y válidos.')
        f = part.Face(w)
        if f.isNull() or not f.isValid() or f.Area <= 1e-10:
            raise ValueError('Un contorno no delimita una cara plana válida.')
        faces.append(f)
    if len(wires) == 1:
        return wires, faces[0]
    for i, w in enumerate(wires):
        for other in wires[i+1:]:
            if w.distToShape(other)[0] <= 1e-7:
                raise ValueError('Los contornos no pueden cruzarse ni tocarse.')
    # Bullseye classifies containment and orients holes independently of sketch order.
    made = part.makeFace(wires, 'Part::FaceMakerBullseye')
    if made.isNull() or not made.isValid() or len(made.Faces) != 1:
        raise ValueError('Se necesita un único contorno exterior; no se admiten islas ni regiones separadas.')
    face = made.Faces[0]
    if len(face.Wires) != len(wires) or face.Area <= 1e-10:
        raise ValueError('No se pudo identificar una única sección con agujeros.')
    outer = max(range(len(wires)), key=lambda i: faces[i].Area)
    expected = faces[outer].Area - sum(f.Area for i, f in enumerate(faces) if i != outer)
    if abs(face.Area - expected) > max(1e-8, faces[outer].Area * 1e-8):
        raise ValueError('Los contornos interiores deben ser agujeros simples, no islas.')
    # Sort hole centroids in the PROFILE's own axes, independent of world roll.
    inv = shape.Placement.inverse()
    def key(i):
        p = inv.multVec(faces[i].CenterOfMass)
        return (round(float(p.x), 7), round(float(p.y), 7))
    holes = sorted((i for i in range(len(wires)) if i != outer), key=key)
    if len(set(key(i) for i in holes)) != len(holes):
        raise ValueError('Dos agujeros tienen centros coincidentes; correspondencia ambigua.')
    return [wires[outer]] + [wires[i] for i in holes], face


def hollow_sweep(part, spine, records, solid, frenet, transition, vertex_at, build_pipe, channel_orders=None):
    """Sweep exterior and each channel at the same explicit stations, then cut."""
    classified = [(d, p, loops_and_face(part, s)[0], point) for d, (p, s, point) in records]
    if channel_orders:
        from freeform_tools_sweep_advanced import remap_loops
        classified=[(d,p,remap_loops(w,channel_orders.get(p.Name)),point) for d,p,w,point in classified]
    counts = [len(w) for _, _, w, _ in classified]
    if len(set(counts)) != 1:
        raise ValueError('Todos los perfiles deben tener el mismo número de agujeros. No se admiten canales que nazcan o terminen dentro del barrido.')
    if not solid:
        raise ValueError('Para perfiles con agujeros activa Crear sólido cerrado (las bocas de los canales quedarán abiertas).')
    def sweep(index):
        sections = [(d, (p, w[index], point)) for d, p, w, point in classified]
        shape = build_pipe(part, spine, sections, True, frenet, transition, vertex_at)
        if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1 or shape.Volume <= 1e-9:
            raise ValueError('El barrido del contorno %d no forma un sólido válido.' % (index+1))
        return shape
    result = sweep(0)
    previous = []
    for i in range(1, counts[0]):
        tool = sweep(i)
        for other in previous:
            if tool.distToShape(other)[0] <= 1e-7:
                raise ValueError('Los canales interiores se tocan o se cruzan durante el recorrido.')
        before = result.Volume
        remaining = result.cut(tool)
        if remaining.isNull() or not remaining.isValid() or len(remaining.Solids) != 1 or remaining.Volume <= 1e-9:
            raise ValueError('El agujero %d no deja un único sólido válido.' % i)
        removed = before - remaining.Volume
        if abs(removed-tool.Volume) > max(1e-7, tool.Volume*1e-6):
            raise ValueError('El agujero %d sale del contorno exterior o se solapa con otro canal.' % i)
        result = remaining
        previous.append(tool)
    return result
