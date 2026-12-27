"""Independent edge bounds and a simultaneous, strictly validated radius map."""
import time
from freeform_tools_crease_core import prepare_blend
from freeform_tools_crease_limit import search_limit
from freeform_tools_crease_joint import optimize_map

def search_edges(cad,shape,names,radius,threshold,*,budget=192,seconds=55.,progress=lambda n:True,previous=None):
    _,_,selected,skipped,ids=prepare_blend(cad,shape,names,radius,threshold)
    angles=dict(selected)
    start=time.monotonic();used=0;records=[];cancelled=False
    prior={n:(n,r,status) for n,r,status in (previous or []) if status!="pending"}
    for i in ids:
        name='Edge%d'%(i+1)
        if name in prior:records.append(prior[name]);continue
        remaining=seconds-(time.monotonic()-start)
        if cancelled or used>=budget or remaining<=0 or not progress(used):
            cancelled=True;records.append((name,None,'pending'));continue
        def tick(n):
            nonlocal cancelled
            if not progress(used+n):cancelled=True
            return not cancelled
        try:
            # Bound cost per edge, distribute remaining trial count fairly.
            per=max(1,min(20,(budget-used)//max(1,len(ids)-len(records))))
            res=search_limit(cad,shape,[name],radius,threshold,budget=per,seconds=remaining,progress=tick,prepared=(float(radius),None,[(i,angles[i])],[],[i]))
            used+=res['attempts'];info=res['info']
            status='pending' if info is None and res['stopped'] else ('limited' if res['stopped'] or res['failed_at'] is None else 'tested')
            records.append((name,None if info is None else info['radius'],status))
        except ValueError:records.append((name,None,'unavailable'))
    return records

def combine_edges(cad,shape,names,records,threshold,*,budget=64,seconds=35.,progress=lambda n:True):
    _,_,selected,skipped,ids=prepare_blend(cad,shape,names,1.,threshold)
    available={int(n[4:])-1:r for n,r,_ in records if r is not None}
    missing=[i for i in ids if i not in available]
    if missing:raise ValueError('Sin radio comprobado: '+', '.join('Edge%d'%(i+1) for i in missing[:8]))
    caps={i:available[i] for i in ids}
    return optimize_map(cad,shape,caps,{},ids,skipped,budget=budget,seconds=seconds,progress=progress)
