"""Explicit, local diagnostic export; does not modify or upload the model."""
import json
from zipfile import ZipFile, ZIP_DEFLATED


def export_case(path,source,names,values,error,version):
    mode,tol,crest=values[:3]
    vol,rim=values[3:5] if mode in ('organic','simplify') else (None,4e-8)
    faces=[]
    for name in names:
        f=source.getElement(name);s=f.Surface
        entry={'name':name,'surface':type(s).__name__,'uv':list(f.ParameterRange),
               'area_mm2':float(f.Area),'edges':len(f.Edges),'wires':len(f.Wires)}
        for attr in ('UDegree','VDegree','NbUPoles','NbVPoles'):
            if hasattr(s,attr):entry[attr]=int(getattr(s,attr))
        for key in ('getUKnots','getVKnots','getUMultiplicities','getVMultiplicities'):
            if hasattr(s,key):entry[key]=list(getattr(s,key)())
        faces.append(entry)
    metadata={'schema':1,'beta':'0.26.24','freecad_version':list(version),
              'selection':list(names),'mode':mode,'interior_tolerance_mm':tol,
              'crest_limit_deg':crest,'rim_tolerance_mm':rim,'volume_limit_percent':vol,
              'adaptive_rim':bool(values[5]) if mode=='organic' and len(values)>5 else False,
              'adapt_neighbors':bool(values[6]) if mode=='organic' and len(values)>6 else False,
              'source_volume_mm3':float(source.Volume),'source_faces':len(source.Faces),
              'faces':faces,'diagnostic':str(error)}
    if mode=='auto':
        metadata.update(beta='0.29.47',rim_tolerance_mm=None,volume_limit_percent=None,
                        policy='automatic selected-face unification',topology_margin='adaptive local')
    brep=source.exportBrepToString()
    if not brep:raise ValueError('No se pudo exportar la geometría BRep.')
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('solid.brep',brep)
        z.writestr('case.json',json.dumps(metadata,ensure_ascii=False,indent=2,allow_nan=False))
