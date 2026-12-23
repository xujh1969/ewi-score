"""Normalize an uncompressed, single-line partwise score and verify round trips."""
from fractions import Fraction as Q
from pathlib import Path
from lxml import etree as E
import sys

def read(path):
    return E.parse(str(path), E.XMLParser(no_network=True, resolve_entities=False,remove_blank_text=True))
def check(s):
    assert s.getroot().tag=='score-partwise' and len(s.findall('part'))==1
    events=[]; measures=[]; tempi=[]; keys=[]; offset=Q(0)
    for i,m in enumerate(s.findall('part/measure'),1):
        assert m.find('backup') is None and m.find('forward') is None, i
        if m.find('attributes/divisions') is not None: div=int(m.findtext('attributes/divisions'))
        if m.find('attributes/time') is not None:
            sig=(int(m.findtext('attributes/time/beats')),int(m.findtext('attributes/time/beat-type')))
        if m.find('attributes/key/fifths') is not None:key=int(m.findtext('attributes/key/fifths'))
        t=Q(0)
        for n in m:
            if n.tag in ('direction','sound'):
                tempo=n.get('tempo') if n.tag=='sound' else n.find('sound')
                if n.tag=='direction' and tempo is not None:tempo=tempo.get('tempo')
                if tempo is not None:tempi.append((offset+t+Q(n.findtext('offset','0'))/div,float(tempo)))
            if n.tag!='note':continue
            assert n.find('chord') is None and n.findtext('voice','1')=='1' and n.findtext('staff','1')=='1',i
            if n.find('grace') is not None:continue
            d=Q(n.findtext('duration'))/div
            assert d>0
            if n.find('pitch') is not None:
                p=n.find('pitch')
                midi=(int(p.findtext('octave'))+1)*12+'C D EF G A B'.index(p.findtext('step'))+int(p.findtext('alter','0'))
                events.append((i,t,d,midi,n.findtext('lyric/text'),sorted(z.get('type') for z in n.findall('tie'))))
            else:assert n.find('rest') is not None
            t+=d
        length=Q(4*sig[0],sig[1])
        assert t==length or (m.get('implicit')=='yes' and 0<t<length),(i,t,length)
        measures.append((t,sig,key));offset+=t
    assert events and tempi
    print(len(measures),'bars,',len(events),'pitched notes,',len(tempi),'tempi')
    return measures,events,tempi

def normalize(s):
    r=s.getroot();r.set('version','3.1')
    for m in r.findall('part/measure'):
        for n in m.findall('note'):
            for tag in ('voice','staff'):
                if n.find(tag) is None:
                    idx=next((i for i,e in enumerate(n) if e.tag in (('type','dot','accidental','time-modification','stem','notehead','staff','beam','notations','lyric') if tag=='voice' else ('beam','notations','lyric','play'))),len(n))
                    el=E.Element(tag);el.text='1';n.insert(idx,el)
            for f in n.findall('notations/other-notation'):
                d=E.Element('direction',placement='above')
                E.SubElement(E.SubElement(d,'direction-type'),'words').text=f.text
                m.insert(m.index(n),d);parent=f.getparent();parent.remove(f)
                if not len(parent):n.remove(parent)
            for f in n.findall('notations/articulations/breath-mark'):
                if f.text=='comma':f.text=None
            for f in n.findall('lyric'):
                if f.find('text') is not None and f.find('syllabic') is None:
                    el=E.Element('syllabic');el.text='single';f.insert(0,el)
        for f in m.findall('sound'):
            if not f.get('tempo'):continue
            d=E.Element('direction',placement='above')
            met=E.SubElement(E.SubElement(d,'direction-type'),'metronome',**{'print-object':'no'})
            E.SubElement(met,'beat-unit').text='quarter'
            E.SubElement(met,'per-minute').text=f.get('tempo')
            m.insert(m.index(f),d);d.append(f)
    E.indent(r)
if __name__=='__main__':
    source,out,*others=sys.argv[1:]
    s=read(source);a,b,c=check(s);normalize(s)
    assert Path(source).resolve()!=Path(out).resolve()
    s.write(out,encoding='UTF-8',xml_declaration=True,pretty_print=True,doctype='<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">')
    for p in [out]+others:
        x,y,z=check(read(p))
        assert (a,b)==(x,y),('note, key, meter or lyric discrepancy',p)
        assert len(c)==len(z) and all(i==j and abs(v-w)<.02 for (i,v),(j,w) in zip(c,z)),('tempo discrepancy',p)
