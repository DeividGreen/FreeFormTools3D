"""Display-only extraction of new blend surfaces from a native trial.
Inspired by FreeCAD PartDesign DressUp::updatePreviewShape; independent Python
implementation, without reusing upstream C++ or relying on private history API.
"""
def generated_faces(original,result):
    supports={}
    for f in original.Faces:supports.setdefault(type(f.Surface).__name__,[]).append(f.Surface)
    tol=max(1e-7, original.BoundBox.DiagonalLength*1e-7)
    for f in result.Faces:
        ss=supports.get(type(f.Surface).__name__,[])
        if not ss:
            yield f;continue
        pts=[]
        u0,u1,v0,v1=f.ParameterRange
        for a,b in ((.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25)):
            try:
                q=f.valueAt(u0+(u1-u0)*a,v0+(v1-v0)*b)
                if f.isInside(q,tol,True):pts.append(q)
            except Exception:continue
        if not pts:continue
        old=False
        for s in ss:
            try:
                if all((s.value(*s.parameter(q))-q).Length<=tol for q in pts):
                    old=True;break
            except Exception:continue
        if not old:yield f
