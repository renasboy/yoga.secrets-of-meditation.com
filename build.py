"""Build the four static, offline-readable editions. Python 3.10+."""
from pathlib import Path
import re, json, sys
from html import escape as h
from string import Template
from dataclasses import dataclass

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'src'
WEB=ROOT/'dist'
DOMAIN='yoga.secrets-of-meditation.com'
SITE='https://'+DOMAIN+'/'
LANGS=('en','it','nl','pt')
COUNTS=(51,55,55,34)
IDS=[f'{b:02}.{n:02}' for b,count in enumerate(COUNTS,1) for n in range(1,count+1)]
def source(file):
    return (SRC/file).read_text(encoding='utf-8').strip()
def rows(file):
    return [l.split('|') for l in source(file).splitlines() if l.strip() and not l.startswith('#')]
labels={l:{k:r[i] for k,*r in rows('labels.txt')} for i,l in enumerate(LANGS)}
chapters=rows('chapters.txt')
assert len(chapters)==50 and all(len(r)==3 for r in chapters)
def folder(l): return '' if l=='en' else l+'/'
def pdfname(l): return 'Yoga-Sutras-Condensed'+('' if l=='en' else '-'+l.upper())+'.pdf'
def text_parts(s):
    title,*rest=re.split(r'\n\s*\n',s.split('\n---')[0].strip())
    assert rest and title[:2]=='# ',title
    n,title=title[2:].split('. ',1)
    assert n in IDS and title.strip() and all(p.count('*')%2==0 for p in rest),n
    return n,title,rest
@dataclass
class Entry:
    n:str
    title:str
    paragraphs:list
    heading:str
    volume:str
    chapter:str
    page:int
    @property
    def book(self):return int(self.n[:2])
def load(l):
    editions=SRC/'editions'
    out=[]
    for p in sorted((editions/'en').glob('*/*.md')):
        en=p.read_text(encoding='utf-8')
        content=en if l=='en' else (editions/l/(p.stem+'.md')).read_text(encoding='utf-8')
        n,t,parts=text_parts(content)
        orig=text_parts(en)[2]
        assert n==p.stem and len(parts)==len(orig),(l,n,p,len(parts),len(orig))
        for a,b in zip(orig,parts):
            if a.startswith('*') and a.isupper() and n!='04.01' or a.startswith('*JANMAUSADHI'):
                assert a==b,(n,a,b)
            if a.startswith('- '):assert b.startswith('- ') and len(a.splitlines())==len(b.splitlines()),n
        volume,ch,heading=re.search(r'Volume (\d+), Chapter (\d+) — (.+?)\*\n',en).groups()
        j=(int(volume)-1)*5+int(ch)//2
        if l!='en':heading=chapters[j][LANGS.index(l)-1]
        out.append(Entry(n,t,parts,heading,volume,ch,j+1+int(n>='04.30')))
    assert [a.n for a in out]==IDS
    return out
def inline(t):
    return re.sub(r'\*([^*]+)\*',r'<em>\1</em>',h(t))
def sentence(t,l):
    t=re.sub(r'(^|[.!?] )([^\w]*)(\w)',lambda m:m[1]+m[2]+m[3].upper(),t.lower())
    names={'en':'god|i','pt':'deus','it':'dio','nl':'god'}
    return re.sub(r'\b(?:patanjali|om|'+names[l]+r')\b',lambda m:m[0].capitalize(),t)
def article(a,L,pdf):
    paras=[]
    for i,p in enumerate(a.paragraphs,1):
        prop=f'id="{a.n}-p{i}" data-p="{i}"'
        if p.startswith('- '):
            paras.append(f'<ul {prop}>'+''.join('<li>'+inline(x.removeprefix('- '))+'</li>' for x in p.splitlines())+'</ul>')
        elif p.startswith('*') and p.isupper() and i==1:
            paras.append(f'<p class="sanskrit" lang="sa-Latn" {prop}>{inline(p)}</p>')
        else:paras.append(f'<p {prop}>{inline(p)}</p>')
    return f'''<article id="{a.n}" data-book="{a.book}">
<div class="eyebrow"><a class="open-book" href="#{a.n[:2]}.01" data-book="{a.book}">{a.n[:2]} &nbsp; / &nbsp; {L['book'+str(a.book)]}</a></div>
<h2 tabindex="-1">{L['single']} {a.n}</h2>
<div class="text"><p class="aphorism">{h(a.title)}</p>
{chr(10).join(paras)}</div>
<div class="reference"><a href="{pdf}#page={a.page}" target="_blank" rel="noopener" title="{L['view']} · {L['page']} {a.page}"><span>{L['volume']} {a.volume} · {L['chapter']} {a.chapter} · PDF {a.page}</span><em>{h(a.heading)}</em></a></div>
</article>'''
def build(l):
    L=labels[l]
    items=load(l)
    if l!='en':
        pages=json.loads((SRC/('pages-'+l+'.json')).read_text())
        for a in items:a.page=pages[a.n]
    dest=WEB/folder(l)
    dest.mkdir(exist_ok=True)
    base='' if l=='en' else '../'
    pdf=base+pdfname(l)
    assert (WEB/pdfname(l)).exists()
    links=f'''<a href="https://secrets-of-meditation.com/{folder(l)}" target="_blank" rel="noopener">{L['main']}</a>
<a href="http://gallery.secrets-of-meditation.com/" target="_blank" rel="noopener">{L['gallery']}</a>
<a href="{pdf}" target="_blank" rel="noopener" type="application/pdf">PDF</a>
<a href="https://www.instagram.com/secrets_of_meditation_dot_com/" target="_blank" rel="noopener">Instagram</a>'''
    chooser=''.join(f'<option value="{base}{folder(k)}index.html" lang="{k}"'+(' selected' if k==l else '')+'>'+labels[k]['language']+'</option>' for k in LANGS)
    alt='\n'.join(f'<link rel="alternate" hreflang="{k}" href="{SITE}{folder(k)}">' for k in LANGS)
    langlinks=' · '.join(f'<a href="{base}{folder(k)}index.html" lang="{k}">{labels[k]["language"]}</a>' for k in LANGS)
    articles='\n'.join(article(a,L,pdf) for a in items)
    books=groups=filter_options=''
    for i,total in enumerate(COUNTS,1):
        first=f'{i:02}.01'
        name=L[f'book{i}']
        books+=f'''<a class="part open-book" href="#{first}" data-book="{i}">
<small>{first} — {i:02}.{total:02}</small><strong>{name}<i aria-hidden="true">›</i></strong><span>{L[f'sub{i}']}</span></a>\n'''
        filter_options+=f'<option value="{i}">{i:02} · {name}</option>'
        group=''.join(f'<a href="#{a.n}" data-key="{a.n}"><small>{a.n}</small><span>{h(sentence(a.title,l))}</span></a>\n' for a in items if a.book==i)
        groups+=f'<section data-section="{i}"><h3>{name}</h3>\n{group}</section>\n'
    s=Template(source('page.html')).substitute(**L,code=l,short=l.upper(),base=base,site=SITE,canonical=SITE+folder(l),
            alternates=alt,options=chooser,langlinks=langlinks,signature=source('signature.html'),switch=source('theme.html'),
            binary=source('binary.html'),externals=links,pdf=pdf,localtitle='' if l=='en' else '<div class="localtitle">'+L['title']+'</div>',
            sections=books,filter_options=filter_options,groups=groups,articles=articles,
            translation_note='' if l=='en' else L['translation']+' · ')
    (dest/'index.html').write_text(s+'\n',encoding='utf-8')
    print(l, len(items), len(s.encode()),'bytes')
if __name__=='__main__':
    for lang in sys.argv[1:] or LANGS:build(lang)
    (WEB/'CNAME').write_text(DOMAIN+'\n')
    (WEB/'.nojekyll').touch()
    (WEB/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+SITE+'sitemap.xml\n')
    (WEB/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+SITE+folder(l)+'</loc></url>\n' for l in LANGS)+'</urlset>\n')
