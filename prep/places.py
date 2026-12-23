import pyarrow.fs as fs,pyarrow.dataset as ds,pyarrow.compute as pc,os,pickle,collections
from shapely import wkb
s=fs.S3FileSystem(anonymous=True,region='us-west-2',tls_ca_file_path=os.environ.get('SSL_CERT_FILE',''))
d=ds.dataset('overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/',filesystem=s,format='parquet');print(d.schema.names)
W,S,E,N=-122.44,47.49,-122.23,47.735;f=(pc.field('bbox','xmin')<E)&(pc.field('bbox','xmin')>W)&(pc.field('bbox','ymin')<N)&(pc.field('bbox','ymin')>S)
cols=[c for c in('geometry','categories','taxonomy','basic_category','confidence','operating_status') if c in d.schema.names]
r=d.to_table(columns=cols,filter=f).to_pylist();pickle.dump(r,open('/tmp/s/places.pkl','wb'));print(len(r),r[0])
g=lambda x:x.get('basic_category') or (x.get('categories') or {}).get('primary')
print(collections.Counter(map(g,r)).most_common(150))
