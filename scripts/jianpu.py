"""Common-meter numeric PDF base. Adapt layout for tuplets or special notation."""
from score import read,check
import fitz,sys,os
from fontTools.ttLib import TTFont
from fontTools import subset
from io import BytesIO
src,out,offset,tonic=sys.argv[1:5]
offset=float(offset);tonic=int(tonic)
s=read(src);bars,notes,changes=check(s)
assert len(set((b[1],b[2]) for b in bars))==1,'Adapt for meter or key changes'
key='Cb Gb Db Ab Eb Bb F C G D A E B F# C#'.split()[bars[0][2]+7]
assert (7*bars[0][2])%12==tonic%12
title=s.findtext('work/work-title') or s.findtext('movement-title','电吹管独奏')
font=TTFont(os.environ.get('CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),fontNumber=2)
labels=''.join(s.getroot().itertext())+title+'小节电吹管独奏器乐人声换气实音上点高八度下点低八度时间青色为棕色逗号建议原曲起拍'
sub=subset.Subsetter();sub.populate(text=labels+''.join(map(chr,range(32,127))));sub.subset(font);buf=BytesIO();font.save(buf)
face=fitz.Font(fontbuffer=buf.getvalue());doc=fitz.open()
ink=(.07,.13,.21);green=(.01,.4,.38);gray=(.3,.35,.39)
def text(x,y,t,size=10,c=ink,center=False):
    if center:x-=face.text_length(t,fontsize=size)/2
    page.insert_text((x,y),t,fontname='zh',fontsize=size,color=c)
def sec(q):
    return offset+sum(float(min(q,b)-a)*60/v for (a,v),(b,_) in zip(changes,changes[1:]+[(q,0)]) if a<q)
q=0;groups=[];row=[];cost=0
for i,m in enumerate(s.findall('part/measure')):
    a=[]
    for n in m.findall('note'):
        assert n.find('time-modification') is None and n.find('grace') is None
        d=n.findtext('type');dots=len(n.findall('dot'))
        base={'whole':4,'half':2,'quarter':1,'eighth':1,'16th':1,'32nd':1}[d]
        a.append((n,base+.4*dots,d,dots))
    weight=sum(z[1] for z in a)
    if row and (cost+weight>30 or len(row)>=4 or m.find('print') is not None):
        groups.append(row);row=[];cost=0
    row.append((i,q,a,weight));cost+=weight;q+=bars[i][0]
if row:groups.append(row)
curve={}
for rowno,row in enumerate(groups):
    if rowno%9==0:
        page=doc.new_page(width=595,height=842);page.insert_font(fontname='zh',fontbuffer=buf.getvalue())
        text(28,35,title,19);text(455,33,'电吹管独奏   /   %02d'%len(doc),11,green)
        text(28,59,'1 = %s     %d/%d     BPM %.1f     1 = MIDI %d'%(key,*bars[0][1],changes[0][1],tonic),11)
        text(28,817,'青色为器乐   /   棕色逗号为建议换气   /   上点高八度   /   下点低八度   /   原曲起拍 %.2f s'%offset,9,gray)
    y=109+81*(rowno%9);left=74;scale=min(29,489/sum(z[3] for z in row))
    if scale<13:raise ValueError('Split dense bar for printing')
    i,t=row[0][:2];text(27,y,'%03d'%(i+1),10,green);text(22,y+16,'%02d:%04.1f'%divmod(round(sec(t),1),60),8,gray)
    for i,q,a,weight in row:
        page.draw_line((left,y-13),(left,y+7),color=gray,width=.7)
        for n,size,d,dots in a:
            x=left+scale/2
            c=green if n.get('color','').upper()=='#006B64' else ink
            p=n.find('pitch');digit='0'
            if p is not None:
                v=(int(p.findtext('octave'))+1)*12+'C D EF G A B'.index(p.findtext('step'))+int(p.findtext('alter','0'))
                octv,pc=divmod(v-tonic,12);digit='1 #1 2 #2 3 4 #4 5 #5 6 #6 7'.split()[pc]
                for j in range(abs(octv)):page.draw_circle((x,y-14-4*j if octv>0 else y+11+4*j),1,color=c,fill=c)
            text(x,y,digit,13 if len(digit)==1 else 10,c,True)
            for j in range({'eighth':1,'16th':2,'32nd':3}.get(d,0)):
                page.draw_line((left+1,y+3+j*3),(left+scale*size-1,y+3+j*3),color=c,width=.85)
            for j in range(1,int(size)):text(x+j*scale,y,'-',13,c,True)
            for j in range(dots):page.draw_circle((x+6+j*3,y-4),.9,color=c,fill=c)
            text(x,y+26,n.findtext('lyric/text',''),9,gray,True)
            if n.find('.//breath-mark') is not None:text(left+scale*size-3,y-11,',',13,(.65,.26,.03))
            for el in n.findall('notations/slur')+n.findall('tie'):
                k=(el.tag,el.get('number','1'))
                if el.get('type')=='start':curve[k]=(rowno,x)
                elif el.get('type')=='stop':
                    r,u=curve.pop(k)
                    if r!=rowno:u=74
                    page.draw_bezier((u,y-20),(u,y-27),(x,y-27),(x,y-20),color=c,width=.7)
            left+=scale*size
    page.draw_line((left,y-13),(left,y+7),color=gray,width=.7)
    page.draw_line((28,y+37),(565,y+37),color=(.82,.86,.87),width=.4)
assert not curve
doc.save(out,deflate=True,garbage=4)
