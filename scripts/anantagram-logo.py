"""Grows the Anantagram logo: anantagram/logo.svg.

    pip install numpy scipy shapely && python3 scripts/anantagram-logo.py

The letters are the seed. Veins grow out of them until they fill the space around the word (space colonisation),
so letters and branches end up equally thin. "*" is the middle A, an upside-down pentagram.
Another seed gives another logo; lw, gap and vein set the thickness and how dense it gets.
"""
import math, random, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Polygon
from shapely.ops import unary_union

def bez(ps,n=40):
    out=[]
    for k in range(n+1):
        t=k/n;q=[tuple(p) for p in ps]
        while len(q)>1:q=[(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t) for a,b in zip(q,q[1:])]
        out.append(q[0])
    return out

W = 20
# letter: (width, [(curve, stroke width, _, _)])
G={ # letter: width, strokes(points, width, peak, thorns)
'a':(66,[([(36,-16),(26,40),(12,80),(-6,116)],W*.8,.6,2),([(30,-18),(40,30),(50,80),(72,114)],W*1.25,.5,2),([(-2,74),(30,58),(70,66)],8,.5,0)]),
'n':(64,[([(10,-14),(4,40),(14,80),(2,118)],W,.5,2),([(-6,-10),(20,20),(40,80),(60,112)],W*1.1,.45,1),([(66,-18),(52,20),(60,70),(54,108)],W*.8,.4,2)]),
's':(52,[([(58,-12),(20,-6),(-8,22),(16,42)],W*.9,.55,1),([(4,26),(20,48),(40,48),(52,76)],W*1.15,.5,0),([(48,56),(56,90),(20,104),(-8,112)],W*.9,.4,1)]),
'i':(22,[([(8,-20),(16,30),(6,70),(12,120)],W*1.15,.45,3),([(-6,-2),(10,6),(28,-6)],8,.5,0),([(-6,104),(10,94),(28,106)],8,.5,0)]),
'v':(62,[([(-8,-18),(12,20),(18,70),(34,120)],W*1.25,.42,2),([(72,-20),(54,20),(46,70),(32,118)],W*.8,.4,2)]),
'e':(50,[([(14,-14),(2,30),(16,70),(6,112)],W*1.15,.5,2),([(2,10),(24,2),(58,-14)],W*.75,.35,1),([(6,50),(24,44),(48,52)],W*.65,.35,0),([(2,92),(24,102),(62,112)],W*.8,.35,1)]),
'r':(60,[([(12,-14),(2,40),(16,80),(2,118)],W*1.1,.5,2),([(-4,2),(44,-16),(74,26),(8,56)],W*.95,.5,1),([(12,48),(34,60),(46,90),(72,118)],W*1.05,.45,1)]),
't':(56,[([(-12,-2),(10,8),(46,2),(70,-14)],W*.85,.5,1),([(30,-12),(22,40),(36,80),(26,124)],W*1.15,.4,3)]),
}
G['g']=(60,[([(60,-10),(14,-14),(-8,40),(6,84)],17,.5,0),([(2,70),(10,120),(44,116),(60,96)],16,.45,0),([(58,56),(52,76),(62,96),(54,122)],14,.4,0),([(28,62),(46,54),(74,58)],9,.5,0)])
G['m']=(74,[([(10,-16),(2,40),(12,80),(-4,118)],16,.5,0),([(4,-12),(18,24),(30,50),(38,80)],15,.45,0),([(72,-12),(58,24),(46,50),(38,80)],15,.45,0),([(66,-16),(74,40),(64,80),(80,118)],16,.5,0)])

def ribbon(pts,ws):
    L=[];R=[];n=len(pts)
    for i,p in enumerate(pts):
        a,b=pts[max(0,i-1)],pts[min(n-1,i+1)];d=math.hypot(b[0]-a[0],b[1]-a[1]) or 1
        nx,ny=-(b[1]-a[1])/d,(b[0]-a[0])/d;h=ws[i]/2
        L.append((p[0]+nx*h,p[1]+ny*h));R.append((p[0]-nx*h,p[1]-ny*h))
    return Polygon(L+R[::-1]).buffer(0)

def logo(text,seed=1,lw=5.2,gap=8.5,vein=1.5,kern=-3,wob=2.6,star_r=54,star_w=1.25):
    r=random.Random(seed);sk=[];x=0
    star=None
    for ch in text:
        if ch=='*':                               # an A as an upside-down pentagram
            R=star_r;star=x+R*.95+2;x+=R*1.9+4+kern;continue
        w,ss=G[ch]
        for ps,wd,pk,_ in ss:sk.append(([(a+x,b) for a,b in ps],wd))
        x+=w+kern
    T=x-kern;m=T/2
    def f(a,b):                                   # taller towards both ends
        u=min(1.2,abs(a-m)/m);return a,50+(b-50)*(1.12+.38*u*u)
    P=[];par=[];wid=[];ribs=[]                    # tree nodes; letters are the roots
    for ps,wd in sk:
        c=[f(*p) for p in bez(ps,60)];L=[c[0]]
        for p in c[1:]:
            if math.dist(p,L[-1])>=5.5:L.append(p)
        n=len(L);q=[(a+r.uniform(-wob,wob),b+r.uniform(-1.5,1.5)) for a,b in L]
        k=lw*(.72+.28*min(1,wd/16))
        ws=[k*(.35+.65*math.sin(math.pi*min(1,max(0,i/(n-1))))**.5)*r.uniform(.75,1.25) for i in range(n)];ws[0]=ws[-1]=0
        ribs.append(ribbon(q,ws))
        for p in q:P.append(p);par.append(-1)
    if star:
        cy=f(star,52)[1];pt=[(star+star_r*math.cos(math.pi/2+k*2*math.pi/5),cy+star_r*1.12*math.sin(math.pi/2+k*2*math.pi/5)) for k in range(5)]
        for k in range(5):
            a,b=pt[k],pt[(k+2)%5];n=16;L=[(a[0]+(b[0]-a[0])*i/n+(r.uniform(-.7,.7) if 0<i<n else 0),a[1]+(b[1]-a[1])*i/n+(r.uniform(-.7,.7) if 0<i<n else 0)) for i in range(n+1)]
            ribs.append(ribbon(L,[lw*star_w*(r.uniform(.85,1.15) if 0<i<n else .25) for i in range(n+1)]))
        for a in pt:P.append(a);par.append(-1)     # veins only leave from its five points
    # food for the veins, mirrored so the outline is symmetrical
    A=[]
    ph=[r.uniform(0,6.3) for _ in range(6)]
    while len(A)<9000:
        a=r.uniform(-105,m);b=r.uniform(-130,265);u=(m-a)/m
        rag=9*math.sin(a*.11+ph[0])+7*math.sin(a*.23+ph[1])
        top=-28-46*max(0,u-.25)**1.6+rag;bot=132+40*max(0,u-.25)**1.6-rag+14*math.exp(-(u/.12)**2)
        side=-34+10*math.sin(b*.09+ph[2])+8*math.sin(b*.21+ph[3])
        d=max(top-b,b-bot,(side-a),0)             # how far outside the block
        if d>62 or r.random()>math.exp(-d/20):continue
        A+=[(a,b),(2*m-a,b)]
    sy=.62;S=np.array([1,sy]);A=np.array(A)
    if star:A=A[np.hypot(A[:,0]-star,(A[:,1]-cy)/1.12)>star_r*.97]
    A=A*S;P=[(p[0],p[1]*sy) for p in P];step=3.6
    rs=np.random.RandomState(seed)
    t=cKDTree(P);A=A[t.query(A)[0]>gap*.62]
    for it in range(400):
        t=cKDTree(P);d,i=t.query(A)
        A=A[d>gap*.62];i=i[d>gap*.62];d=d[d>gap*.62]
        near=d<60
        if not near.any():break
        V={}
        for a,k in zip(A[near],i[near]):
            v=a-np.array(P[k]);V[k]=V.get(k,0)+v/np.linalg.norm(v)
        new=0
        for k,v in V.items():
            p=np.array(P[k]);out=np.array([(p[0]-m)/m*.35,(p[1]-50*sy)/60]);v=v/(np.linalg.norm(v)+1e-9)+.35*out+rs.normal(0,.38,2)
            q=p+v/(np.linalg.norm(v)+1e-9)*step
            if t.query(q)[0]<step*.55:continue
            P.append(tuple(q));par.append(k);new+=1
        if not new:break
    n=len(P);kids=[[] for _ in range(n)];size=[1]*n
    for k in range(n-1,-1,-1):
        if par[k]>=0:kids[par[k]].append(k);size[par[k]]+=size[k]
    P=[(a,b/sy) for a,b in P]
    W=lambda k:min(lw*.95,vein*.55+.62*vein*size[k]**.36)
    st=[(k,c) for k in range(n) if par[k]<0 for c in kids[k]]
    while st:
        a,c=st.pop();ch=[a,c]
        while kids[c]:
            ks=sorted(kids[c],key=lambda z:-size[z]);st+=[(c,z) for z in ks[1:]];c=ks[0];ch.append(c)
        if len(ch)<3:continue
        ws=[W(k) if par[k]>=0 else W(ch[1]) for k in ch];ws[-1]=0
        if len(ch)>4:ws[-2]*=.7
        ribs.append(ribbon([P[k] for k in ch],ws))
    for k in range(34):                           # drips
        a=m-r.uniform(0,1.02)*m;u=(m-a)/m;y=r.uniform(96,150)+40*max(0,u-.25)**1.6;l=r.uniform(35,105);w=r.uniform(.6,1.1)
        for z in(a,2*m-a):
            if star and abs(z-star)<star_r*.5:continue
            ribs.append(Polygon([(z-w,y),(z+w,y),(z+.2,y+l),(z-.2,y+l)]))
    return unary_union([g.buffer(0) for g in ribs]).simplify(.22)
def svg(u,label,fill='var(--accent)'):
    a,b,c,d=u.bounds;p='';ox,oy=a-2,b-2
    for g in getattr(u,'geoms',[u]):
        if g.area<5:continue
        for rg in [g.exterior,*[i for i in g.interiors if Polygon(i).area>1.5]]:
            px=py=None;s=''
            for X,Y in rg.coords[:-1]:
                X=round((X-ox)*4);Y=round((Y-oy)*4)
                if px is None:s=f'M{X} {Y}l'
                elif (X,Y)!=(px,py):s+=f'{X-px} {Y-py} '
                px,py=X,Y
            p+=s.replace(' -','-').strip()+'z'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {(c-a+4)*4:.0f} {(d-b+4)*4:.0f}" role="img" aria-label="{label}"><path fill="{fill}" fill-rule="evenodd" d="{p}"/></svg>'
if __name__ == "__main__":
    art = logo("anant*gram", seed=6, lw=5, gap=9.5, vein=2.6, wob=2.6, star_r=66, star_w=1.4)
    open("anantagram/logo.svg", "w").write(svg(art, "Anantagram", "#7c7cff"))
