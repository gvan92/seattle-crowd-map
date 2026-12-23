import pickle,json,csv
from collections import Counter,defaultdict
from shapely import wkb
from shapely.geometry import box,LineString
from shapely.ops import unary_union
o=pickle.load(open('/tmp/s/ov.pkl','rb'));B=box(-122.46,47.47,-122.20,47.76)
r=lambda cs:[[round(y,5),round(x,5)] for x,y in cs]
def polys(gs,mn,tol):
    u=unary_union([g.buffer(0) for g in gs]).intersection(B).simplify(tol);out=[]
    for p in getattr(u,'geoms',[u]):
        if p.geom_type=='Polygon' and p.area>mn: out.append([r(p.exterior.coords)]+[r(h.coords) for h in p.interiors if box(*h.bounds).area>2e-7])
    return out
ge=lambda k:[g for g in (wkb.loads(x['geometry']) for x in o[k]) if 'Polygon' in g.geom_type]
sea=[wkb.loads(x['geometry']) for x in o['area'] if x['names']['primary']=='Seattle'][0]
want={'Ballard','Fremont','Wallingford','Green Lake','University District','Ravenna','Northgate','Greenwood','Lake City','Capitol Hill','First Hill','Belltown','South Lake Union','Uptown','Queen Anne','Magnolia','Eastlake','Central District','Chinatown-International District','Central Business District','Pioneer Square','SoDo','SODO','Industrial District','Beacon Hill','Mount Baker','Columbia City','Othello','Rainier Beach','Georgetown','South Park','West Seattle','Alaska Junction','Alki','Delridge','White Center','Madison Park','Madrona','Montlake','Roosevelt','Phinney Ridge','Bitter Lake','Seward Park','Interbay','Admiral','Highland Park','Sand Point','Haller Lake','Pinehurst','Maple Leaf','Crown Hill','High Point','Laurelhurst'}
ren={'Central Business District':'Downtown','Chinatown-International District':'Chinatown-ID','SODO':'SoDo'}
hood={}
for x in o['hood']:
    n=x['names']['primary'];g=wkb.loads(x['geometry'])
    if n in want and (sea.buffer(.01).contains(g)) : hood.setdefault(ren.get(n,n),[round(g.y,5),round(g.x,5)])
print(sorted(hood),want-{x['names']['primary'] for x in o['hood']})
trips=list(csv.DictReader(open('/tmp/s/gtfs/trips.txt')));use=defaultdict(Counter)
for t in trips:use[t['route_id']][t['shape_id']]+=1
pts=defaultdict(list)
for x in csv.DictReader(open('/tmp/s/gtfs/shapes.txt')):pts[x['shape_id']].append((int(x['shape_pt_sequence']),float(x['shape_pt_lon']),float(x['shape_pt_lat'])))
ls=[LineString([p[1:] for p in sorted(pts[s])]) for c in use.values() for s,_ in c.most_common(2) if len(pts[s])>1]
u=unary_union([l.intersection(B).simplify(.00008) for l in ls]);from shapely.ops import linemerge
u=linemerge([g for g in u.geoms if g.geom_type=='LineString']).simplify(.00006)
lines=[[[round(y,4),round(x,4)] for x,y in g.coords] for g in getattr(u,'geoms',[u]) if g.length>.0015]
routes={x['route_id']:x['route_short_name'] for x in csv.DictReader(open('/tmp/s/gtfs/routes.txt'))}
city=[r(p.exterior.coords) for p in getattr(sea.simplify(.0002),'geoms',[sea.simplify(.0002)])]
g=dict(water=polys(ge('water'),2e-6,.00012),park=polys(ge('park'),4e-6,.0002),hood=hood,lines=lines,routes=routes,city=city)
json.dump(g,open('/tmp/s/site/data/geo.json','w'),separators=(',',':'));print({k:(len(v),len(json.dumps(v))) for k,v in g.items()})
