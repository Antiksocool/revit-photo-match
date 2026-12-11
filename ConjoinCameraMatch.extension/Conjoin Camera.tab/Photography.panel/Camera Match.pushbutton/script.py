# -*- coding: utf-8 -*-
__title__ = 'Camera Match'
__doc__ = 'Match historical photo to Revit geometry. MVP: pose + focal estimate.'
import os, json, tempfile, subprocess, traceback
from pyrevit import revit, DB, forms, script
from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.Exceptions import OperationCanceledException
import clr
clr.AddReference('PresentationFramework')
clr.AddReference('PresentationCore')
clr.AddReference('WindowsBase')
from System import Uri, UriKind
from System.Windows import Window, Thickness, HorizontalAlignment, VerticalAlignment
from System.Windows.Controls import DockPanel, StackPanel, Button, TextBlock, Canvas, Image, Dock, Orientation
from System.Windows.Media import Brushes, Stretch, SolidColorBrush, Color
from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption
from System.Windows.Shapes import Ellipse
from System.Windows.Input import MouseButtonState
from System.Windows import FontWeights

uidoc=revit.uidoc; doc=revit.doc
class PhotoPicker(Window):
    def __init__(self, photo, points):
        self.Title='Conjoin Camera Match | Control point %d' % (len(points)+1)
        self.Width=1150; self.Height=800; self.MinWidth=400; self.MinHeight=300
        self.result=None; self.points=points; self.factor=0; self.ox=0; self.oy=0
        self.bitmap=BitmapImage(); self.bitmap.BeginInit(); self.bitmap.CacheOption=BitmapCacheOption.OnLoad; self.bitmap.UriSource=Uri(photo,UriKind.Absolute); self.bitmap.EndInit()
        self.w=self.bitmap.PixelWidth; self.h=self.bitmap.PixelHeight
        root=DockPanel(); root.Background=Brushes.White; bar=StackPanel(); bar.Orientation=Orientation.Horizontal
        for label,handler in [('Solve / finish',self.finish),('Undo last pair',self.undo),('Cancel',self.cancel)]:
            b=Button(); b.Content=label; b.Margin=Thickness(5); b.Padding=Thickness(8); b.Click+=handler; b.Foreground=Brushes.White if label=='Solve / finish' else Brushes.Black; b.Background=SolidColorBrush(Color.FromRgb(20,105,125)) if label=='Solve / finish' else Brushes.WhiteSmoke; b.IsEnabled=(len(points)>=8 if label=='Solve / finish' else (bool(points) if label=='Undo last pair' else True)); bar.Children.Add(b)
        info=TextBlock(); info.Text='Pairs: %d | minimum 8 | click an unchanged corner' % len(points); info.Margin=Thickness(8); bar.Children.Add(info)
        DockPanel.SetDock(bar,Dock.Top); root.Children.Add(bar)
        self.canvas=Canvas(); self.canvas.Background=Brushes.DimGray; root.Children.Add(self.canvas); self.Content=root
        self.img=Image(); self.img.Source=self.bitmap; self.img.Stretch=Stretch.Fill; self.canvas.Children.Add(self.img)
        self.canvas.SizeChanged+=self.redraw; self.canvas.MouseLeftButtonDown+=self.click
    def redraw(self,s,e):
        self.canvas.Children.Clear(); self.canvas.Children.Add(self.img)
        self.factor=min(self.canvas.ActualWidth/self.w,self.canvas.ActualHeight/self.h)
        if self.factor<=0:return
        self.ox=(self.canvas.ActualWidth-self.w*self.factor)/2; self.oy=(self.canvas.ActualHeight-self.h*self.factor)/2
        self.img.Width=self.w*self.factor; self.img.Height=self.h*self.factor; Canvas.SetLeft(self.img,self.ox); Canvas.SetTop(self.img,self.oy)
        for i,p in enumerate(self.points):
            x=self.ox+p[0]*self.factor; y=self.oy+p[1]*self.factor
            mark=Ellipse(); mark.Width=10; mark.Height=10; mark.Stroke=Brushes.Red; mark.StrokeThickness=2; mark.IsHitTestVisible=False
            self.canvas.Children.Add(mark); Canvas.SetLeft(mark,x-5); Canvas.SetTop(mark,y-5)
            txt=TextBlock(); txt.Text=str(i+1); txt.Foreground=Brushes.Yellow; txt.Background=Brushes.Black; txt.IsHitTestVisible=False; self.canvas.Children.Add(txt); Canvas.SetLeft(txt,x+6); Canvas.SetTop(txt,y-10)
    def click(self,s,e):
        if self.factor<=0:return
        p=e.GetPosition(self.canvas); x=(p.X-self.ox)/self.factor; y=(p.Y-self.oy)/self.factor
        if 0<=x<self.w and 0<=y<self.h: self.result=[x,y]; self.Close()
    def finish(self,s,e): self.result='finish'; self.Close()
    def undo(self,s,e): self.result='undo'; self.Close()
    def cancel(self,s,e): self.Close()

def main():
    if not isinstance(doc.ActiveView,DB.View3D): forms.alert('Open a 3D view first.'); return
    photo=forms.pick_file(file_ext='png',files_filter='Images (*.png;*.jpg;*.jpeg)|*.png;*.jpg;*.jpeg')
    if not photo:return
    uv=[]; xyz=[]
    while True:
        picker=PhotoPicker(photo,uv); picker.ShowDialog(); val=picker.result
        if val is None:return
        if val=='undo':
            if uv: uv.pop(); xyz.pop()
            continue
        if val=='finish':
            if len(uv)>=8:break
            forms.alert('Need at least 8 pairs.'); continue
        try:
            with forms.WarningBar(title='Pick corresponding 3D surface point #%d | Esc to retry' % (len(uv)+1)):
                ref=uidoc.Selection.PickObject(ObjectType.PointOnElement,'Pick the exact corresponding point')
            p=ref.GlobalPoint
            if p is None: raise ValueError('No 3D point returned')
            uv.append(val); xyz.append([p.X,p.Y,p.Z])
        except OperationCanceledException:continue
    cfg=script.get_config(); exe=getattr(cfg,'python_exe','')
    if not exe or not os.path.isfile(exe):
        exe=os.path.join(os.path.expanduser('~'),'camera-match-venv','Scripts','python.exe')
        if not os.path.isfile(exe): exe=forms.pick_file(file_ext='exe', title='Select external Python python.exe (with numpy, scipy, opencv-python)')
        if not exe:return
        cfg.python_exe=exe; script.save_config()
    folder=tempfile.mkdtemp(prefix='ConjoinCameraMatch_'); inp=os.path.join(folder,'points.json'); out=os.path.join(folder,'result.json')
    with open(inp,'w') as f: json.dump(dict(xyz=xyz,uv=uv,size=[picker.w,picker.h]),f)
    solver=os.path.join(os.path.dirname(__file__),'solver.py')
    proc=subprocess.Popen([exe,solver,inp,out],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    stdout,stderr=proc.communicate()
    if proc.returncode!=0: forms.alert('Solver failed:\n'+str(stderr)+'\nData: '+folder); return
    with open(out) as f:r=json.load(f)
    msg='RMSE: %.2f px\nHorizontal FOV: %.2f deg\nVertical FOV: %.2f deg\nEye (internal feet): %s\n\nPer-point errors: %s\n\nFOV/crop not automatically applied. Create pose-only view?' % (r['rmse'],r['hfov'],r['vfov'],r['eye'],', '.join('P%d: %.1f'%(i+1,e) for i,e in enumerate(r['errors'])))
    if r['focal_at_bound'] or r['condition']>1e5:msg='WARNING: poorly constrained camera.\n'+msg
    print('Session: '+folder); print(msg)
    if not forms.alert(msg,yes=True,no=True):return
    vft=next(v for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if v.ViewFamily==DB.ViewFamily.ThreeDimensional)
    with revit.Transaction('Conjoin Camera Match - new view'):
        view=DB.View3D.CreatePerspective(doc,vft.Id)
        view.Name='Camera Match '+str(view.Id.Value)
        view.SetOrientation(DB.ViewOrientation3D(DB.XYZ(*r['eye']),DB.XYZ(*r['up']),DB.XYZ(*r['forward'])))
        view.SaveOrientation()
    uidoc.ActiveView=view
    forms.alert('New perspective created. Adjust crop/FOV manually.\nSession files: '+folder)
try:main()
except Exception: forms.alert(traceback.format_exc())
