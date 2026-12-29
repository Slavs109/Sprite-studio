"""Collect body, face morphs, overlays and wardrobe into plain arrays for baking and export."""
from items3 import *;import pickle
BI=np.array(B.Bv);r=-np.ones(N,int);r[BI]=range(len(BI));BF=[tuple(int(r[i]) for i in f) for f,g in zip(F0,G0) if g=='body']
BUV=[[B.UV[k] for k in ft] for ft,g in zip(B.FT,G0) if g=='body']
U='expression/units/caucasian/';u2=lambda n:tgt(U+n)
lr=lambda n:u2('eye'+'-left-'+n)+u2('eye-right-'+n) if n in('closure','opened-up','slit') else 2.1*(u2('eyebrows-left-'+n)+u2('eyebrows-right-'+n))
raw={'exp_happy':u2('mouth-corner-puller')*.95+lr('slit')*.35+lr('up')*.25+u2('mouth-part-later')*.25,'exp_angry':lr('down')*1.0+u2('nose-compression')*.6+u2('mouth-compression')*.5+u2('mouth-depression')*.35+lr('slit')*.35,
'exp_sad':lr('inner-up')*1.0+u2('mouth-depression')*.8+lr('slit')*.45,'exp_fear':lr('up')*.7+lr('inner-up')*.7+lr('opened-up')*.7+u2('mouth-open')*.30+u2('mouth-retraction')*.4,'exp_surprise':lr('up')*1.1+lr('opened-up')*.6+u2('mouth-open')*.6+u2('mouth-pursing')*.25,
'exp_pain':lr('slit')*1.6+lr('down')*.8+u2('mouth-upward-retraction')*.7+u2('mouth-parling')*.5+u2('nose-compression')*.6,
'blink_l':u2('eye-left-closure'),'blink_r':u2('eye-right-closure'),'vis_aa':u2('mouth-open')*.75,'vis_oo':u2('mouth-pursing')*.7+u2('mouth-protusion')*.5+u2('mouth-open')*.2,'vis_ee':u2('mouth-retraction')*.6+u2('mouth-part-later')*.6,
'face_jaw_wide':tgt('head/head-square')*.8+tgt('chin/chin-bones-incr')*.8+tgt('chin/chin-width-incr')*.7,'face_jaw_narrow':tgt('head/head-triangular')*.5+tgt('chin/chin-triangle')*.8+tgt('chin/chin-width-decr')*.8,'face_nose_big':tgt('nose/nose-scale-horiz-incr')*.7+tgt('nose/nose-scale-depth-incr')*.7+tgt('nose/nose-scale-vert-incr')*.6,
'face_nose_hook':tgt('nose/nose-hump-incr')*.9+tgt('nose/nose-point-down')*.8+tgt('nose/nose-scale-depth-incr')*.3,'face_eyes_narrow':both('eye-height1-decr','eyes')*.8+both('eye-height2-decr','eyes')*.9+both('eye-height3-decr','eyes')*.8,'face_cheeks_gaunt':both('cheek-volume-decr','cheek')*1.0+both('cheek-bones-incr','cheek')*.7,
'face_lips_full':tgt('mouth/mouth-lowerlip-volume-incr')+tgt('mouth/mouth-upperlip-volume-incr')*.9+tgt('mouth/mouth-lowerlip-height-incr')*.4,'face_ears_pointed':both('ear-shape-pointed','ears')+both('ear-scale-vert-incr','ears')*.8,'face_age':tgt('head/head-age-incr')*.9+tgt('macrodetails/caucasian-male-old')*.35-tgt('macrodetails/caucasian-male-young')*.35}
FACE={}
hm=np.clip(bh_:=W[:,[IX[n] for n in('head','jaw','eye_l','eye_r','neck')]].sum(1),0,1)
for k,d in raw.items():
    d=mor(d)*hm[:,None]
    if k=='vis_aa':d*=.8
    # lids must slide over the eyeballs, never through them
    Q=P+d
    for s in 'lr':
        c,rr=EYEC[s],EYER[s];v=Q-c;l=np.linalg.norm(v,axis=1);own=np.linalg.norm(P-c,axis=1)>rr-.002;ix=(l<rr+.0070)&(v[:,2]>rr*.35)&own&np.isin(np.arange(N),fv);Q[ix]=c+v[ix]/l[ix][:,None]*(rr+.0070)
    d=Q-P;FACE[k]=np.where(np.linalg.norm(d,axis=1)[:,None]>1e-5,d,0)
D_all={**BODY,**FACE}
parts={}
def rec(g,**k): return dict(V=g.V,F=g.F,W=g.W,D={a:d for a,d in g.D.items() if abs(d).max()>1e-5},FM=g.FM,X={a:g.X[a] for a in('tu','tv','ts') if a in g.X},**k)
# body: region per face
reg=[None]*len(BF);cent={}
for name,g in BODYP:
    for f in g.F:cent[tuple(np.round(g.V[list(f)].mean(0),6))]=name
reg=[cent[tuple(np.round(P[BI][list(f)].mean(0),6))] for f in BF]
zone={}
q=lambda c,r:np.exp(-(((P[BI]-np.array(c))/np.array(r))**2).sum(1));PB=P[BI];wb=W[BI]
lipc=[0,NT[1]-.068,NT[2]-.02];zone['lip']=np.clip(1.7*np.exp(-((PB[:,0]/.040)**4+((PB[:,1]-lipc[1]+.010*(PB[:,0]/.04)**2*-1)/.0135)**4))*(PB[:,2]>NT[2]-.06),0,1)
fl=np.zeros(len(BI))
for s in(1,-1):fl=np.maximum(fl,.8*q([s*.095,NT[1]-.012,.21],[.045,.034,.08]));fl=np.maximum(fl,.9*q([s*.185,1.12,.02],[.035,.06,.06]))
fl=np.maximum(fl,.75*q([0,NT[1],NT[2]],[.024,.022,.04]));hdw=sum(wb[:,IX[n]] for n in NM if n[-4:-2] in('02','03') and n[:3] in('thu','ind','mid','rin','pin'));fl=np.maximum(fl,.6*hdw);zone['flush']=fl
sk=np.zeros(len(BI))
for s in 'lr':
    d=(PB-EYEC[s])/np.array([.060,.050,.09]);l=np.sqrt((d**2).sum(1));sk=np.maximum(sk,(1-ss((l-.92)/.55))*(PB[:,2]>.1))
zone['socket']=sk*.55;mi=np.zeros(len(BI));cm=np.where((abs(PB[:,0])<.020)&(abs(PB[:,1]-lipc[1])<.05)&(PB[:,2]>.12))[0]
for i in cm:
    e=PB[cm]-PB[i];mi[i]=float(((abs(e[:,0])<.007)&(abs(e[:,1])<.007)&(e[:,2]>.010)).any())
zone['mouthin']=mi
bodyG=Geo(PB,BF,wb,{k:d[BI] for k,d in D_all.items()},m='skin');bn=np.zeros(N,bool)
parts['body']=rec(bodyG,UV=BUV,REG=reg,ZONE=zone)
# eyes: white and iris parts
for s in 'lr':
    v,f,a=B.eyeball(s,24,16);g=Geo(v,f,m='eyewhite').rigid('eye_'+s);g.D={};fa=np.array([a[list(x)].mean() for x in f]);g.FM=['iris' if x<.60 else 'eyewhite' for x in fa];parts['eye_'+s]=rec(g,ANG=a,C=EYEC[s],R=EYER[s])
def helper(names,m):
    f=[f for f,g in zip(F0,G0) if g in names];g=Geo(P,f,W,{k:d for k,d in FACE.items()},m=m).compact();return g
la=[]
for s in 'lr':
    for i in(1,2):
        g=helper((f'helper-{s}-eyelashes-{i}',),'lash');c=EYEC[s];
        if g.V[:,1].mean()<c[1]-.0:g=None if 0 else g;k=.15
        else:k=.75
        d=g.V-c;l=np.linalg.norm(d,axis=1);base=np.percentile(l,20);t=np.clip((l-base)/(l.max()-base+1e-6),0,1);n=d/l[:,None];g.V=c+n*(np.maximum(l*0+EYER[s]+.0055+(.0030 if g.V[:,1].mean()<c[1] else 0),0)+(t*.012*k)[:,None][:,0])[:,None];la.append(g)
parts['lashes']=rec(join(*la))
mo=[helper(('helper-upper-teeth',),'teeth'),helper(('helper-lower-teeth',),'teeth'),helper(('helper-tongue',),'tongue')]
for g in mo:g.V=(g.V-g.V.mean(0))*[.62,.70,.75]+g.V.mean(0)+[0,0,-.020]
parts['mouth']=rec(join(*mo))
face_src=Geo(P[fv],[],W[fv],{k:d[fv] for k,d in D_all.items()})
IT={}
for id,it in ITEMS.items():
    if it.get('face'):
        for r_,g in it['parts']:
            d,i=cKDTree(face_src.V).query(g.V,4);w=1/(d+2e-3)**2;w/=w.sum(1,keepdims=True)
            for k in FACE:g.D[k]=np.einsum('nk,nkb->nb',w,face_src.D[k][i])
    V=join(*[g for _,g in it['parts']]);rg=sum(([r_]*len(g.F) for r_,g in it['parts']),[]);IT[id]=dict(rec(V,REG=rg),**{k:v for k,v in it.items() if k!='parts'})
for g in list(IT.values())+list(parts.values()):
    w=g['W'];o=np.argsort(-w,1)[:,4:];np.put_along_axis(w,o,0,1);w/=np.maximum(w.sum(1,keepdims=True),1e-9)
pickle.dump(dict(items=IT,parts=parts,NM=NM,PAR=PAR,J=J,FACE=list(FACE),BODY=list(BODY),NT=NT,EYEC=EYEC,EYER=EYER,HC=HC),open('hi.pkl','wb'))
if __name__=='__main__':
    for k,v in {**IT,**parts}.items():print(k,len(v['V']),sum(len(f)-2 for f in v['F']),sorted(set(v['FM'])),len(v['D']))
