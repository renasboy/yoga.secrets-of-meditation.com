"""Optional typesetting step to regenerate the localized PDFs. Requires ReportLab."""
from build import SRC,WEB,LANGS,labels,load,pdfname
from itertools import groupby
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.lib.colors import HexColor
from functools import lru_cache
import sys
import unicodedata
fontbase=str(SRC/'fonts')+'/'
for tag,f in [('B','lora/Lora_400Regular'),('I','lora/Lora_400Regular_Italic'),('H','lora/Lora_700Bold'),('S','lato/Lato_700Bold'),('F','lato/Lato_400Regular'),('A','lato/Lato_400Regular_Italic')]:
 pm.registerFont(TTFont(tag,fontbase+f+'.ttf'))
sw=lru_cache(None)(pm.stringWidth)
def tokens(t,default):
 style=False
 for word in t.split():
  ar=[]
  for i,chunk in enumerate(word.split('*')):
   if i:style=not style
   if chunk:ar.append((chunk,'I' if style else default))
  yield ar
@lru_cache(None)
def lines(t,fn,w,size):
 words=list(tokens(t,fn)); n=len(words)
 ws=[sum(sw(z,f,size) for z,f in item) for item in words]; sp=sw(' ',fn,size)
 prev=[None]*(n+1);cost=[1e16]*(n+1);cost[0]=0
 for i in range(n):
  length=-sp
  for j in range(i,n):
   length+=ws[j]+sp
   if length>w+.01:break
   use=(length/w)
   penalty=(1-use)**2+.105 if j+1<n else max(.0,.32-use)**2*2+.105
   if words[j][-1][0] in ('—','a','the','A','THE','an','AN') and j<n-1:penalty+=.013
   if cost[i]+penalty < cost[j+1]:cost[j+1]=cost[i]+penalty;prev[j+1]=i
 out=[];b=n
 while b:
  assert prev[b]!=None,(t,b)
  a=prev[b];arr=[]
  for idx in range(a,b):
   if idx>a:arr.append((' ',fn))
   arr+=words[idx]
  row=[]
  for word,f in arr:
   if not row or row[-1][1]!=f:row.append([word,f])
   else:row[-1][0]+=word
  out.append(row);b=a
 return out[::-1]
W,H=612,864
margin=60
width=W-margin*2
start=105
stop=H-62
ink='#172F3A';body='#202D34';teal='#075C5F';accent='#944D2F';faint='#4B6269';rule='#ADBEBD'
def compose(flow,bs,leading=1.36,ps=5.8,ss=13.0):
 st={'sk':('A',9.4,1.27,accent),'section':('S',9.5,1.3,accent),'sutra':('S',round(0.90*bs,2),1.27,teal),'para':('B',bs,leading,body),'bullet':('B',bs,leading,body)}
 y=start; prev='';items=[]
 for role,t in flow:
  if prev:
   if role in ('sutra','sk'): y+= 2.8 if prev=='sk' else ss
   elif prev=='sutra': y+=ps*.88
   else:y+=ps
  fn,sz,ld,col=st[role];ind=15 if role=='bullet' else 0
  lns=lines(t,fn,width-ind,sz)
  for i,row in enumerate(lns):
   items.append([margin+ind,y+sz,row,sz,col,role,i])
   y+=ld*sz
  prev=role
 return items,y
def smalltext(x,y,t,font,sz,col,cs=0,rt=False):
 if rt:x-=sw(t,font,sz)+(len(t)-1)*cs
 c.saveState();c.setFillColor(HexColor(col));tx=c.beginText(x,H-y);tx.setFont(font,sz);tx.setCharSpace(cs);tx.textOut(t);c.drawText(tx);c.restoreState()

def makeflow(entries):
 flow=[]
 for e in entries:
  flow.append(('sutra',e.n+'   '+e.title))
  for i,t in enumerate(e.paragraphs):
   if t.startswith('- '):
    flow += [('bullet',p[2:]) for p in t.splitlines()]
   elif i==0 and t.isupper():flow.append(('sk',t.strip('*')))
   else:flow.append(('para',t))
 return flow
def layout(entries):
 flow=makeflow(entries)
 for bi in range(117,96,-1):
  size=bi/10
  items,y=compose(flow,size,1.32,4.7,10.7)
  if y<=stop:break
 if y>stop:
  if len(entries)>1:return None
  for size in (9.6,9.5,9.4,9.3,9.2,9.1,9.0):
   items,y=compose(flow,size,1.32,4.7,10.7)
   if y<=stop:break
  assert y<=stop,(y,entries[0].n)
 for q in range(20,-1,-1):
  items,y=compose(flow,size,1.32+q*.008,4.7+q*.16,10.7+q*.34)
  if y<=stop:break
 return items
def split(entries):
 items=layout(entries)
 if items:
  yield entries,items
 else:
  weights=[len(e.title)+sum(map(len,e.paragraphs))+40 for e in entries]
  cut=min(range(1,len(entries)),key=lambda i:abs(sum(weights[:i])-sum(weights[i:])))
  yield from split(entries[:cut])
  yield from split(entries[cut:])
def draw(entries,items,num,first):
 a=entries[0]
 k=a.volume+a.chapter
 if first:
  if a.chapter=='01':
   c.bookmarkPage('vol'+a.volume)
   c.addOutlineEntry(L['volume']+' '+a.volume,'vol'+a.volume,0,True)
  c.bookmarkPage('ch'+k)
  c.addOutlineEntry(L['chapter']+' '+a.chapter+'   '+a.heading,'ch'+k,1)
 smalltext(margin,41,L['volume'].upper()+' '+a.volume,'S',9.5,accent,1.2)
 smalltext(margin+89,41,L['chapter'].upper()+' '+a.chapter,'S',9.5,ink,1.2)
 span=a.n if len(entries)==1 else a.n+' – '+entries[-1].n
 smalltext(margin+199,41,span,'S',9,accent,.5)
 smalltext(W-margin,41,L['title'].upper(),'F',8.4,faint,.75,True)
 ts=min(24.8,width/sw(a.heading,'H',1))
 smalltext(margin-1,78,a.heading,'H',ts,ink)
 c.setStrokeColor(HexColor(rule));c.setLineWidth(.62);c.line(margin,H-94,W-margin,H-94)
 c.setLineWidth(1.7);c.setStrokeColor(HexColor(accent));c.line(margin,H-94,margin+32,H-94)
 for x,y,row,sz,col,role,i in items:
  if role=='bullet' and not i:
   c.setFillColor(HexColor(accent));c.circle(margin+5,H-y+3.6,1.65,fill=1,stroke=0)
  c.setFillColor(HexColor(col))
  tx=c.beginText(x,H-y);cur=x
  for t,f in row:
   tx.setFont(f,sz);tx.textOut(t);cur+=sw(t,f,sz)
  assert cur<=W-margin+0.1
  c.drawText(tx)
 c.setStrokeColor(HexColor(rule));c.setLineWidth(.48);c.line(margin,44,W-margin,44)

 smalltext(margin,H-26,L['translation'],'I',9.3,faint)
 site='yoga.secrets-of-meditation.com'
 smalltext(W-margin-38,H-26,site,'F',9.3,teal,0,True)
 c.linkURL('https://'+site+'/'+lang+'/#'+a.n,(W-margin-185,17,W-margin-38,42),relative=0,thickness=0)
 smalltext(W-margin,H-26,str(num),'S',10,teal,.45,True)
 c.showPage()
def main(l):
 global c,lang,L
 lang=l
 L=labels[l]
 c=Canvas(str(WEB/pdfname(l)),pagesize=(W,H),pageCompression=1)
 c.setTitle(L['title']+' — '+L['credits'])
 c.setSubject(L['subtitle']+' · '+L['translation'])
 c.setAuthor('')
 c.showOutline()
 num=1
 mapping={}
 for k,entries in groupby(load(l),key=lambda a:(a.volume,a.chapter)):
  for j,(items,lineset) in enumerate(split(list(entries))):
   draw(items,lineset,num,j==0)
   mapping.update({a.n:num for a in items})
   num+=1
 c.save()
 (SRC/('pages-'+l+'.json')).write_text(json.dumps(mapping,indent=2))
 print(l,num-1,'pages',flush=True)
if __name__=='__main__':
 for l in sys.argv[1:] or LANGS[1:]:main(l)
