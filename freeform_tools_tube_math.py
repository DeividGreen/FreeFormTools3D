"""Circular section model. Independent from polygon and BRep vertex editors."""
import math

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(a):
    n=math.sqrt(dot(a,a))
    if n<1e-10: raise ValueError('Normal o tangente nula.')
    return mul(a,1/n)
def mix(a,b,t): return add(mul(a,1-t),mul(b,t))
def validate(rows):
    if not 2<=len(rows)<=40: raise ValueError('Se requieren de 2 a 40 secciones.')
    out=[]
    for c,n,r,h in rows:
        c=tuple(map(float,c)); n=tuple(map(float,n)); r=float(r); h=float(h)
        if len(c)!=3 or len(n)!=3 or not all(math.isfinite(x) and abs(x)<1e8 for x in (*c,*n,r,h)) or r<=1e-5 or h<0 or r-h<=1e-5: raise ValueError('Coordenadas o radios inválidos; radio interior menor que exterior.')
        out.append((c,unit(n),r,h))
    if any((q[3]>0)!=(out[0][3]>0) or 0<q[3]<=1e-5 for q in out): raise ValueError('Todas las secciones deben ser macizas o todas huecas.')
    for a,b in zip(out,out[1:]):
        d=sub(b[0],a[0]); L=math.sqrt(dot(d,d))
        if L<1e-5: raise ValueError('Los centros de dos secciones consecutivas coinciden.')
        u=mul(d,1/L)
        if min(dot(u,a[1]),dot(u,b[1]))< -1e-7: raise ValueError('Una sección apunta hacia atrás respecto al tramo. Ajusta el centro o la normal.')
    return out

def rotate(n,axis,degrees):
    a=math.radians(degrees); x,y,z=n; c,s=math.cos(a),math.sin(a)
    return unit(((x,y*c-z*s,y*s+z*c),(x*c+z*s,y,-x*s+z*c),(x*c-y*s,x*s+y*c,z))[axis])

def section(a,b,t):
    if t==0:return a
    if t==1:return b
    p,n,r,h=a; q,m,R,H=b; L=math.dist(p,q); d=mul(n,L); e=mul(m,L)
    c=add(add(mul(p,2*t**3-3*t*t+1),mul(d,t**3-2*t*t+t)),add(mul(q,-2*t**3+3*t*t),mul(e,t**3-t*t)))
    tangent=add(add(mul(p,6*t*t-6*t),mul(d,3*t*t-4*t+1)),add(mul(q,-6*t*t+6*t),mul(e,3*t*t-2*t)))
    return c,unit(tangent),r+(R-r)*t,h+(H-h)*t

def profiles(a,b):
    chord=unit(sub(b[0],a[0]))
    if math.dist(chord,a[1])<1e-8 and math.dist(chord,b[1])<1e-8:return [a,b]
    return [section(a,b,i/8) for i in range(9)]

def extend(rows,distance,front=False):
    if not math.isfinite(distance) or distance<=1e-5:raise ValueError('Longitud positiva requerida.')
    c,n,r,h=rows[0 if front else -1]; row=(add(c,mul(n,-distance if front else distance)),n,r,h)
    return [row]+list(rows) if front else list(rows)+[row]

def extract_circles(circles):
    """List of full circles (center, axis, radius); straight coaxial source only."""
    if len(circles)<2: raise ValueError('Se requieren al menos dos secciones circulares completas.')
    base,axis,*_=circles[0]; n=unit(axis)
    # stable direction: positive dominant component
    if n[max(range(3),key=lambda j:abs(n[j]))]<0:n=mul(n,-1)
    groups=[]
    for c,a,r in circles:
        delta=sub(c,base); z=dot(delta,n)
        if math.dist(delta,mul(n,z))>1e-5 or abs(abs(dot(unit(a),n))-1)>1e-7:raise ValueError('El cilindro inicial debe ser recto y coaxial.')
        hit=next((g for g in groups if math.dist(c,g[0])<1e-5),None)
        if hit is None: groups.append([c,[r]])
        elif not any(abs(r-x)<1e-6 for x in hit[1]):hit[1].append(r)
    rows=[]
    for c,rs in sorted(groups,key=lambda g:dot(g[0],n)):
        if len(rs) not in (1,2):raise ValueError('Secciones de uno o dos círculos concéntricos.')
        rows.append((c,n,max(rs),min(rs) if len(rs)==2 else 0.))
    rows=validate(rows)
    if any(abs(q[2]-rows[0][2])>1e-6 or abs(q[3]-rows[0][3])>1e-6 for q in rows):raise ValueError('El cilindro inicial debe tener radios constantes.')
    return rows

def build_tube(cad,rows):
    rows=validate(rows); hollow=rows[0][3]>0; faces=[]
    # Construct every span separately: explicit editable circular boundaries.
    for a,b in zip(rows,rows[1:]):
        samples=profiles(a,b)
        for k in ([2,3] if hollow else [2]):
            faces.extend(cad.loft([cad.circle(q[0],q[1],q[k]) for q in samples]))
    for q in (rows[0],rows[-1]):
        faces.append(cad.cap(cad.circle(q[0],q[1],q[2]),cad.circle(q[0],q[1],q[3]) if hollow else None))
    return cad.close(faces)


def orient_centers(rows):
    """Forward tangent from the bisector of adjacent unit chords."""
    chords=[unit(sub(b[0],a[0])) for a,b in zip(rows,rows[1:])]
    result=[]
    for i,(c,n,r,h) in enumerate(rows):
        n=chords[0] if i==0 else chords[-1] if i==len(rows)-1 else unit(add(chords[i-1],chords[i]))
        result.append((c,n,r,h))
    return validate(result)


def transform_row(row,mode,axis,amount):
    c,n,r,h=row
    if mode==0:
        c=tuple(x+(amount if j==axis else 0) for j,x in enumerate(c))
    elif mode==1:n=rotate(n,axis,amount)
    elif mode==2:
        if not math.isfinite(amount) or amount<=0:raise ValueError('Escala positiva requerida.')
        r,h=r*amount,h*amount
    else:raise ValueError('Transformación desconocida.')
    return c,n,r,h


def axis_samples(rows):
    """Same Hermite centerline used to generate loft profiles (not an exact loft axis)."""
    result=[rows[0][0]]
    for a,b in zip(rows,rows[1:]):
        result.extend(section(a,b,i/24)[0] for i in range(1,25))
    return result


def sampled_section_index(rows,edges,tol=2e-5):
    """Find one section from sampled circular arcs, including loft spline arcs.
    Every sample must lie on the same ring, not merely its endpoints.
    """
    ids=set()
    for points in edges:
        if len(points)<5 or max(math.dist(points[0],p) for p in points)<tol*10:
            raise ValueError('Arista demasiado corta para identificar el anillo.')
        matches=[]
        for i,(c,n,r,h) in enumerate(rows):
            eps=max(tol,r*2e-7)
            if any(all(abs(dot(sub(p,c),n))<=eps and abs(math.dist(p,c)-rad)<=eps for p in points) for rad in (r,h) if rad>0):matches.append(i)
        if len(matches)!=1:raise ValueError('La arista no pertenece a un anillo de control único. Selecciona el tubo en el árbol y usa sus centros.')
        ids.add(matches[0])
    if len(ids)!=1:raise ValueError('Selecciona una sola sección circular.')
    return ids.pop()
