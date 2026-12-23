import pyarrow.fs as fs,pyarrow.dataset as ds,pyarrow.compute as pc,os,time,pickle
from shapely import wkb
s=fs.S3FileSystem(anonymous=True,region='us-west-2',tls_ca_file_path=os.environ.get('SSL_CERT_FILE',''))
W,S,E,N=-122.46,47.47,-122.20,47.76
def get(theme,typ,cols,flt=None):
    t0=time.time();d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={theme}/type={typ}/',filesystem=s,format='parquet')
    f=(pc.field('bbox','xmin')<E)&(pc.field('bbox','xmax')>W)&(pc.field('bbox','ymin')<N)&(pc.field('bbox','ymax')>S)
    if flt is not None:f=f&flt
    r=d.to_table(columns=cols,filter=f).to_pylist();print(typ,len(r),round(time.time()-t0),flush=True);return r
o={}
o['water']=get('base','water',['geometry','subtype','names'])
o['park']=get('base','land_use',['geometry','subtype','class','names'],pc.field('subtype')=='park')
o['hood']=get('divisions','division',['geometry','subtype','names','population'],pc.field('subtype').isin(['neighborhood','macrohood','microhood','locality']))
o['area']=get('divisions','division_area',['geometry','subtype','names'],pc.field('subtype').isin(['locality']))
pickle.dump(o,open('/tmp/s/ov.pkl','wb'))
