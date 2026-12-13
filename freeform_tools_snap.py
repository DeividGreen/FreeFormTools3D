"""Axis-constrained vertex alignment. Does not weld or change topology."""
import math

def align_axis(pivot,anchor,reference,axis):
    p=list(pivot);p[axis]+=reference[axis]-anchor[axis];return tuple(p)

def nearest_screen(anchor,references,project,radius=14):
    p=project(anchor);hits=[]
    for i,q in references:
        d=math.dist(p,project(q))
        if d<=radius:hits.append((d,i,q))
    return min(hits,key=lambda x:(x[0],x[1])) if hits else None


def pick_screen(position,references,project,radius=14,ambiguity=1.):
    """Return a unique screen-space target; do not guess at overlapping nodes."""
    hits=[]
    for i,q in references:
        d=math.dist(position,project(q))
        if d<=radius:hits.append((d,i,q))
    hits.sort(key=lambda hit:(hit[0],hit[1]))
    if len(hits)>1 and hits[1][0]-hits[0][0]<=ambiguity:
        raise ValueError('Hay varios nodos en esa posición de pantalla. Gira la vista o utiliza la lista.')
    return hits[0] if hits else None


def coincident_pair(points,tolerance=1e-6):
    for i,p in enumerate(points):
        for j in range(i):
            if math.dist(p,points[j])<tolerance:return j,i
    return None


def coincidence_message(pair):
    return ('Los nodos %d y %d coinciden en 3D. Alinear no fusiona vértices: '
            'la coincidencia exige cambiar la topología. Separa los nodos o reduce el desplazamiento.'%(pair[0]+1,pair[1]+1))
