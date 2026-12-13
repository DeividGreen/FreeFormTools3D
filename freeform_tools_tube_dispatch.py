"""Conservative routing: don't capture generic CAD solids with a circular hole."""
TYPE='FFT3D_CircularSections'

def candidate(sels):
    if not sels or any(s.Object!=sels[0].Object for s in sels): return False
    o=sels[0].Object
    if getattr(getattr(o,'Proxy',None),'Type',None)==TYPE: return True
    if getattr(o,'FFT3DUVEditable',False): return False
    faces=getattr(getattr(o,'Shape',None),'Faces',())
    return bool(faces) and all(type(f.Surface).__name__ in ('Plane','Cylinder') for f in faces) and any(type(f.Surface).__name__=='Cylinder' for f in faces)

def dispatch(sels,mode):
    if not candidate(sels): return False
    from freeform_tools_tube_object import extract
    from freeform_tools_tube import TubeCommand,source_object
    o=source_object(sels[0].Object)
    if getattr(getattr(o,'Proxy',None),'Type',None)!=TYPE:
        try: extract(o)
        except Exception: return False
    TubeCommand(mode).Activated()
    return True
