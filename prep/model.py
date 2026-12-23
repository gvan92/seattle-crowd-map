"""Build model.json: the usual number of people away from home, per map square and hour.
Sources: LEHD jobs 2024, Census 2020 population centers, Overture places, BLS time use table A-3 (2025),
Downtown Seattle Association dashboards (Placer.ai). Numbers marked (assumed) are judgement calls."""
import csv,gzip,json,pickle,collections
from shapely import wkb
from shapely.geometry import shape,Point,Polygon
from shapely.prepared import prep
geo=json.load(open('/tmp/s/site/data/geo.json'));H=geo['hood'];city=prep(Polygon([(o,a) for a,o in geo['city'][0]]))
near=lambda a,o:min(H,key=lambda n:(H[n][0]-a)**2+((H[n][1]-o)*.674)**2)
DT={'Downtown','Belltown','South Lake Union','First Hill','Chinatown-ID','Uptown'}
DLA,DLO=.00225,.00334
cell=lambda a,o:(int(a//DLA),int(o//DLO)); mid=lambda c:((c[0]+.5)*DLA,(c[1]+.5)*DLO)
F=['office','service','eat','night','shop','fun','learn','school','home'];G=collections.defaultdict(lambda:collections.Counter())
RES=816600                       # Washington OFM, April 1 2025
ATTEND_DT=147000                 # DSA June 2026: average weekday workers downtown
# jobs
x={r['tabblk2020']:r for r in csv.DictReader(gzip.open('/tmp/s/c/wa_xwalk.csv.gz','rt')) if r['cty']=='53033' and 'Seattle city' in r['stplcname']}
OFF=('CNS09','CNS10','CNS11','CNS12','CNS13','CNS20','CNS04','CNS06')
for r in csv.DictReader(gzip.open('/tmp/s/c/wa_wac_S000_JT00_2024.csv.gz','rt')):
    b=x.get(r['w_geocode'])
    if not b: continue
    a,o=float(b['blklatdd']),float(b['blklondd']);n=int(r['C000']);of=sum(int(r[k]) for k in OFF)
    c=cell(a,o);ring=[c]
    if n>8000: ring=[(c[0]+i,c[1]+j) for i in(-1,0,1) for j in(-1,0,1)]   # big employers report all staff at one address
    for q in ring: G[q]['office']+=of/len(ring);G[q]['service']+=(n-of)/len(ring)
# homes
for r in csv.DictReader(open('/tmp/s/c/bg.txt',encoding='utf-8-sig')):
    if r['COUNTYFP']=='033':
        a,o=float(r['LATITUDE']),float(r['LONGITUDE'])
        if 47.49<a<47.735 and -122.44<o<-122.23 and city.contains(Point(o,a)): 
            c=cell(a,o)
            for i in(-1,0,1):
                for j in(-1,0,1): G[(c[0]+i,c[1]+j)]['home']+=int(r['POPULATION'])/9
# places
W={'eat':dict(restaurant=1,casual_eatery=1,coffee_shop=.8,cafe=.8,fast_food_restaurant=1,food_truck_stand=.3,bar=.5,brewery=.7),
'night':dict(bar=1,lounge=1,dance_club=3,music_venue=2,brewery=.6,restaurant=.12,theatre_venue=1.5,movie_theater=2),
'shop':dict(fashion_and_apparel_store=1,food_and_beverage_store=2,hardware_home_and_garden_store=.7,shopping=1,shopping_mall=15,convenience_store=.6,pharmacy_and_drug_store=1,specialty_store=.6,electronics_store=.6,books_music_and_video_store=.8,farmers_market=3,flowers_and_gifts_store=.4,sporting_goods_store=.8,personal_or_beauty_service=.4,bank_or_credit_union=.4),
'fun':dict(park=2,gym=1,sport_or_fitness_facility=1,fitness_studio=.6,museum=5,library=2,arts_and_entertainment=1.5,art_gallery=.4,stadium_arena=2,event_venue=1,community_center=1.5,beach=2,marina=.5,christian_place_of_worship=.5,playground=.5,historic_site=.5,movie_theater=2,performing_arts_venue=1.5),
'learn':dict(college_university=1,campus_building=1.5),'school':dict(elementary_school=1,high_school=2.2,middle_school=1.7)}
for r in pickle.load(open('/tmp/s/places.pkl','rb')):
    if (r['confidence'] or 0)<.6 or r['operating_status'] in('permanently_closed','closed'): continue
    p=wkb.loads(r['geometry'])
    if city.contains(p):
        for f,w in W.items():
            if r['basic_category'] in w: G[cell(p.y,p.x)][f]+=w[r['basic_category']]
T={f:sum(g[f] for g in G.values()) for f in F}
jobsDT=sum(g['office']+g['service'] for c,g in G.items() if near(*mid(c)) in DT);att=ATTEND_DT/jobsDT;print('downtown jobs',round(jobsDT),'attendance',round(att,3),{k:round(v) for k,v in T.items()})
OUT_ATT=.55  # (assumed) outside downtown, fewer desk jobs done from home
cells=[]
for c,g in G.items():
    a,o=mid(c)
    if not city.contains(Point(o,a)) and sum(g[f] for f in F[:2])<50: continue
    k=att if near(a,o) in DT else OUT_ATT
    v=[g['office']*k,g['service']*k]+[1e6*g[f]/T[f] for f in F[2:]]
    if sum(v)>3: cells.append([round(a,5),round(o,5)]+[round(z) for z in v])
# BLS A-3, 2025, percent of people 15+, midnight to 11 PM
buy=[.2,0,0,0,.2,.1,.4,1.3,2.2,4.5,6.2,7.4,7.2,6.4,6.4,6.3,6.7,6.4,4.5,3,1.8,.8,.7,.4]
eat=[.7,.2,.4,.2,.4,1.1,2.5,5,7.6,6.7,5.8,6.9,14.4,9.9,5.3,4.7,5.4,9.3,15.3,13.9,9.1,4.9,2.6,.7]
lei=[7.1,3.5,2.1,1.6,1.3,2.6,5.5,8.4,11.7,14.9,18.8,20.4,20.8,24.2,27.8,30.2,31.9,33.9,37.6,45.1,52.4,48.5,31.8,16.2]
edu=[.2,.1,0,0,0,.1,.3,1.4,2.8,3.9,4.5,4.6,4.4,4,3.9,2.7,1.9,1.9,1.6,1.3,1.1,1.5,1,.4]
AWAY=dict(buy=.9,eat=.3,lei=.2,edu=.6)            # (assumed) share of each done away from home
B=RES*1.15                                          # (assumed) residents plus 15% visitors and commuters staying on
R=lambda xs,s:[round(B*x/100*s) for x in xs]
late=[1,1,1,.8,.3]+[0]*14+[.2,.4,.6,.8,.95]         # share of leisure away that is nightlife
leis=R(lei,AWAY['lei'])
work_office=[.02,.02,.02,.02,.03,.06,.18,.45,.78,.88,.9,.9,.85,.88,.88,.82,.68,.4,.18,.1,.07,.05,.04,.03]
work_service=[.09,.08,.07,.07,.08,.13,.27,.45,.58,.63,.65,.67,.67,.67,.66,.62,.57,.5,.42,.37,.32,.26,.2,.13]
m=dict(cells=cells,fields=F,
 curves=dict(office=work_office,service=work_service,eat=R(eat,AWAY['eat']),night=[round(a*b) for a,b in zip(leis,late)],shop=R(buy,AWAY['buy']),
  fun=[round(a*(1-b)*.7) for a,b in zip(leis,late)],learn=R(edu,AWAY['edu']),
  school=[0]*8+[65000,72000,72000,72000,72000,72000,65000,25000,8000]+[0]*7,
  home=[round(a*(1-b)*.3+B*c) for a,b,c in zip(leis,late,[.002]*6+[.01,.02,.02]+[.02]*10+[.015,.01,.006,.004,.003])]),
 days=dict(weekday=dict(office=1,service=1,eat=.93,night=.8,shop=.95,fun=.92,learn=1.3,school=1,home=1),
  sat=dict(office=.14,service=.72,eat=1.25,night=1.7,shop=1.2,fun=1.25,learn=.25,school=0,home=1),
  sun=dict(office=.12,service=.66,eat=1.12,night=1.2,shop=1.1,fun=1.2,learn=.3,school=0,home=1),
  holiday=dict(office=.05,service=.35,eat=.5,night=.4,shop=.25,fun=.6,learn=0,school=0,home=1)))
json.dump(m,open('/tmp/s/site/data/model.json','w'),separators=(',',':'))
def out(day,h,only=None):
    return {f:round(sum(c[2+i]*(1 if i<2 else 1e-6)*m['curves'][f][h]*m['days'][day][f] for c in cells if not only or near(c[0],c[1]) in only)) for i,f in enumerate(F)}
if __name__=='__main__':
    print(len(cells),'cells')
    for d in('weekday','sat','sun','holiday'): print(d,{h:sum(out(d,h).values()) for h in(3,8,10,13,17,20,23)})
    print('weekday 1 PM',out('weekday',13));print('weekday 11 PM',out('weekday',23))
    e=[out('weekday',h,DT) for h in range(24)];w=[a['office']+a['service'] for a in e];n=[sum(a[f] for f in('eat','night','shop','fun','home')) for a in e]
    print('downtown workers present',max(w),'visitors+residents out',n,'person-hours',sum(n))
