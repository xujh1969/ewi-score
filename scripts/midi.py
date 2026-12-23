"""Render the checked concert-pitch part with tempo, key and meter changes."""
import sys
from fractions import Fraction as F
from score import read,check
import mido
src,out=sys.argv[1:3]
s=read(src);bars,notes,tempi=check(s)
assert s.find('.//transpose') is None, 'Use concert pitch'
assert s.find('.//grace') is None, 'Realize grace notes with explicit durations first'
ticks=3360
mid=mido.MidiFile(type=0,ticks_per_beat=ticks)
track=mid.add_track()
items=[]
def push(q,msg):
    items.append((round(q*ticks),msg))
push(0,mido.Message('program_change',program=65))
for t,bpm in tempi:push(t,mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm)))
start=[F(0)]
for i,(d,(num,den),fifths) in enumerate(bars):
    if not i or bars[i-1][1]!=(num,den):
        push(start[-1],mido.MetaMessage('time_signature',numerator=num,denominator=den))
    if not i or fifths!=bars[i-1][2]:
        mode=s.findall('part/measure')[i].findtext('attributes/key/mode','major')
        keys=('Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m C#m G#m D#m A#m' if mode=='minor' else 'Cb Gb Db Ab Eb Bb F C G D A E B F# C#').split()
        push(start[-1],mido.MetaMessage('key_signature',key=keys[7+fifths]))
    start.append(start[-1]+d)
held=None
for i,t,d,n,w,ties in notes:
    pos=start[i-1]+t
    if 'stop' in ties:assert held==(n,pos)
    else:
        assert held is None
        push(pos,mido.Message('note_on',note=n,velocity=86 if t.denominator==1 else 79))
    if 'start' in ties:held=(n,pos+d)
    else:
        push(pos+d-min(d/8,F(1,40)),mido.Message('note_off',note=n,velocity=0))
        held=None
assert held is None
push(start[-1],mido.MetaMessage('end_of_track'))
last=0
for t,msg in sorted(items,key=lambda z:z[0]):
    track.append(msg.copy(time=t-last));last=t
mid.save(out)
test=mido.MidiFile(out)
print('seconds',test.length)
