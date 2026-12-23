# -*- coding: utf-8 -*-
from medrag.config import path
"""Resumable dense encoding of passages.jsonl -> dense_v2.npy (e5-small, 256 tokens)."""
import json,os,sys,time
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(HERE,str(path('dense_v2.npy'))); PROG=os.path.join(HERE,str(path('dense_v2.progress')))
BUDGET=float(os.environ.get('BUDGET','80'))
ps=[json.loads(l) for l in open(os.path.join(HERE,str(path('passages.jsonl'))),encoding='utf-8')]
n=len(ps)
done=int(open(PROG).read()) if os.path.exists(PROG) else 0
if done>n: done=0
t0=time.time()
if done==0:
    emb=np.zeros((n,384),dtype='float32')
elif os.path.exists(OUT):
    emb=np.load(OUT)
else:
    done=0; emb=np.zeros((n,384),dtype='float32')
from sentence_transformers import SentenceTransformer
m=SentenceTransformer('intfloat/multilingual-e5-small',device='cpu')
m.max_seq_length=256
print('model loaded in %.1fs, start at %d/%d'%(time.time()-t0,done,n)); sys.stdout.flush()
B=32
while done<n:
    if time.time()-t0>BUDGET: break
    batch=ps[done:done+B]
    v=m.encode(['passage: '+p['indexed'][:1200] for p in batch],batch_size=B,
               normalize_embeddings=True,show_progress_bar=False)
    emb[done:done+len(batch)]=v
    done+=len(batch)
    np.save(OUT,emb); open(PROG,'w').write(str(done))
print('done %d/%d in %.1fs'%(done,n,time.time()-t0))
