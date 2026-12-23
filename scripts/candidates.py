"""Windowed pitch candidates for a stem, not a finished transcription."""
import sys,subprocess,csv,numpy as np
from scipy.signal import find_peaks
src,out=sys.argv[1:3]
sr=12000
x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',src,'-ac','1','-ar',str(sr),'-f','f32le','-']),'<f4')
m=np.arange(40.,92.,.125)
h=np.arange(1,10)
k=np.rint(440*2**((m[:,None]-69)/12)*h*8192/sr).astype(int)
k[k>=4096]=0
win=np.hanning(1080)
prev=np.zeros(4097)
with open(out,'w',newline='') as fp:
    writer=csv.writer(fp);writer.writerow(['sec','rms','flux','midi1','score1','midi2','score2','midi3','score3'])
    for i in range(0,len(x)-1080,240):
        a=x[i:i+1080]
        f=abs(np.fft.rfft(a*win,8192));f[0]=0
        flux=np.maximum(f-prev,0).sum();prev=f
        score=(f[k]**.65/h**.22).sum(axis=1)*(.32+.68*np.minimum(1,f[k[:,0]]/(.1*f.max()+1e-8)))
        p=find_peaks(score,distance=6)[0]
        peaks=p[score[p].argsort()[::-1][:3]]
        vals=[v for j in peaks for v in (round(m[j],3),round(score[j],4))]
        writer.writerow([round((i+540)/sr,4),round(float(np.std(a)),6),round(flux,3)]+vals+['']*(6-len(vals)))
