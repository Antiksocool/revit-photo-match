import json, sys
import numpy as np
import cv2
from scipy.optimize import least_squares

def solve(data):
    X=np.asarray(data['xyz'],float); uv=np.asarray(data['uv'],float)
    w,h=map(float,data['size'])
    if X.ndim!=2 or X.shape[1]!=3 or uv.shape!=(len(X),2) or len(X)<8 or not np.isfinite(X).all() or not np.isfinite(uv).all() or not np.isfinite([w,h]).all() or min(w,h)<=0: raise ValueError('Invalid point pairs or image dimensions')
    center=X.mean(0); scale=np.sqrt(np.mean(np.sum((X-center)**2,axis=1)))
    if scale<=0: raise ValueError('Coincident 3D points')
    X=(X-center)/scale
    if len(X)<8 or not np.isfinite(X).all() or np.linalg.matrix_rank(X)<3 or not np.isfinite(uv).all(): raise ValueError('Need at least 8 finite non-coplanar point pairs')
    def K(f): return np.array([[f,0,w/2],[0,f,h/2],[0,0,1.]])
    def residual(p):
        q=cv2.projectPoints(X,p[:3],p[3:6],K(np.exp(p[6])),None)[0].reshape(-1,2)
        return (q-uv).ravel()
    best=None
    for f in np.geomspace(w*.25,w*5,12):
        ok,r,t=cv2.solvePnP(X,uv,K(f),None,flags=cv2.SOLVEPNP_EPNP)
        if not ok: continue
        p=np.r_[r.ravel(),t.ravel(),np.log(f)]
        fit=least_squares(residual,p,bounds=([-np.inf]*6+[np.log(w*.15)],[np.inf]*6+[np.log(w*10)]),loss='soft_l1',f_scale=4,max_nfev=500)
        R=cv2.Rodrigues(fit.x[:3])[0]; t=fit.x[3:6]
        if np.any((X@R.T+t)[:,2]<=0): continue
        if best is None or fit.cost<best.cost: best=fit
    if best is None: raise ValueError('No camera solution with all points in front')
    p=best.x; R=cv2.Rodrigues(p[:3])[0]; f=np.exp(p[6]); err=np.linalg.norm(residual(p).reshape(-1,2),axis=1)
    return dict(eye=(center-scale*R.T@p[3:6]).tolist(),forward=R[2].tolist(),up=(-R[1]).tolist(),focal_px=float(f),hfov=float(np.degrees(2*np.arctan(w/2/f))),vfov=float(np.degrees(2*np.arctan(h/2/f))),rmse=float(np.sqrt(np.mean(err**2))),errors=err.tolist(),projected=(uv+residual(p).reshape(-1,2)).tolist(),condition=float(np.linalg.cond(best.jac)),focal_at_bound=bool(f<w*.151 or f>w*9.99))
if __name__=='__main__':
    with open(sys.argv[1]) as f: data=json.load(f)
    result=solve(data)
    with open(sys.argv[2],'w') as f: json.dump(result,f,indent=2)
