"""Bounded complexity policy for the general CAD engine (not legacy editors)."""
MAX_EDIT_FACES=1200
MAX_EDIT_VERTICES=2400
MAX_EDIT_EDGES=4800
MAX_DIRECT_SAMPLES=3_000_000
MAX_ADAPTIVE_SAMPLES=3_000_000
MAX_ADAPTIVE_WORK=8_000_000
SOURCE_CACHE_BYTES=32*1024*1024


def check_topology(faces,vertices,edges):
    if not (1<=faces<=MAX_EDIT_FACES and 4<=vertices<=MAX_EDIT_VERTICES and edges<=MAX_EDIT_EDGES):
        raise ValueError('Retícula de edición UV: %d caras, %d vértices y %d aristas; máximos %d caras, %d vértices y %d aristas. Reduce las divisiones; la compatibilización puede añadir caras.'%(faces,vertices,edges,MAX_EDIT_FACES,MAX_EDIT_VERTICES,MAX_EDIT_EDGES))


def initial_resolution(faces,edges):
    """Dense grids start cheaper, then refine only when residuals require it."""
    return 9 if faces>150 or faces*33**2+edges*33>400_000 else 17
