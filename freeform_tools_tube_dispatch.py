"""Legacy tube routing: preserve existing parametric objects, not new CAD tubes."""
TYPE='FFT3D_CircularSections'

def candidate(sels):
    if not sels or any(s.Object!=sels[0].Object for s in sels): return False
    return getattr(getattr(sels[0].Object,'Proxy',None),'Type',None)==TYPE

def dispatch(sels,mode):
    if not candidate(sels): return False
    from freeform_tools_tube import TubeCommand
    TubeCommand(mode).Activated()
    return True
