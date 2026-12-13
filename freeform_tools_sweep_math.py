"""Validation and sorting of sweep stations, independent of FreeCAD."""
import math
ORIENTATIONS=('Frenet corregido','Frenet')
TRANSITIONS=('Transformada','Esquina recta','Esquina redondeada')

def ordered_sections(records,total):
    """Records: (distance in sweep direction, payload). Full open path only."""
    if not math.isfinite(total) or total<=1e-8: raise ValueError('Longitud de trayectoria no válida.')
    if not records: raise ValueError('Selecciona al menos un perfil.')
    tol=max(1e-7,total*1e-9)
    if any(not math.isfinite(d) or d < -tol or d > total+tol for d,_ in records): raise ValueError('Hay un perfil fuera de la trayectoria.')
    result=sorted(records,key=lambda q:q[0])
    if any(b[0]-a[0]<=tol for a,b in zip(result,result[1:])): raise ValueError('Dos perfiles ocupan la misma posición sobre la trayectoria.')
    if abs(result[0][0])>tol: raise ValueError('Se necesita un perfil al inicio (0 %).')
    if len(result)>1 and abs(result[-1][0]-total)>tol: raise ValueError('En un barrido multisección se necesita también un perfil al final (100 %).')
    return result

def mixed_topology(counts):
    """Return whether sections have different edge counts; reject empty loops.

    Equal edge counts are neither necessary nor sufficient for OCC compatibility.
    Let MakePipeShell establish correspondence without changing the source wires.
    """
    if not counts or any(n < 1 for n in counts):
        raise ValueError('Contorno vacío.')
    return len(set(counts)) > 1
