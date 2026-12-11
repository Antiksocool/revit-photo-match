# Conjoin Camera Match

**Recover a historical camera viewpoint directly inside Autodesk Revit.**

Experimental pyRevit extension for heritage documentation, architectural visualization and Scan-to-BIM workflows. Match an archival photograph to an existing 3D model using corresponding control points, without manually guessing the camera position.

![Camera Match icon](ConjoinCameraMatch.extension/Conjoin%20Camera.tab/Photography.panel/Camera%20Match.pushbutton/icon%402x.png)

## Features

- Interactive image point selection with numbered markers and undo.
- Corresponding 3D surface picks inside Revit.
- Robust multi-start camera pose and focal-length estimation using OpenCV and SciPy.
- Per-point reprojection errors and RMSE diagnostics.
- Creates a separate perspective view; does not modify model geometry.
- Local computation; no cloud service or API key needed.

## Installation (Windows)

Requires Revit 2025, pyRevit (IronPython workflow), and external Python 3.10.

1. Download or clone this repository. Copy `ConjoinCameraMatch.extension` to `%APPDATA%\pyRevit\Extensions` (or your configured extension directory).
2. In PowerShell, from the repository root:

```powershell
.\setup.ps1
```

3. Reload pyRevit. Open a 3D model view and select **Conjoin Camera → Photography → Camera Match**.

If PowerShell scripts are restricted, run these commands manually:

```powershell
py -3.10 -m venv "$env:USERPROFILE\camera-match-venv"
& "$env:USERPROFILE\camera-match-venv\Scripts\python.exe" -m pip install numpy scipy opencv-python
```

## Workflow

1. Select the original JPG or PNG photograph.
2. Click an identifiable image point, then the corresponding model point.
3. Repeat for at least eight pairs, spread across different depths and heights. Prefer unchanged building geometry.
4. Select **Solve / finish**. Review the RMSE, estimated FOV and numbered point errors.
5. Accept to create a perspective view. Fine-tune the framing with the Revit SteeringWheel context menu **Increase/Decrease Focal Length** and **Move Crop Boundary**.

## Validation

Run `python test_solver.py` in the external Python environment. Synthetic results from the release candidate:

| Test | RMSE | Recovered focal length (true: 1800 px) |
|---|---:|---:|
| Exact points | 0.0000 px | 1800.000 px |
| 1 px Gaussian noise | 1.1784 px | 1802.533 px |

An earlier v0.1 prototype was also exercised by the author in Revit on a historical building model. The revised v0.2 UI still requires a Windows/Revit smoke test.

## Limitations

- Estimated FOV is **reported, not automatically applied**. Photo overlay is manual.
- Surface picking is not guaranteed vertex snapping.
- The solver assumes square pixels, centered principal point, no lens distortion, and non-coplanar control points.
- Historical cropping and building alterations may introduce systematic error. RMSE is a fit metric, not independent survey accuracy.
- Session JSON is stored locally in a temporary directory and contains model coordinates and image point coordinates. Review before sharing.

## Roadmap

Automatic framing, photo overlay, point editing and saved sessions, independent validation points, optional lens distortion and principal-point estimation.

## About

Developed for Conjoin's heritage and reality capture workflows. [Conjoin](https://con-join.io/).

Distributed under the [MIT License](LICENSE). No third-party historical photographs or client models are included.
