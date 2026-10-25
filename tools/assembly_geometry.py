"""Continuous 2D geometry for independent physical-jumper checks."""
import math

EPS=1e-8


def point_segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=dx*dx+dy*dy
    if length<EPS:return math.dist(p,a)
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length))
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))


def segment_intersection(a,b,c,d):
    def cross(p,q):return p[0]*q[1]-p[1]*q[0]
    r=(b[0]-a[0],b[1]-a[1]);s=(d[0]-c[0],d[1]-c[1]);off=(c[0]-a[0],c[1]-a[1]);den=cross(r,s)
    if abs(den)>EPS:
        t,u=cross(off,s)/den,cross(off,r)/den
        if -EPS<=t<=1+EPS and -EPS<=u<=1+EPS:return (a[0]+t*r[0],a[1]+t*r[1])
        return None
    if abs(cross(off,r))>EPS:return None
    axis=0 if abs(r[0])>=abs(r[1]) else 1
    lo=max(min(a[axis],b[axis]),min(c[axis],d[axis]));hi=min(max(a[axis],b[axis]),max(c[axis],d[axis]))
    if lo>hi+EPS:return None
    # A representative point for a collinear touch or overlap.
    t=0 if abs(r[axis])<EPS else ((lo+hi)/2-a[axis])/r[axis]
    return (a[0]+t*r[0],a[1]+t*r[1])


def segment_distance(a,b,c,d):
    if segment_intersection(a,b,c,d) is not None:return 0.0
    return min(point_segment_distance(a,c,d),point_segment_distance(b,c,d),point_segment_distance(c,a,b),point_segment_distance(d,a,b))


def outside_disks(a,b,centres,radius):
    """Clip a segment to the portions outside intentional common-joint disks."""
    intervals=[(0.0,1.0)];dx,dy=b[0]-a[0],b[1]-a[1];qa=dx*dx+dy*dy
    if qa<EPS:return []
    for cx,cy in centres:
        px,py=a[0]-cx,a[1]-cy;qb=2*(px*dx+py*dy);qc=px*px+py*py-radius*radius
        discriminant=qb*qb-4*qa*qc
        if discriminant<=0:continue
        root=math.sqrt(discriminant);lo=max(0,(-qb-root)/(2*qa));hi=min(1,(-qb+root)/(2*qa))
        if lo>=hi:continue
        next_intervals=[]
        for u,v in intervals:
            if v<=lo or u>=hi:next_intervals.append((u,v));continue
            if u<lo:next_intervals.append((u,lo))
            if v>hi:next_intervals.append((hi,v))
        intervals=next_intervals
    return [((a[0]+u*dx,a[1]+u*dy),(a[0]+v*dx,a[1]+v*dy)) for u,v in intervals if v-u>EPS]
