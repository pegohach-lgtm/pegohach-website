"""Builds index.html, insights.html and insights/<slug>.html from body.html and posts/*.md.
Only posts with 'status: published' go live. Use: python3 build.py [--drafts]"""
import base64,datetime,glob,html,os,re,shutil,sys
from urllib.parse import quote
def link(p): return f"https://www.pegohach.com/insights/{p['slug']}.html"
drafts='--drafts' in sys.argv
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT=os.environ.get('OUT') or ('..' if os.path.basename(os.getcwd())=='source' else '.')
mark='data:image/png;base64,'+base64.b64encode(open('mark.png','rb').read()).decode()
src=open('body.html').read()
def inline(t):
    t=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',html.escape(t,quote=False))
    return re.sub(r'\[([^\]]+)\]\((https://[^)\s]+)\)',r'<a href="\2">\1</a>',t)
def chart(block):
    """[chart] Title / label | value | (optional *) rows / Source: ... last line"""
    L=block.splitlines(); rows=[[x.strip() for x in l.split('|')] for l in L[1:-1]]
    top=max(float(r[1]) for r in rows)
    wide=' style="flex:0 0 150px;width:150px"' if max(len(r[0]) for r in rows)>5 else ''
    bar=lambda r: f'calc((100% - 214px)*{float(r[1])/top:.3f})' if wide else f'{float(r[1])/top*78:.0f}%'
    return f'<figure><figcaption>{inline(L[0][7:].strip())}</figcaption>'+''.join(f'<div class="b{" hi" if len(r)>2 else ""}"><span{wide}>{r[0]}</span><i style="width:{bar(r)}"></i><b>{r[1]}</b></div>' for r in rows)+f'<p class="src">{inline(L[-1])}</p></figure>'
def gap(block):
    """[gap] Title / label | lower series | upper series rows (first two cells of line 2 name the series) / Source: ... Two lines with the gap between them shaded."""
    L=block.splitlines(); n=[x.strip() for x in L[1].split('|')]; R=[[x.strip() for x in l.split('|')] for l in L[2:-1]]
    A=[float(r[1]) for r in R]; B=[float(r[2]) for r in R]; lo=min(A+B); hi=max(A+B)
    X=lambda i:34+i*332/(len(R)-1); Y=lambda v:52+(hi-v)/(hi-lo)*150
    pt=lambda V:' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(V))
    T=lambda x,y,t,w=400,c='#10243c':f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="12.5" font-weight="{w}" fill="{c}">{t}</text>'
    say=html.escape('; '.join(f'{r[0]}: {n[1].lower()} {r[1]}, {n[0].lower()} {r[2]}' for r in R))
    s=f'<svg viewBox="0 0 400 262" role="img" aria-label="{say}" style="display:block;width:100%;max-width:600px;height:auto;margin-top:14px;font-family:inherit">'
    s+=f'<polygon points="{pt(B)} {" ".join(reversed(pt(A).split()))}" fill="#e9ad3c" fill-opacity=".32"/>'
    s+=''.join(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{Y(B[i]):.1f}" y2="{Y(A[i]):.1f}" stroke="#c6d5da"/>' for i in range(len(R)))
    for V,c,up in ((B,'#a8480f',1),(A,'#0d5f73',0)):
        s+=f'<polyline points="{pt(V)}" fill="none" stroke="{c}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
        s+=''.join(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="{c}" stroke="#e4eff1" stroke-width="2"><title>{R[i][0]}: {v}</title></circle>'+T(X(i),Y(v)+(-11 if up else 20),f'{v}',600) for i,v in enumerate(V))
    s+=''.join(T(X(i),252,r[0],400,'#48586b') for i,r in enumerate(R))
    s+=f'<g font-size="13" fill="#10243c"><path d="M6 12h20" stroke="#a8480f" stroke-width="3"/><text x="32" y="16.500">{n[0]}</text><path d="M126 12h20" stroke="#0d5f73" stroke-width="3"/><text x="152" y="16.500">{n[1]}</text><rect x="246" y="5" width="20" height="14" fill="#e9ad3c" fill-opacity=".45"/><text x="272" y="16.500">{n[2]}</text></g></svg>'
    return f'<figure><figcaption>{inline(L[0][5:].strip())}</figcaption>{s}<p class="src">{inline(L[-1])}</p></figure>'
posts=[]
for f in sorted(glob.glob('posts/*.md'),reverse=True):
    head,body=open(f).read().split('\n---\n',1)
    m=dict(l.split(': ',1) for l in head.splitlines())
    if m['status']!='published' and not drafts: continue
    d=datetime.datetime.strptime(m['date'],'%d %B %Y'); m['day']=d.strftime('%A, ')+m['date']; m.setdefault('image',''); m.setdefault('alt','')
    body,_,refs=body.partition('\n===\n')
    out=[]
    for b in body.strip().split('\n\n'):
        if b.startswith('[chart]'): out.append(chart(b))
        elif b.startswith('[gap]'): out.append(gap(b))
        elif b.startswith('## '): out.append(f'<h2>{inline(b[3:])}</h2>')
        elif b.startswith('- '): out.append('<ul>'+''.join(f'<li>{inline(l[2:])}</li>' for l in b.splitlines())+'</ul>')
        else: out.append(f'<p>{inline(b)}</p>')
    rs=''.join('<li><a href="{1}">{0}</a></li>'.format(*map(html.escape,map(str.strip,l.split('|')))) for l in refs.strip().splitlines())
    posts.append(dict(m,slug=os.path.basename(f)[11:-3],html='\n'.join(out),refs=rs))
def card(p,pre=''):
    u=f'{pre}insights/{p["slug"]}.html'
    pic=f'<a class="pic" href="{u}" aria-label="Read the article: {html.escape(p["title"])}"><img src="{pre}{p["image"]}" alt="{html.escape(p["alt"])}" width="1600" height="840" loading="lazy"></a>' if p['image'] else ''
    return f'<article>{pic}<div><p class="w">{"Issue "+str(p["no"])+", " if len(posts)>1 else ""}{p["topic"]}<br><time>Published {p["day"]}</time></p><h3><a href="{u}">{html.escape(p["title"])}</a></h3><p class="s">{html.escape(p["summary"])}</p><a class="m" href="{u}">Read the article</a></div></article>'
idx=src
# Home page: the newest issue in full, then links to the earlier ones and to the page that lists them all.
def issues(ps,pre=''):
    return '<ul class="iss">'+''.join(f'<li><a href="{pre}insights/{p["slug"]}.html">{html.escape(p["title"])}</a><span>Issue {p["no"]}, {p["date"]}</span></li>' for p in ps)+'</ul>'
for i,p in enumerate(posts): p['no']=len(posts)-i
isscss='<style>.iss{list-style:none;margin:0;padding:0}.iss li{display:flex;flex-wrap:wrap;gap:2px 24px;justify-content:space-between;padding:14px 0;border-top:1px solid rgba(120,150,165,.45)}.iss a{font-weight:600}.iss span{font-size:15px}.ear{margin-top:48px}.ear h3{font-size:26px;margin-bottom:16px}.ins .ear a{color:#fff}.ins .ear span{color:#dbe8ee}.ear>p a{display:inline-block;padding:14px 0;font-weight:600}</style>'
if posts: idx=idx.replace('@@CARDS@@</div>',card(posts[0])+'</div>'+(isscss+'<div class="ear"><h3>Earlier issues</h3>'+issues(posts[1:5])+'<p><a href="insights.html">See all issues</a></p></div>' if len(posts)>1 else ''))
else:
    idx=idx.replace(' weekly Insights commentary,','')
    idx=re.sub(r'<style>\n\.ins\{.*?</section>\n','',idx,flags=re.S).replace('<a href="#insights">Insights</a>','')
def put(p,t):
    p=os.path.join(OUT,p)
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'w').write(t.replace('@@MARK@@',mark))
put('index.html',idx)
if not posts: src=src.replace('<a href="#insights">Insights</a>','')
base=src[:src.index('<main')]; foot=src[src.index('<footer'):]
footcss='footer{background:var(--navy);color:#dbe8ee;font-size:15px}footer .in{display:flex;flex-wrap:wrap;gap:8px 32px;justify-content:space-between;padding-block:28px}footer a{color:#fff}'
def page(title,desc,path,main,up,img=''):
    t=base+f'<style>{footcss}</style>'+main+foot.replace('href="#top"','href="#"')
    t=re.sub(r'<title>.*?</title>',f'<title>{html.escape(title)}</title>',t)
    t=re.sub(r'<script type="application/ld\+json">.*?</script>','',t)
    t=re.sub(r'<meta name="claude:search"[^>]*>',f'<meta name="claude:search" content="Commentary from PegoHach Consult. {html.escape(desc)}">',t)
    t=re.sub(r'(<meta name="description" content=")[^"]*',lambda m:m[1]+html.escape(desc),t)
    t=re.sub(r'(<meta property="og:title" content=")[^"]*',lambda m:m[1]+html.escape(title),t)
    t=re.sub(r'(<meta property="og:description" content=")[^"]*',lambda m:m[1]+html.escape(desc),t)
    t=t.replace('https://www.pegohach.com/"',f'https://www.pegohach.com/{path}"').replace('href="#top"',f'href="{up}index.html"')
    t=re.sub(r'href="#(services|work|insights|writing|about|contact)"',rf'href="{up}index.html#\1"',t)
    if img: t=t.replace('https://www.pegohach.com/share.png','https://www.pegohach.com/'+img).replace('<meta property="og:image:height" content="630">','<meta property="og:image:height" content="840">').replace('content="1200"','content="1600"').replace('content="website"','content="article"')
    put(path,t)
acss='''.art{max-width:760px;margin:auto;padding:clamp(36px,6vw,72px) 18px}.art h1{font-size:clamp(38px,5.4vw,60px);color:var(--navy)}.art .w{color:var(--teal);font-weight:600;margin-bottom:14px}.art .lede{font-size:20px;color:var(--soft);margin:20px 0 8px}.art p{margin-top:18px;font-size:17px;line-height:1.7}.art h2{font-size:34px;margin-top:40px}.art ul{margin:16px 0 0;padding-left:22px;font-size:17px}.art li+li{margin-top:8px}
figure{margin:28px 0;background:var(--pale);padding:24px}figcaption{font-weight:600;margin-bottom:14px}.b{display:flex;align-items:center;gap:12px;margin:9px 0}.b span{width:44px}.b i{height:30px;background:var(--teal)}.b.hi i{background:var(--gold)}.art .src{font-size:14px;color:var(--soft);margin-top:12px}
.art .share{display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-top:38px;font-size:16px}.share a{border:1.5px solid var(--teal);border-radius:4px;padding:10px 20px;text-decoration:none;font-weight:600}.share a:hover{background:var(--teal);color:#fff}
.art .by{font-size:15px;color:var(--ink);font-weight:500}.hero{width:100%;height:auto;margin-top:26px;border-radius:4px}
.end{border-top:2px solid var(--teal);margin-top:44px;padding-top:20px}.art .end p,.art .end ul{font-size:15px;margin-top:10px}'''
for p in posts:
    page(p['title'],p['summary'],f'insights/{p["slug"]}.html',f'''<style>{acss}</style><main class="art"><p class="w">{p["topic"]}</p><h1>{html.escape(p["title"])}</h1><p class="lede">{html.escape(p["summary"])}</p><p class="by">By Chipego Kafunga Hachinene<br><time>Published {p["day"]}</time></p>{('<img class="hero" src="../'+p["image"]+'" alt="'+html.escape(p["alt"])+'" width="1600" height="840">') if p["image"] else ''}
{p["html"]}
<p class="share"><b>Share this article</b><a href="https://www.linkedin.com/sharing/share-offsite/?url={quote(link(p),safe="")}" target="_blank" rel="noopener">LinkedIn</a><a href="https://wa.me/?text={quote(p["title"]+" "+link(p),safe="")}" target="_blank" rel="noopener">WhatsApp</a></p>
<div class="end"><h3>Sources</h3><ul>{p["refs"]}</ul>{'<p>'+html.escape(p["credit"])+'</p>' if p.get("credit") else ''}<p>PegoHach Consult commentary is for general information. Our consultants work on assignments for government and development partners. This article does not represent the views of our clients or of any institution our consultants work with, and it is not financial advice.</p><p><a href="../index.html#insights">More insights</a></p></div></main>''','../',p['image'])
    if p['image'] and os.path.abspath(os.path.join(OUT,p['image']))!=os.path.abspath(p['image']):
        os.makedirs(os.path.join(OUT,'images'),exist_ok=True); shutil.copy(p['image'],os.path.join(OUT,p['image']))
if posts: page('Insights','Weekly commentary on the economy, agriculture, jobs, health and public finance.','insights.html','<style>.cards .pic img{width:100%;height:auto;display:block;margin-bottom:18px;border-radius:4px}.cards{display:grid;gap:36px;max-width:820px}.cards article{border-top:2px solid var(--teal);padding-top:18px}.cards .w{color:var(--teal);font-weight:600;font-size:15px}.cards h3{font-size:32px;margin:6px 0 10px}.cards .m{display:inline-block;padding:12px 0;font-weight:600}</style><main class="in sec"><h1 style="margin-bottom:12px;color:var(--navy)">Insights</h1><p style="margin-bottom:40px;max-width:56ch">Every issue of our commentary, newest first.</p><div class="cards">'+''.join(card(p) for p in posts)+'</div></main>','')
# Publications: papers/N-slug.md. A paper with text below --- gets its own page with the tags Google Scholar reads.
papers=[]
for f in sorted(glob.glob('papers/*.md')):
    head,_,body=open(f).read().partition('\n---\n')
    m=dict((l.split(':',1)[0],l.split(':',1)[1].strip()) for l in head.strip().splitlines())
    papers.append(dict(m,slug=os.path.basename(f)[2:-3],body=body.strip(),names=[' '.join(reversed(a.split(', '))) for a in m['authors'].split('; ')]))
def cite(p): return f'{html.escape(p["journal"])}, {p["volume"]}({p["issue"]}){", "+p["pages"] if p.get("pages") else ""}, {p["date"][:4]}'
def doi(p): return 'https://doi.org/'+p['doi']
def names(p): return html.escape(p['names'][0] if len(p['names'])==1 else ', '.join(p['names'][:-1])+' and '+p['names'][-1])
if papers:
    for p in papers:
        if not p['body']: continue
        lic='<p class="src">{0}. <a href="{1}">Read the licence</a></p>'.format(*map(str.strip,p['licence'].split('|'))) if p.get('licence') else ''
        if p.get('credit'): lic+='<p class="src">{0}. <a href="{1}">View the article on the journal\'s website</a></p>'.format(*map(html.escape,map(str.strip,p['credit'].split('|'))))
        if p.get('citation'): lic+=f'<p><b>Cite as:</b> {html.escape(p["citation"])} {doi(p)}</p>'
        path=f'publications/{p["slug"]}.html'
        page(p['title'],f'{p["heading"]} of a journal article by {names(p)}, {p["date"][:4]}.',path,f'''<style>{acss}.art{{overflow-wrap:anywhere}}.art h1{{font-size:clamp(32px,4.2vw,46px)}}</style><main class="art"><p class="w">Journal article</p><h1>{html.escape(p["title"])}</h1><p class="by">{names(p)}</p><p class="cj"><i>{html.escape(p["journal"])}</i>, {cite(p)[len(html.escape(p["journal"]))+2:]}</p><h2>{p["heading"]}</h2>
{"".join(f"<p>{inline(b)}</p>" for b in p["body"].split(chr(10)*2))}
{lic}<p><b>Keywords:</b> {html.escape(p["keywords"])}</p><p><b>DOI:</b> <a href="{doi(p)}">{doi(p)}</a></p><p class="share"><a href="{doi(p)}" target="_blank" rel="noopener">Read the full article</a></p><div class="end"><p><a href="../publications.html">All publications</a></p></div></main>''','../')
        tags=[('title',p['title'])]+[('author',a) for a in p['authors'].split('; ')]+[('publication_date',p['date']),('journal_title',p['journal']),('volume',p['volume']),('issue',p['issue']),('issn',p.get('issn')),('doi',p['doi']),('abstract_html_url','https://www.pegohach.com/'+path)]+list(zip(('firstpage','lastpage'),p['pages'].split('-') if p.get('pages') else ()))
        f=os.path.join(OUT,path); t=open(f).read()
        open(f,'w').write(t.replace('</head>',''.join(f'<meta name="citation_{k}" content="{html.escape(v)}">\n' for k,v in tags if v)+'</head>'))
    def row(p):
        own=f'<a href="publications/{p["slug"]}.html">{p["heading"]}</a>' if p['body'] else ''
        return f'<li><h2>{html.escape(p["title"])}</h2><p>{names(p)}</p><p><i>{html.escape(p["journal"])}</i>, {cite(p)[len(html.escape(p["journal"]))+2:]}</p><p class="l">{own}<a href="{doi(p)}" target="_blank" rel="noopener">Full article</a></p></li>'
    page('Publications','Journal articles by Chipego Kafunga Hachinene on economic growth, agricultural cooperatives and access to finance in Zambia.','publications.html','<style>.pl{list-style:none;margin:0;padding:0;max-width:860px;display:grid;gap:34px}.pl li{border-top:2px solid var(--teal);padding-top:18px}.pl h2{font-size:30px;line-height:1.12;margin-bottom:10px}.pl p{margin-top:4px}.pl .l a{display:inline-block;padding:12px 0;margin-right:26px;font-weight:600}</style><main class="in sec"><h1 style="color:var(--navy)">Publications</h1><p style="margin:16px 0 40px;font-size:18px;max-width:56ch">Peer-reviewed journal articles by Chipego Kafunga Hachinene. His newspaper articles are on the <a href="index.html#writing">home page</a>. See also his <a href="https://scholar.google.com/citations?user=k5s4kZcAAAAJ" target="_blank" rel="noopener">Google Scholar profile</a>, <a href="https://orcid.org/0009-0003-4849-0862" target="_blank" rel="noopener">ORCID record</a> and <a href="https://www.researchgate.net/profile/Chipego-Hachinene" target="_blank" rel="noopener">ResearchGate profile</a>.</p><ul class="pl">'+''.join(map(row,papers))+'</ul></main>','')
if not drafts:
    f=os.path.join(OUT,'index.html'); t=open(f).read()
    open(f,'w').write(t.replace('<title>PegoHach Consult</title>','<title>PegoHach Consult | Economics, public health and M&amp;E consultancy, Lusaka</title>'))
    page('Page not found','The page you asked for is not on the PegoHach Consult website.','404.html','<main class="in sec" style="min-height:52vh"><h1 style="color:var(--navy)">Page not found</h1><p style="margin:18px 0 28px;max-width:48ch">The page may have moved or the address may be mistyped.</p><a class="btn" href="/">Go to the home page</a></main>','/')
    f=os.path.join(OUT,'404.html'); t=open(f).read()
    open(f,'w').write(re.sub(r'<link rel="canonical"[^>]*>','<meta name="robots" content="noindex">',t).replace('/index.html','/'))
    urls=['']+(['insights.html'] if posts else [])+[f'insights/{p["slug"]}.html' for p in posts]+(['publications.html'] if papers else [])+[f'publications/{p["slug"]}.html' for p in papers if p['body']]
    put('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>https://www.pegohach.com/{u}</loc></url>' for u in urls)+'</urlset>\n')
    put('robots.txt','User-agent: *\nAllow: /\nSitemap: https://www.pegohach.com/sitemap.xml\n')
print([p['slug'] for p in posts])
