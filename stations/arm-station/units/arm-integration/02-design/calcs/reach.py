import sys, math, numpy as np
sys.path.insert(0,'.')
from arm_model import *
def fk_batch(Q):
    """Q (N,6) -> flange origin (N,3), flange z (N,3) in the BASE frame."""
    N=len(Q); M=np.tile(np.eye(4),(N,1,1))
    for i,(jf,j) in enumerate(zip(JOINT_FIXED,URDF_JOINTS)):
        a=np.array(j[2],float); q=Q[:,i]
        K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]])
        R=np.eye(3)[None]+np.sin(q)[:,None,None]*K[None]+(1-np.cos(q))[:,None,None]*(K@K)[None]
        Tq=np.tile(np.eye(4),(N,1,1)); Tq[:,:3,:3]=R
        M=M@jf[None]@Tq
    z=M[:,:3,2]; o=M[:,:3,3]+FLANGE_Z6*z
    return o,z
if __name__=="__main__":
    rng=np.random.default_rng(0); N=400000
    lo=Q_LO+SOFT_MARGIN+5*D2R; hi=Q_HI-SOFT_MARGIN-5*D2R   # 10 deg total margin
    Q=rng.uniform(lo,hi,(N,6)); Q[:,0]=0
    o,z=fk_batch(Q)
    h=np.abs(z[:,2])<math.sin(3*D2R)
    o,z,Qh=o[h],z[h],Q[h]
    tcp=o+FORK_L*z+np.array([0,0,-FORK_DROP])
    r=np.hypot(tcp[:,0],tcp[:,1]); az=np.degrees(np.arctan2(tcp[:,1],tcp[:,0]))
    hd=np.degrees(np.arctan2(z[:,1],z[:,0]))
    rel=(hd-az+180)%360-180
    print(len(o),"level-paddle samples")
    for zz in (0.04,0.08,0.12,0.15,0.20,0.25,0.30,0.345):
        sel=np.abs(tcp[:,2]-zz)<0.01
        print(f"z {zz*1e3:4.0f}:", end=" ")
        for rr in range(150,560,50):
            s2=sel&(np.abs(r-rr/1e3)<0.025)
            if s2.sum()==0: print(f"{rr}:--",end="  "); continue
            rels=np.sort(rel[s2]); 
            # coverage bins of 30 deg
            bins=np.unique(((rels+180)//30).astype(int))
            print(f"{rr}:{''.join('X' if b in bins else '.' for b in range(12))}",end="  ")
        print()
