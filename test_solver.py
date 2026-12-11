import sys, pathlib
sys.path.insert(0,str(next(pathlib.Path(__file__).parent.rglob('solver.py')).parent))
from solver import solve
import numpy as np, cv2
rng=np.random.default_rng(42); X=rng.uniform(-8,8,(20,3))+[1000,2000,300]; w,h=2560,1392; f=1800.; r=np.array([.12,-.2,.05]); R=cv2.Rodrigues(r)[0]; eye=np.array([1000,2000,270]); t=-R@eye; K=np.array([[f,0,w/2],[0,f,h/2],[0,0,1.]])
uv=cv2.projectPoints(X,r,t,K,None)[0].reshape(-1,2)
for noise in [0,1]:
 result=solve(dict(xyz=X.tolist(),uv=(uv+rng.normal(0,noise,uv.shape)).tolist(),size=[w,h])); error=np.linalg.norm(np.array(result['eye'])-eye); print('noise=%s RMSE=%.4f px eye error=%.4f units focal=%.3f px'%(noise,result['rmse'],error,result['focal_px'])); assert error<.2 and abs(result['focal_px']-f)<15
