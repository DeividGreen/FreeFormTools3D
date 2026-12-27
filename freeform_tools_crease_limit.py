"""Bounded search for a tested valid fillet, not a proof of global maximum."""
import math,time
from freeform_tools_crease_core import prepare_blend,checked_blend,blend_info

MIN_RADIUS=1e-5
MAX_RADIUS=1e6

def search_limit(cad,shape,names,radius,threshold,end=None,*,budget=24,seconds=15.,progress=lambda n:True,diagonal=None,prepared=None):
    source_warnings=[]
    r,e,selected,skipped,ids=prepare_blend(cad,shape,names,radius,threshold,end,source_warnings) if prepared is None else prepared
    peak=max(r,e or r);ratios=(r/peak,None if e is None else e/peak)
    diagonal=float(shape.BoundBox.DiagonalLength if diagonal is None else diagonal)
    # Search ceiling is a computational limit, not a geometric proof.
    ceiling=min(MAX_RADIUS,max(4*diagonal,2*peak,MIN_RADIUS))
    t=time.monotonic();attempts=0;best=None;failure=None;seen={};stopped=False
    def trial(value):
        nonlocal attempts,best,stopped
        pair=tuple(None if x is None else max(MIN_RADIUS,min(MAX_RADIUS,round(value*x,5))) for x in ratios)
        key=pair
        if key in seen:return seen[key]
        if attempts>=budget or time.monotonic()-t>=seconds or not progress(attempts):
            stopped=True;return None
        attempts+=1
        try:
            warnings=[]
            out=checked_blend(cad,shape,ids,*pair,warnings=warnings)
            info=blend_info(cad,shape,out,pair[0],pair[1],*pair,1.,False,selected,skipped,1,warnings,source_warnings)
            if best is None or max(pair[0],pair[1] or pair[0])>best[0]:best=(max(pair[0],pair[1] or pair[0]),out,info)
            seen[key]=True
        except Exception:seen[key]=False
        return seen[key]
    x=min(ceiling,max(MIN_RADIUS,peak));ok=trial(x)
    if ok is False:
        failure=x
        while x>MIN_RADIUS:
            x=max(MIN_RADIUS,x/2);ok=trial(x)
            if ok is None or ok:break
            failure=x
    if ok:
        low=x
        if failure is None:
            while low<ceiling:
                x=min(ceiling,low*2)
                if x<=low:break
                ok=trial(x)
                if ok is None:break
                if ok:low=x
                else:failure=x;break
        if failure is not None:
            high=failure
            while high-low>max(.00002,.005*low):
                x=(low+high)/2;ok=trial(x)
                if ok is None:break
                if ok:low=x
                else:high=x
            failure=high
    return dict(shape=None if best is None else best[1],info=None if best is None else best[2],
                failed_at=failure,attempts=attempts,stopped=stopped,ceiling=ceiling)


def search_extremes(cad,shape,names,radius,threshold,end,*,minimum_end=0,budget=36,seconds=18.,progress=lambda n:True,diagonal=None):
    """Lexicographic search: minimize one endpoint, maximize the other with
    that tested minimum held fixed. Every reported pair is jointly valid."""
    source_warnings=[]
    r,e,selected,skipped,ids=prepare_blend(cad,shape,names,radius,threshold,end,source_warnings)
    if e is None or minimum_end not in (0,1):raise ValueError('Se requieren dos radios para buscar los extremos.')
    diag=float(shape.BoundBox.DiagonalLength if diagonal is None else diagonal)
    ceiling=min(MAX_RADIUS,max(4*diag,2*max(r,e),MIN_RADIUS))
    t=time.monotonic();attempts=0;stopped=False;seen={};best=None
    def trial(small,large):
        nonlocal attempts,stopped,best
        small=max(MIN_RADIUS,min(MAX_RADIUS,round(small,5)))
        large=max(small,min(MAX_RADIUS,round(large,5)))
        pair=(small,large) if minimum_end==0 else (large,small)
        if pair in seen:return seen[pair]
        if attempts>=budget or time.monotonic()-t>=seconds or not progress(attempts):
            stopped=True;return None
        attempts+=1
        try:
            warnings=[]
            out=checked_blend(cad,shape,ids,*pair,warnings=warnings)
            info=blend_info(cad,shape,out,*pair,*pair,1.,False,selected,skipped,1,warnings,source_warnings)
            candidate=(small,large,out,info)
            if best is None or (small,-large)<(best[0],-best[1]):best=candidate
            seen[pair]=True
        except Exception:seen[pair]=False
        return seen[pair]
    small=min(r,e);large=max(r,e)
    # Practical near-zero endpoint; do not spend a long bisection resolving
    # sub-visible differences. Respect a smaller user-entered endpoint.
    target=max(MIN_RADIUS,min(small,.01,large*.01))
    for factor in (1.,.5,.25,.125,.03125,.0078125):
        peak=max(MIN_RADIUS,large*factor)
        for low in dict.fromkeys((min(target,peak),min(small,peak),peak)):
            if trial(low,peak) is None:break
            if best is not None:break
        if best is not None or stopped:break
    if best is not None and not stopped:
        small,large=best[:2]
        if small>target:
            # At most three further endpoint candidates, then maximize.
            for x in (target,max(target,small*.1),max(target,small*.5)):
                if trial(x,large) is None or best[0]<=target:break
        small,large=best[:2]
        if not stopped:
            low=large;high=None
            while low<ceiling:
                x=min(ceiling,low*2)
                if x<=low:break
                ok=trial(small,x)
                if ok is None:break
                if ok:low=x
                else:high=x;break
            if high is not None:
                while high-low>max(.00002,.005*low):
                    x=(low+high)/2;ok=trial(small,x)
                    if ok is None:break
                    if ok:low=x
                    else:high=x
    return dict(shape=None if best is None else best[2],info=None if best is None else best[3],
                attempts=attempts,stopped=stopped,minimum_end=minimum_end)


def search_face_limits(cad,shape,names,radius,threshold,*,budget=96,seconds=35.,progress=lambda n:True,diagonal=None):
    """Independent per-face maxima on the original shape. No claim that
    differing radii can be combined; overlapping edges are not merged."""
    faces=list(dict.fromkeys(n for n in names if n.startswith('Face')))
    start=time.monotonic();used=0;records=[];cancelled=False
    for name in faces:
        remaining=seconds-(time.monotonic()-start)
        if cancelled or used>=budget or remaining<=0 or not progress(used):
            cancelled=True;records.append((name,None,'pending'));continue
        try:
            def tick(n):
                nonlocal cancelled
                if not progress(used+n):cancelled=True
                return not cancelled
            result=search_limit(cad,shape,[name],radius,threshold,budget=min(24,budget-used),seconds=remaining,progress=tick,diagonal=diagonal)
            used+=result['attempts']
            info=result['info']
            records.append((name,None if info is None else info['radius'],'limited' if result['stopped'] or result['failed_at'] is None else 'tested'))
        except ValueError:
            records.append((name,None,'unavailable'))
    return records
