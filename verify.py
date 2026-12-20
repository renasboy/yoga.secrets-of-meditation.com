"""Verify the offline output and PDF links. Requires lxml and PyMuPDF."""
from build import WEB, LANGS, folder, load, IDS, pdfname, SITE
import re, unicodedata
from urllib.parse import urlsplit
from lxml import html
import fitz
def norm(s):
    return ''.join(x for x in unicodedata.normalize('NFKC',s) if x.isalnum()).lower()
def check(lang):
    page=WEB/folder(lang)/'index.html'
    doc=html.fromstring(page.read_text(encoding='utf-8'))
    assert doc.get('lang')==lang
    assert doc.xpath('//link[@rel="canonical"]/@href')==[SITE+folder(lang)]
    ids=doc.xpath('//*[@id]/@id')
    assert len(set(ids))==len(ids)
    assert doc.xpath('//article/@id')==doc.xpath('//a[@data-key]/@data-key')==IDS
    assert len(doc.xpath('//article//p[@lang="sa-Latn"]'))==23
    assert len(doc.xpath('//article//li'))==10
    assert len(doc.xpath('//article//*[@data-p]'))==410
    for target in doc.xpath('//*[@href]/@href|//*[@src]/@src|//select[@id="lang"]/option/@value'):
        u=urlsplit(target)
        if u.netloc:continue
        if not u.path:
            assert u.fragment.removeprefix('all-') in ids,target
        else:assert (page.parent/u.path).is_file(),target
    pdf=fitz.open(WEB/pdfname(lang))
    pages=[norm(p.get_text('text')) for p in pdf]
    assert len(pages)==51
    missed=[]
    for a,el in zip(load(lang),doc.xpath('//article')):
        assert norm(el.xpath('string(.//p[@class="aphorism"])'))==norm(a.title)
        blocks=el.xpath('.//*[@data-p]')
        assert [norm(b.text_content()) for b in blocks]==[norm(b) for b in a.paragraphs]
        link=el.xpath('.//div[@class="reference"]/a/@href')[0]
        n=int(link.split('#page=')[1])
        assert (page.parent/link.split('#')[0]).resolve()==(WEB/pdfname(lang)).resolve()
        for p in [a.title]+a.paragraphs:
            # The original PDF gives these paired clauses separate headings and intervening commentary.
            lines=p.split('. ') if lang=='en' and a.n in ('03.21','04.34') and p==a.title else p.splitlines()
            for part in lines:
                if norm(part) not in pages[n-1]:missed.append((n,a.n,part[:58]))
    print(lang,len(pages),'pages',len(IDS),'Sutras',len(ids),'unique HTML IDs',len(missed),'PDF mismatches',missed[:8])
    assert not missed
if __name__=='__main__':
    for lang in LANGS:check(lang)
