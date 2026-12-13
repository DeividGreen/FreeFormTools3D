"""Translate visible CAD subelements to persistent editor node IDs."""

def selection_nodes(shape, names, points, match, xyz):
    ids=set(); entities=[]; seen=set()
    for name in names:
        kind=next((k for k in ('Vertex','Edge','Face') if name.startswith(k) and name[len(k):].isdigit() and int(name[len(k):])>0),None)
        if kind is None:
            raise ValueError('Selecciona vértices, aristas o caras de un mismo sólido, no el objeto completo.')
        if name in seen: continue
        seen.add(name)
        item=shape.getElement(name)
        if getattr(item,'ShapeType',None)!=kind:
            raise ValueError('La selección no corresponde a un subelemento del sólido.')
        vertices=[item] if kind=='Vertex' else list(item.Vertexes)
        if (kind=='Edge' and len(vertices)!=2) or (kind=='Face' and len(vertices)<3):
            raise ValueError('Subelemento degenerado o no admitido.')
        indices=tuple(sorted({match(points,xyz(v.Point)) for v in vertices}))
        if len(indices)!=len(vertices): raise ValueError('No se pudo identificar todos los nodos del subelemento.')
        ids.update(indices); entities.append((kind,name,indices))
    if not ids: raise ValueError('Selecciona al menos un vértice, una arista o una cara.')
    return tuple(sorted(ids)),tuple(entities)
