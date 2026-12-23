"""Typical paid-parking use per block, weekday and hour, from the city's last-30-days data."""
import json,glob,re,base64,collections,datetime as D
S=collections.defaultdict(lambda:collections.defaultdict(list));info={}
for f in glob.glob('/tmp/s/park/*.json'):
    for r in json.load(open(f)):
        m=re.findall(r'-?\d+\.\d+',json.dumps(r.get('l') or ''))
        if len(m)<2 or 'o' not in r: continue
        t=D.datetime.fromisoformat(r['t'][:19]);k=r['k'];info[k]=(round(float(m[1]),5),round(float(m[0]),5),int(r.get('s') or 0),r.get('a'))
        S[k][(t.weekday(),t.hour)].append(min(float(r['o']),1.3*max(1,int(r.get('s') or 1))))
ks=sorted(info);buf=bytearray()
for k in ks:
    for d in range(6):
        for h in range(8,22):
            v=S[k].get((d,h));buf.append(min(255,round(4*sum(v)/len(v))) if v else 0)
json.dump({'about':'typical paid cars x4, Mon-Sat, 8:00-21:59','at':[info[k][:2] for k in ks],'d':base64.b64encode(buf).decode()},open('/tmp/s/site/data/parking.json','w'),separators=(',',':'))
tot=lambda d,h:sum(sum(v)/len(v) for k in ks for v in [S[k].get((d,h))] if v)
print(len(ks),'blocks',sum(info[k][2] for k in ks),'spaces');print({h:round(tot(1,h)) for h in range(8,22)});print('Sat',{h:round(tot(5,h)) for h in range(8,22)})
