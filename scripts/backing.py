"""Local HTDemucs vocal separation. Retain the original time origin."""
import sys, subprocess as sp, os
from pathlib import Path
import numpy as np
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model

src, folder = map(Path,sys.argv[1:3])
folder.mkdir(parents=True,exist_ok=True)
out=folder/(src.stem+'_去人声伴奏.mp3')
vocal_out=folder/(src.stem+'_人声.mp3')
for target in (out,vocal_out):
    if target.exists(): raise FileExistsError(target)
torch.set_num_threads(min(5,os.cpu_count() or 1))
model=get_model('htdemucs').eval()
sr=model.samplerate
def read(path):
    data=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-ar',str(sr),'-ac','2','-f','f32le','-'])
    return torch.from_numpy(np.frombuffer(data,'<f4').copy().reshape(-1,2).T)
def export(path,a):
    sp.run(['ffmpeg','-v','error','-n','-f','f32le','-ar',str(sr),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','320k',str(path)],input=a.T.contiguous().numpy().tobytes(),check=True)
mix=read(src)
ref=mix.mean(0)
mu,sd=ref.mean(),ref.std()
if not sd>1e-7: raise ValueError('No usable stereo mean')
device='cuda' if torch.cuda.is_available() else 'cpu'
with torch.no_grad():
    stems=apply_model(model,((mix-mu)/sd)[None],device=device,shifts=0,split=True,overlap=.25,progress=True)[0].cpu()*sd+mu
v=model.sources.index('vocals')
back=sum(x for i,x in enumerate(stems) if i!=v)
# Keep the complete separation timeline, including all quiet passages.
for path,track in ((out,back),(vocal_out,stems[v])):
    if track.shape!=mix.shape or not track.isfinite().all():
        raise ValueError(f'Invalid separated track: {path}')
    peak=track.abs().max().item()
    gain=min(1.,.92/max(peak,1e-9))
    export(path,track*gain)
    check=read(path)
    if check.shape!=mix.shape or not check.isfinite().all():
        raise ValueError(f'Audio length or sample error: {path}')
    if track.std()>1e-6 and check.std()<1e-8:
        raise ValueError(f'Unexpected silence: {path}')
    print(path,'frames, seconds, peak, gain:',check.shape[1],check.shape[1]/sr,check.abs().max().item(),gain)
    del check
if '--stems' in sys.argv:
    import soundfile as sf
    for key,a in zip(model.sources,stems):
        dest=folder/(src.stem+'_'+key+'.wav')
        if dest.exists(): raise FileExistsError(dest)
        sf.write(dest,a.T.numpy(),sr,subtype='FLOAT')
