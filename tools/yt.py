"""Reads the channel's public YouTube pages and refreshes the video parts of index.html.
Run from the site folder: python3 tools/yt.py   (no key needed; the last good videos.json is kept if YouTube does not answer)"""
import html,json,re,os,sys,urllib.request,datetime
CID='UCl54Xt1IWneEDdbdF710HxA';CH='https://www.youtube.com/@NorthBound-e4i'
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36','Accept-Language':'en-US','Cookie':'SOCS=CAI'}
E=lambda s:html.escape(s).replace(' — ','&nbsp;— ')
M='January February March April May June July August September October November December'.split()
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read().decode('utf8','ignore')
def num(s):
  m=re.match(r'([\d.,]+)\s*(K|M)?',s or '');return int(float(m[1].replace(',',''))*{'K':1e3,'M':1e6}.get(m[2],1)) if m else 0
def fetch(old):
  V={v['id']:v for v in old}
  t=get('https://www.youtube.com/feeds/videos.xml?channel_id='+CID)
  for e in t.split('<entry>')[1:]:
    g=lambda p:html.unescape((re.search(p,e) or ['',''])[1])
    i=g(r'<yt:videoId>(.*?)<')
    if '/shorts/' in g(r'<link rel="alternate" href="(.*?)"'): V.pop(i,None);continue
    V.setdefault(i,{'id':i}).update(title=g(r'<media:title>(.*?)<') or g(r'<title>(.*?)<'),date=g(r'<published>(.*?)<')[:10],views=int(g(r'views="(\d+)"') or 0))
  try:
    d=json.loads(re.search(r'var ytInitialData = (\{.*?\});</script>',get(CH+'/videos'))[1]);L=[]
    def w(o):
      if isinstance(o,dict):
        if 'lockupViewModel' in o:L.append(o['lockupViewModel'])
        for v in o.values():w(v)
      elif isinstance(o,list):
        for v in o:w(v)
    w(d)
    for l in L:
      s=json.dumps(l);v=V.setdefault(l['contentId'],{'id':l['contentId'],'date':''});v['title']=l['metadata']['lockupMetadataViewModel']['title']['content']
      m=re.search(r'"text": "(\d+:\d\d(?::\d\d)?)"',s);v['len']=m[1] if m else v.get('len','')
      m=re.search(r'"content": "([\d.,]+[KM]?)"\}, "accessibilityLabel": "[^"]*views"',s);v['views']=max(v.get('views',0),num(m[1]) if m else 0)
  except Exception as x: print('length and older views not refreshed:',x)
  return sorted(V.values(),key=lambda v:v.get('date',''),reverse=True)
def day(s): y,m,d=s.split('-');return f'{int(d)} {M[int(m)-1]} {y}'
def vw(n): return f'{n/1000:.1f}'.rstrip('0').rstrip('.')+'K' if n>=1000 else str(n)
U=lambda i:'https://www.youtube.com/watch?v='+i
T=lambda i,q='hq720':f'https://i.ytimg.com/vi/{i}/{q}.jpg'
PLAY='<svg class="ply" viewBox="0 0 80 80" aria-hidden="true"><circle cx="40" cy="40" r="38" fill="#071226e6" stroke="#ffb01f" stroke-width="4"/><path d="M32 24v32l26-16z" fill="#ffb01f"/></svg>'
def img(v,lazy=True,ln=True): return f'<span class="th"><img src="{T(v["id"],"mqdefault")}" srcset="{T(v["id"],"mqdefault")} 320w, {T(v["id"])} 1280w" sizes="(min-width:900px) 390px, 92vw" width="1280" height="720"{" loading=lazy" if lazy else ""} alt="">'+(f'<i>{v["len"]}</i>' if ln and v.get('len') else '')+'</span>'
def hero(v,src):
  s=f'<a class="b2" href="{src[v["id"]]}/">See the sources</a>' if v['id'] in src else ''
  return f'''<div class="nv"><a class="big" href="{U(v['id'])}" data-v="{v['id']}" aria-label="Play: {html.escape(v['title'])}"><img src="{T(v['id'],'maxresdefault')}" width="1280" height="720" alt="" fetchpriority="high">{PLAY}</a><div class="nt"><p>Newest video, {day(v['date'])}{", "+v["len"] if v.get("len") else ""}</p><h2>{E(v['title'])}</h2><div class="bs"><a class="btn" href="{U(v['id'])}">Watch on YouTube</a>{s}</div></div></div>'''
def card(v,src):
  s=f'<a href="{src[v["id"]]}/">Sources</a>' if v['id'] in src else ''
  return f'<li><a href="{U(v["id"])}">{img(v)}<h3>{E(v["title"])}</h3></a><p>{day(v["date"])}{s}</p></li>'
def top(v,k): return f'<li><a href="{U(v["id"])}"><b>{vw(v["views"])}<small>views</small></b>{img(v,ln=False)}<h3>{E(v["title"])}</h3></a></li>'
def render(V,src,today):
  D=[v for v in V if v.get('date')];best=sorted((v for v in V if v is not D[0]),key=lambda v:-v.get('views',0))[:3]
  return {'HERO':hero(D[0],src),'LATEST':'<ul class="vg">'+''.join(card(v,src) for v in D[1:7])+'</ul>','TOP':'<ol class="tp">'+''.join(top(v,k) for k,v in enumerate(best,1))+'</ol>','ASOF':'Views as of '+day(today)+'.'}
def fill(h,P):
  for k,v in P.items(): h=re.sub(f'<!--{k}-->.*?<!--/{k}-->',lambda m:f'<!--{k}-->{v}<!--/{k}-->',h,flags=re.S)
  return h
def run(root='.'):
  p=os.path.join(root,'videos.json');J=json.load(open(p)) if os.path.exists(p) else {'videos':[],'sources':{}}
  today=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
  J['videos']=fetch(J['videos'])
  for v in J['videos']:
    for k,e in J.get('match',{}).items():
      if k.lower() in v['title'].lower(): J['sources'][v['id']]=e
  json.dump(J,open(p,'w'),ensure_ascii=False,indent=1)
  f=os.path.join(root,'index.html');h=open(f).read();open(f,'w').write(fill(h,render(J['videos'],J['sources'],today)));return J
if __name__=='__main__': J=run();print(len(J['videos']),'videos, newest:',J['videos'][0]['title'])
