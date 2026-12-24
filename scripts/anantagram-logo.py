"""Grows the Anantagram logo: anantagram/logo.svg, and the link preview's thicker version (og.svg, screenshot it at 1200x630).

    pip install numpy scipy shapely && python3 scripts/anantagram-logo.py [og.svg]

1. logo() draws the word flat: five letters and four around an A that is a pentagram, on a curve, bigger towards the ends.
   Strokes break like lightning, run on into branches and horns, and fine veins fill the gaps. LOGO holds the settings;
   another seed grows another logo.
2. bend() wraps that round a horseshoe and looks into it, so the ends come towards you.
3. svg3() writes it, darker where it is further away; with layers it gets thickness.
"""
import math, random, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import contains_xy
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

def crackle(r,pts,rough,mn=7):
    """Midpoint displacement: breaks at every scale, so no two kinks are alike."""
    out=[pts[0]]
    def split(a,b,k):
        l=math.dist(a,b)
        if l<mn*r.uniform(.8,2.1):out.append(b);return
        t=r.uniform(.33,.67);o=l*rough*r.gauss(0,1)*.5;o=max(-l*.3,min(l*.3,o))
        m=(a[0]+(b[0]-a[0])*t-(b[1]-a[1])/l*o,a[1]+(b[1]-a[1])*t+(b[0]-a[0])/l*o);split(a,m,k+1);split(m,b,k+1)
    for a,b in zip(pts,pts[1:]):split(a,b,0)
    return out
def grow(r,x,y,ang,ln,w,depth,curl=0,fork=.3,nodes=None,jag=.42):
    out=[];pts=[(x,y)];ws=[0 if w>7 else w*.8];d=0;j=0;side=r.choice((-1,1))
    while d<ln:
        st=r.uniform(4,13)*(.6+.4*min(1,ln/120));d+=st;t=min(1,d/ln);j=-j*.55+r.gauss(0,jag);a=ang+curl*t+j
        x+=math.cos(a)*st;y+=math.sin(a)*st;pts.append((x,y));ws.append(w*(min(1,.3+t*5) if w>7 else 1)*(1-t)**.8*r.uniform(.75,1.25))
        if nodes is not None:nodes.append((x,y))
        if depth and .06<t<.9 and r.random()<fork:
            side=-side if r.random()<.75 else side
            out+=grow(r,x,y,a+side*r.uniform(.35,1.15),ln*(1-t*.7)*r.choice((.12,.18,.3,.42,.6))+5,ws[-1]*r.uniform(.5,.85),depth-1,-side*r.uniform(0,.9),fork,nodes,jag)
    ws[-1]=0;return out+[ribbon(pts,ws)]
def logo(seed,H=330,bow=60,lean=.8,inner=.9,outer=1.75,power=1.5,lw=5.2,star=1.15,horns=(),reach=26,gap=9.5,vein=1.5,hair=26,drips=26,rough=.3,tight=.86,starw=1.35,noise=30,armw=55,fray=0,sparks=0):
    r=random.Random(seed);rs=np.random.RandomState(seed);ribs=[];N=[]
    S=lambda u:inner+(outer-inner)*min(1.15,abs(u))**power
    def world(u,dx,dy,rot=0):
        X=u*H;Y=bow*u*u;th=math.atan(2*bow*u/H)*lean+rot;return X+dx*math.cos(th)-dy*math.sin(th),Y+dx*math.sin(th)+dy*math.cos(th)
    # the star in the middle, five letters squeezed in on one side and four on the other
    h0=50*star;arm=armw*star
    for sgn,word in((-1,'tnana'),(1,'gram')):
        raw=[];x=0
        for i,ch in enumerate(word):
            s=S((i+1)/len(word));wd=G[ch][0]*s;raw.append((ch,x+wd/2,wd));x+=wd
        k=(H-arm*.8)/x
        for i,(ch,c,wd) in enumerate(raw):
            u=sgn*(arm*.8+c*k)/H;s=S(u);sx=wd*k/G[ch][0]*(1/tight if ch in'na' else 1.08);rot=r.uniform(-.09,.09);off=r.uniform(-6,6)*s
            for ps,w0,pk,_ in G[ch][1]:
                P=[world(u,(a-G[ch][0]/2)*sx+r.uniform(-2,2),(b-50)*s+off,rot) for a,b in bez(ps,7)]
                q=crackle(r,P,rough,6);n=len(q);k0=lw*(.55+.6*min(1,w0/17))*(.75+.35*s);pm=r.uniform(.3,.65)
                ws=[k0*(.12+math.sin(math.pi*min(1,max(0,(i/(n-1))**(math.log(.5)/math.log(pm)))))**.7)*r.uniform(.7,1.3) for i in range(n)];ribs.append(ribbon(q,ws));N+=q
                for e,(p,b) in enumerate(((q[0],P[1]),(q[-1],P[-2]))):      # every stroke runs on into a branch
                    a=math.atan2(p[1]-b[1],p[0]-b[0]);L=reach*s*math.exp(r.gauss(-.1,.65))*(.5+abs(u));L*=(1 if w0>10 else .6)
                    ribs+=grow(r,*p,a+r.uniform(-.25,.25)+sgn*(.25 if math.sin(a)>0 else -.25)*-abs(u),L,k0*.62,2,r.uniform(-.7,.7),.3,N)
    LN=list(N)
    for _ in range(noise):                          # stray strokes, as heavy as the letters, for the eye to trip over
        p=r.choice(LN);u=p[0]/H
        if abs(p[0])<arm*1.05:continue
        out=math.atan2(p[1]-bow*u*u,p[0]*.35);ribs+=grow(r,*p,out+r.uniform(-1,1),r.uniform(28,85)*S(u)*.8,lw*r.uniform(.5,.95),2,r.uniform(-1.2,1.2),.3,N)
    for ang,ln,w,curl,u,v in horns:                 # same plan on both sides, never the same horn
        for sgn in(-1,1):
            p=world(sgn*u*r.uniform(.94,1.04),0,v*50*S(u)*r.uniform(.85,1.1));a=ang+r.uniform(-.16,.16);a=a if sgn>0 else math.pi-a;p=min(LN,key=lambda z:math.dist(z,p))
            for lo,hi,k in((10,22,.8),(24,42,.65),(44,70,.5)):   # roots, so a horn grips the letter it grows from
                c=[z for z in LN if lo<math.dist(z,p)<hi and math.cos(math.atan2(z[1]-p[1],z[0]-p[0])-a)<.35]
                if c:z=min(c,key=lambda z:math.cos(math.atan2(z[1]-p[1],z[0]-p[0])-a));q=(p[0]+math.cos(a)*9,p[1]+math.sin(a)*9);ribs.append(ribbon([q,p,((p[0]+z[0])/2+2,(p[1]+z[1])/2-2),z],[w*.3,w*k*.8,w*k*.5,0]))
            ribs+=grow(r,*p,a,ln*r.uniform(.78,1.22),w*r.uniform(.85,1.15),3,sgn*curl*r.uniform(.7,1.3),.36,N,.36)
    # the A
    top,low=(-h0*1.32,h0*1.12);y=top+(low-top)*.56;ft=46*star;pt=[(0,top),(arm,y+r.uniform(-4,4)),(ft,low),(-ft,low+r.uniform(-3,5)),(-arm,y+r.uniform(-4,4))]
    SQ=[]
    for a,b,w in((0,2,1.3),(0,3,1.3),(4,1,1.1),(1,3,.85),(4,2,.85)):
        q=crackle(r,[pt[a],pt[b]],.11,9);n=len(q);SQ.append(q);ribs.append(ribbon(q,[lw*starw*w*(.4 if i in(0,n-1) else r.uniform(.75,1.25)) for i in range(n)]))
    for p,a,l in zip(pt,(-math.pi/2,-.25,1.2,1.95,math.pi+.25),(40,20,44,40,20)):ribs+=grow(r,*p,a+r.uniform(-.2,.2),l*star*r.uniform(.7,1.3),lw*starw*.9,2,r.uniform(-.4,.4),.3,N)
    hole=Polygon([pt[0],(ft*.6,y-6),pt[1],(ft*.95,y+14),pt[2],pt[3],(-ft*.95,y+14),pt[4],(-ft*.6,y-6)]).buffer(7)
    # hairline veins in the gaps, out to a ragged edge
    ph=[r.uniform(0,6.3) for _ in range(8)];nz=lambda u,k:abs(math.sin(u*5+ph[k])+.7*math.sin(u*11+ph[k+1])+.6*math.sin(u*23+ph[k+2]))
    A=[]
    while len(A)<11000:
        u=r.uniform(-1.18,1.18);s=S(u);e=hair*s*(.25+nz(u,0 if (up:=r.random()<.5) else 4));v=r.uniform(0,58*s+e)*(-1 if up else 1);
        if fray and abs(u)>1.18-fray*(.25+.75*abs(math.sin(v*.045+ph[1]+(u>0)*2)+.6*math.sin(v*.11+ph[3])))/1.2-fray*(v/(58*s))**2*.6:continue
        A.append(world(u,0,v))
    A=np.array(A);A=A[~contains_xy(hole,A[:,0],A[:,1])];P=list(N);par=[-1]*len(P);t=cKDTree(P);A=A[t.query(A)[0]>gap*.6]
    for it in range(260):
        if not len(A):break
        t=cKDTree(P);d,i=t.query(A);kq=d>gap*.6;A=A[kq];i=i[kq];d=d[kq];near=d<48
        if not near.any():break
        V={}
        for a,k in zip(A[near],i[near]):
            v=a-np.array(P[k]);V[k]=V.get(k,0)+v/np.linalg.norm(v)
        new=0
        for k,v in V.items():
            v=v/(np.linalg.norm(v)+1e-9)+rs.normal(0,.6,2);q=np.array(P[k])+v/(np.linalg.norm(v)+1e-9)*4
            if t.query(q)[0]<2.4:continue
            P.append(tuple(q));par.append(k);new+=1
        if not new:break
    n=len(P);kids=[[] for _ in range(n)];sz=[1]*n
    for k in range(n-1,-1,-1):
        if par[k]>=0:kids[par[k]].append(k);sz[par[k]]+=sz[k]
    st=[(k,c) for k in range(n) if par[k]<0 for c in kids[k]];tips=[]
    while st:
        a,c=st.pop();ch=[a,c]
        while kids[c]:
            ks=sorted(kids[c],key=lambda z:-sz[z]);st+=[(c,z) for z in ks[1:]];c=ks[0];ch.append(c)
        w=min(lw*.8,vein*(.6+.45*sz[ch[1]]**.36));q=[P[ch[0]]]+[P[k] for k in ch[1:-1] if r.random()<.62]+[P[ch[-1]]];m=len(q)-1
        ribs.append(ribbon(q,[w*(1-i/m)**.6*r.uniform(.8,1.25) for i in range(m+1)]));tips.append(P[ch[-1]])
    art=unary_union([g.buffer(0) for g in ribs]).buffer(.3).buffer(-.12)
    parts=[g for g in getattr(art,'geoms',[art]) if g.area>260];cloud=[p for g in parts for p in g.exterior.coords]
    lows=[p for p in cloud if p[1]>bow*(p[0]/H)**2+36*S(p[0]/H)];dr=[]
    for p in r.sample(lows,min(drips,len(lows))):   # drips hang from something
        l=r.choice((14,22,34,55,80))*r.uniform(.7,1.3);w=r.uniform(.5,1.05);dr.append(Polygon([(p[0]-w,p[1]-3),(p[0]+w,p[1]-3),(p[0]+.15,p[1]+l),(p[0]-.15,p[1]+l)]))
    if sparks:                                      # offshoots on the star, drawn with their own dice so the rest stays the same
        r2=random.Random(sparks);mid=(0,(top+low)/2)
        for q in SQ:
            for a,p,b in zip(q,q[1:],q[2:]):
                if r2.random()>.8:continue
                t=math.atan2(b[1]-a[1],b[0]-a[0]);side=r2.choice((-1,1));inside=math.cos(t+side*1.57-math.atan2(mid[1]-p[1],mid[0]-p[0]))>0
                L=r2.choice((9,14,20,30))*r2.uniform(.8,1.3)*(.95 if inside else 1.6)
                dr+=grow(r2,*p,t+side*r2.uniform(.7,1.35),L,lw*starw*r2.uniform(.45,.7),1 if L>12 else 0,r2.uniform(-.8,.8),.35,None,.4)
        dr=[g.buffer(0) for g in dr]
    return unary_union(parts+dr).simplify(.22)

LOGO=dict(seed=8,sparks=4,bow=-80,lw=5,gap=7.5,vein=2,hair=30,noise=46,star=1.3,H=320,horns=[(-.45,270,18,-2.0,.98,-.9),(-.15,150,11,-.7,1.02,-.1),(.45,160,12,.5,1,.6),(1.0,190,14,.6,.86,.9),(1.4,150,10,.2,.45,.9),(1.6,130,9,.3,.2,1)])
def bend(art,turn,near,eye,ends=True):
    """Wrap the flat logo round a horseshoe and look at it. turn: how far the ends come round (degrees);
    near: how much bigger the closest part is than the furthest; eye: height of the viewer (y grows down)."""
    a,b,c,d=art.bounds;m=0;half=max(-a,c);T=math.radians(turn);R=half/T;dep=R*(1-math.cos(T))   # depth between middle and ends
    D=dep*near/(near-1)                                       # distance to the furthest part
    def f(P):
        import numpy as np
        ph=(P[:,0]-m)/R;z=R*(1-np.cos(ph));k=D/(D-z) if ends else D/(D-dep+z)
        return np.stack([R*np.sin(ph)*k,(P[:,1]-eye)*k],1)
    g=shapely.transform(shapely.segmentize(art,6),f);return shapely.make_valid(g).simplify(.18)
def path(u,ox,oy,q=3):
    p=''
    for g in getattr(u,'geoms',[u]):
        if g.geom_type!='Polygon' or g.area<3:continue
        for rg in [g.exterior,*[i for i in g.interiors if shapely.Polygon(i).area>1.2]]:
            px=None;s=''
            for X,Y in rg.coords[:-1]:
                X=round((X-ox)*q);Y=round((Y-oy)*q)
                if px is None:s=f'M{X} {Y}l'
                elif (X,Y)!=(px,py):s+=f'{X-px} {Y-py} '
                px,py=X,Y
            p+=s.replace(' -','-').strip()+'z'
    return p
def svg3(u,mid,end,layers=0,step=.008,vy=0,side=('#2a2780','#3f3bb0'),q=3):
    a,b,c,d=u.bounds;pad=4;half=max(-a,c);ox,oy=-half-pad,b-pad;W,H=(2*half+2*pad)*q,(d-b+2*pad)*q
    grad=lambda i,m,e:f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="0" x2="{W:.0f}" y1="0" y2="0"><stop offset="0" stop-color="{e}"/><stop offset=".5" stop-color="{m}"/><stop offset="1" stop-color="{e}"/></linearGradient>'
    cx,cy=W/2,(vy-oy)*q;D=path(u,ox,oy,q)
    body=''.join(f'<use href="#p" fill="url(#s)" transform="translate({cx*(1-k):.1f} {cy*(1-k):.1f}) scale({k:.4f})"/>' for k in[1-step*i for i in range(layers,0,-1)])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Anantagram"><defs><path id="p" fill-rule="evenodd" d="{D}"/>{grad("g",mid,end)}{grad("s",*side) if layers else ""}</defs>{body}<use href="#p" fill="url(#g)"/></svg>'
if __name__ == "__main__":
    shape = bend(logo(**LOGO), 74, 2.15, 105)
    open("anantagram/logo.svg", "w").write(svg3(shape, "#6663e6", "#9393ff"))
    if len(sys.argv) > 1: open(sys.argv[1], "w").write(svg3(shape, "#7f7fff", "#a6a6ff", 22, .0024, 0))
