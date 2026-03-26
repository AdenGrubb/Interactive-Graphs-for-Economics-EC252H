Designed for MSU's EC 252H

An interactive economics visualiser built with matplotlib and numpy. It plots the IS-LM and AD-AS models side-by-side and lets you manipulate curve shifters in real time via sliders to observe how shocks propagate through the economy. A separate Labour Market view is also available.



---
**Requirements:** Python 3.9+

```bash
pip install -r requirements.txt
python islm_adas.py
```

---

**Building an Executable**
<br>

Windows:

```bat
build_exe.bat
```

Output: `dist\ISLM_ADAS_Model.exe`

<br>

macOS:

```bash
chmod +x build.sh
./build.sh
```

Output: `dist/ISLM_ADAS_Model.app`

