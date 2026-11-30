"""Device units are 0.1 mm at PDF resolution 254 dpi. Radius 26 units."""
import math

def layout(anchors):
    groups=[]
    for i,(x,y) in sorted(enumerate(anchors),key=lambda v:(v[1][1],v[1][0])):
        group=next((g for g in groups if any(abs(x-anchors[j][0])<250 and abs(y-anchors[j][1])<130 for j in g)),None)
        if group is None: groups.append([i])
        else: group.append(i)
    result=[None]*len(anchors)
    for g in groups:
        g.sort(key=lambda i:(anchors[i][0],anchors[i][1],i))
        centre=sum(anchors[i][0] for i in g)/len(g)
        half=(len(g)-1)*65
        centre=max(240+half,min(3860-half,centre))
        y=max(370,min(anchors[i][1] for i in g)-150)
        for k,i in enumerate(g): result[i]=(centre-half+130*k,y)
    # Keep separate clusters clear too, lifting only when needed.
    for i,(x,y) in enumerate(result):
        while any(math.hypot(x-a,y-b)<95 for a,b in result[:i]):
            y-=100
            if y<350: raise ValueError('No clear balloon row at this scale')
        result[i]=(x,y)
    # Uncross leaders by exchanging row slots. Objects and numbers do not move.
    def score(pos):
        m=metrics(anchors,pos)
        distance=sum(math.hypot(x-a,y-b) for (x,y),(a,b) in zip(anchors,pos))
        return (m['leader_crossings'],distance)
    for iteration in range(80):
        best=score(result);pair=None
        for i in range(len(result)):
            for j in range(i):
                result[i],result[j]=result[j],result[i]
                candidate=score(result)
                result[i],result[j]=result[j],result[i]
                if candidate<best:best=candidate;pair=(i,j)
        if pair is None:break
        i,j=pair;result[i],result[j]=result[j],result[i]
    return result

def metrics(anchors,positions):
    gaps=[math.hypot(x-a,y-b)-52 for i,(x,y) in enumerate(positions) for a,b in positions[:i]]
    def cross(a,b,c,d):
        def orient(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
        return orient(a,b,c)*orient(a,b,d)<-1e-6 and orient(c,d,a)*orient(c,d,b)<-1e-6
    return {'count':len(positions),'overlap_pairs':sum(g<0 for g in gaps),
        'minimum_edge_gap_mm':min(gaps)/10 if gaps else None,
        'leader_crossings':sum(cross(positions[i],anchors[i],positions[j],anchors[j]) for i in range(len(positions)) for j in range(i)),
        'positions_paper_mm':[[x/10,y/10] for x,y in positions],
        'anchors_paper_mm':[[x/10,y/10] for x,y in anchors]}
