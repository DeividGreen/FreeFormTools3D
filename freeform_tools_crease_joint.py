"""Combine independently tested face radii, with one radius per source edge."""
import time
from freeform_tools_crease_core import selection,prepare_blend,checked_result,validate_blend_shape
from freeform_tools_crease_limit import MIN_RADIUS

def combine(cad,shape,names,records,threshold,*,budget=48,seconds=25.,progress=lambda n:True):
    # No partial result masquerading as a complete selection.
    names=tuple(dict.fromkeys(names))
    if not names or any(not n.startswith('Face') for n in names):
        raise ValueError('Selecciona únicamente caras para combinar sus radios.')
    available={n:r for n,r,_ in records if r is not None}
    missing=[n for n in names if n not in available]
    if missing:raise ValueError('Sin radio comprobado: '+', '.join(missing))
    _,_,selected,skipped,ids=prepare_blend(cad,shape,names,1.,threshold)
    groups={n:tuple(i for i,_ in selection(cad,shape,[n],threshold)[0]) for n in names}
    caps={i:min(available[n] for n in names if i in groups[n]) for i in ids}
    return optimize_map(cad,shape,caps,groups,ids,skipped,budget=budget,seconds=seconds,progress=progress)

def optimize_map(cad,shape,caps,groups,ids,skipped,*,budget=48,seconds=25.,progress=lambda n:True):
    names=tuple(groups)
    source_warnings=validate_blend_shape(cad,shape)
    started=time.monotonic();attempts=0;stopped=False;best=None;seen=set()
    def trial(mapping):
        nonlocal attempts,stopped,best
        mapping={i:max(MIN_RADIUS, min(caps[i],round(v,5))) for i,v in mapping.items()}
        key=tuple(sorted(mapping.items()))
        if key in seen:return None,False
        if attempts>=budget or time.monotonic()-started>=seconds or not progress(attempts):
            stopped=True;return None,False
        attempts+=1;seen.add(key)
        try:
            out=cad.fillet_mixed(shape,mapping)
            warnings=[]
            checked_result(cad,shape,out,warnings)
            best=(mapping,out,warnings)
            return mapping,True
        except Exception:return None,False
    # First try all maxima, then a smaller common fraction. All edges stay
    # in the request, including shared edges, with the smaller requested cap.
    for factor in (1.,.8,.6,.5,.35,.25,.125,.0625,.03125,.01,.002,.0005):
        _,ok=trial({i:r*factor for i,r in caps.items()})
        if ok or stopped:break
    if best is not None and not stopped:
        # Increase one face's edges together without sacrificing previously
        # validated radii. Shared edges never exceed the smaller face cap.
        for n in names:
            if stopped:break
            base=best[0].copy()
            if all(base[i]>=caps[i] for i in groups[n]):continue
            for fraction in (1.,.5,.25):
                candidate=base.copy()
                for i in groups[n]:candidate[i]+=fraction*(caps[i]-base[i])
                _,ok=trial(candidate)
                if ok or stopped:break
        # Recover headroom on individual edges within the same global budget.
        for i in ids:
            if stopped:break
            base=best[0].copy()
            if caps[i]-base[i]<max(.00002,.005*caps[i]):continue
            for fraction in (1.,.5):
                candidate=base.copy();candidate[i]+=fraction*(caps[i]-base[i])
                _,ok=trial(candidate)
                if ok or stopped:break
    return dict(shape=None if best is None else best[1],radii=None if best is None else best[0],
                caps=caps,groups=groups,attempts=attempts,stopped=stopped,selected=ids,skipped=skipped,
                warnings=[] if best is None else best[2],source_warnings=source_warnings)
