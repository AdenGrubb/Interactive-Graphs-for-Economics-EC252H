"""
IS-LM / AD-AS Interactive Model
All curve shifters included. Animation restores pre-shock state on Stop.

Curve shifters
──────────────
IS (rightward when positive, leftward when negative):
  G   Government spending        +
  T   Taxes                      - (↑T → IS left)
  C   Consumer confidence        +
  I   Investment / future MPK    +
  NFP Net factor payments        +
  Yf  Expected future income     +

LM (rightward = lower r-intercept):
  M   Money supply               +
  Pe  Inflation expectations     + (↑πe → LM right/down)

FE / LRAS (rightward when positive):
  A   Productivity               +
  K   Capital stock              +
  Ls  Labour supply              +
  Tl  Labour / income taxes      - (↑Tl → FE left)

Model equations
───────────────
  IS_int  = r0 + IS_net * 0.10
  LM_int  = r0 - LM_net * 0.10      (falls when LM shifts right)
  Y_star  = Y0 + FE_net * 0.90

  IS curve:  r = IS_int - slope_IS*(Y - Y0)   [downward sloping]
  LM curve:  r = LM_int + slope_LM*(Y - Y0)   [upward sloping]
  AD curve:  P = AD_int - slope_AD*(Y - Y0)   [downward sloping]

  SR (IS=LM):  Y_sr = Y0 + (IS_int - LM_int)/(slope_IS + slope_LM)
  LR:          Y*,  r_lr = IS_int - slope_IS*(Y_star - Y0)
               P_lr = P0 + slope_AD*(Y_sr - Y_star)   [AD crosses LRAS]
               LM_int_lr = r_lr - slope_LM*(Y_star - Y0)
"""

import sys, time
import matplotlib
if sys.platform == "darwin" and matplotlib.get_backend() == "MacOSX":
    matplotlib.use("TkAgg")
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.widgets import Slider, Button, CheckButtons
from matplotlib.lines import Line2D

# ── Colours ───────────────────────────────────────────────────────────────────
C_IS   = "#1a6fba"
C_LM   = "#1a8c5e"
C_FE   = "#c0392b"
C_AD   = "#1a6fba"
C_LRAS = "#1a8c5e"
C_SRAS = "#c0392b"
C_EQLR = "#e67e22"
C_EQSR = "#8e44ad"
C_PATH = "#aaaaaa"
BG     = "#fafaf8"
PANEL  = "#f2f1ec"

# ── Parameters ────────────────────────────────────────────────────────────────
Y0       = 100.0
r0       = 5.0
P0       = 1.0          # sticky price level (SRAS always here in static view)
slope_IS = 0.08
slope_LM = 0.08
slope_AD = 0.012
Y_range  = np.array([50.0, 155.0])     # 2 pts — all curves are straight lines
_dY      = Y_range - Y0               # precomputed constant for curve functions

N0       = 100.0
w0       = 10.0
slope_ND = 0.08
slope_NS = 0.08
N_range  = np.array([50.0, 155.0])
_dN      = N_range - N0

CURRENT_MODEL = 'islm'

# ── Slider layout: (id, label, group, color, sign: +1 right, -1 left) ────────
SL_DEFS_ISLM = [
    # IS group (left column)
    ("G",   "Gov. spending  G",          "IS", C_IS,  +1),
    ("T",   "Taxes  T   [↑ = IS left]",  "IS", C_IS,  -1),
    ("C",   "Consumption  C",            "IS", C_IS,  +1),
    ("I",   "Investment  I",             "IS", C_IS,  +1),
    ("NFP", "Net factor pmts  NFP",      "IS", C_IS,  +1),
    ("Yf",  "Future income  Yf",         "IS", C_IS,  +1),
    # LM group (right column, top)
    ("M",   "Money supply  M",           "LM", C_LM,  +1),
    ("Pe",  "Inflation exp.  πe  [↑ = LM right]", "LM", C_LM, +1),
    # FE group (right column, bottom)
    ("A",   "Productivity  A",           "FE", C_FE,  +1),
    ("K",   "Capital stock  K",          "FE", C_FE,  +1),
    ("Ls",  "Labour supply  Ls",         "FE", C_FE,  +1),
    ("Tl",  "Labour taxes  Tl  [↑ = FE left]", "FE", C_FE, -1),
]

SL_DEFS_LABOR = [
    ("A_lab", "Productivity A", "ND", C_IS, +1),
    ("K_lab", "Capital stock K", "ND", C_IS, +1),
    ("Wealth", "Wealth (shifts NS left)", "NS", C_LM, -1),
    ("Taxes", "Taxes (shifts NS left)", "NS", C_LM, -1),
    ("Pop", "Working Age Pop", "NS", C_LM, +1),
]

# ── Model ─────────────────────────────────────────────────────────────────────
def compute_islm(vals):
    """
    vals: dict {sid: float}
    All variables contribute positively or negatively to IS/LM/FE shifts
    according to SL_DEFS_ISLM sign column.
    """
    IS_net = sum(vals.get(s,0)*sgn for s,_,g,_,sgn in SL_DEFS_ISLM if g=="IS") * 0.10
    LM_net = sum(vals.get(s,0)*sgn for s,_,g,_,sgn in SL_DEFS_ISLM if g=="LM") * 0.10
    FE_net = sum(vals.get(s,0)*sgn for s,_,g,_,sgn in SL_DEFS_ISLM if g=="FE") * 0.90

    IS_int = r0 + IS_net
    LM_int = r0 - LM_net          # falls when LM moves right (↑M)

    Y_sr = Y0 + (IS_int - LM_int) / (slope_IS + slope_LM)
    r_sr = IS_int - slope_IS * (Y_sr - Y0)

    Y_star = Y0 + FE_net
    r_lr   = IS_int - slope_IS * (Y_star - Y0)

    # AD intercept: AD(P0) = Y_sr  (SR dot lies on AD curve)
    AD_int = P0 + slope_AD * (Y_sr - Y0)

    # LR price: AD curve crosses LRAS at Y_star
    P_lr = max(0.10, P0 + slope_AD * (Y_sr - Y_star))

    # LM intercept at LR: LM passes through (Y_star, r_lr)
    LM_int_lr = r_lr - slope_LM * (Y_star - Y0)

    return dict(
        Y_sr=Y_sr,     r_sr=r_sr,
        Y_star=Y_star, r_lr=r_lr,
        P_lr=P_lr,
        IS_int=IS_int, LM_int=LM_int, LM_int_lr=LM_int_lr,
        AD_int=AD_int,
    )

def compute_labor(vals):
    ND_net = sum(vals.get(s,0)*sgn for s,_,g,_,sgn in SL_DEFS_LABOR if g=="ND") * 0.10
    NS_net = sum(vals.get(s,0)*sgn for s,_,g,_,sgn in SL_DEFS_LABOR if g=="NS") * 0.10
    W_D_int = w0 + ND_net 
    W_S_int = w0 - NS_net
    N_star = N0 + (W_D_int - W_S_int) / (slope_ND + slope_NS)
    W_star = W_D_int - slope_ND * (N_star - N0)
    return dict(W_D_int=W_D_int, W_S_int=W_S_int, N_star=N_star, W_star=W_star)

def rIS(i): return i - slope_IS * _dY
def rLM(i): return i + slope_LM * _dY
def pAD(i): return i - slope_AD * _dY
def wND(i): return i - slope_ND * _dN
def wNS(i): return i + slope_NS * _dN

# ── Figure ────────────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(14, 9.2), facecolor=BG)
fig.canvas.manager.set_window_title("Interactive Economics Engine")

# Tabs
ax_tab_islm = fig.add_axes([0.33, 0.945, 0.16, 0.035])
btn_tab_islm = Button(ax_tab_islm, 'IS-LM / AD-AS Menu', color='#e0e0e0', hovercolor='#bbd8f0')

ax_tab_labor = fig.add_axes([0.51, 0.945, 0.16, 0.035])
btn_tab_labor = Button(ax_tab_labor, 'Labor Market Menu', color='#e0e0e0', hovercolor='#bbd8f0')

# Graphs occupy upper portion
gs = gridspec.GridSpec(1, 2,
    left=0.06, right=0.97, top=0.93, bottom=0.395, wspace=0.30)
ax_il = fig.add_subplot(gs[0])   # IS-LM
ax_aa = fig.add_subplot(gs[1])   # AD-AS
ax_labor = fig.add_subplot(gs[:]) # Labor
ax_labor.set_visible(False)

for ax, xl, yl, ti in [
    (ax_il, "Output  Y", "Real interest rate  r  (%)", "IS-LM Model"),
    (ax_aa, "Output  Y", "Price level  P",              "AD-AS Model"),
    (ax_labor, "Employment  N", "Real Wage  w",         "Labor Market"),
]:
    ax.set_facecolor(PANEL)
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#999')
    ax.tick_params(labelsize=8.5, color='#999')
    ax.grid(True, ls='--', lw=0.4, color='#ccc', alpha=0.9)
    ax.set_xlabel(xl, fontsize=9, color='#444', labelpad=4)
    ax.set_ylabel(yl, fontsize=9, color='#444', labelpad=4)
    ax.set_title(ti, fontsize=11, fontweight='bold', pad=8, color='#222')

ax_il.set_xlim(50, 155); ax_il.set_ylim(0, 12)
ax_aa.set_xlim(50, 155); ax_aa.set_ylim(0.0, 2.4)
ax_labor.set_xlim(50, 155); ax_labor.set_ylim(0, 20)

# ── Graph artists ─────────────────────────────────────────────────────────────
s0 = compute_islm({})
ln_IS,  = ax_il.plot(Y_range, rIS(s0['IS_int']), color=C_IS,  lw=2.2)
ln_LM,  = ax_il.plot(Y_range, rLM(s0['LM_int']), color=C_LM,  lw=2.2)
ln_FE   = ax_il.axvline(s0['Y_star'], color=C_FE,  lw=2.2)
ln_AD,  = ax_aa.plot(Y_range, pAD(s0['AD_int']), color=C_AD,  lw=2.2)
ln_LRAS = ax_aa.axvline(s0['Y_star'], color=C_LRAS, lw=2.2)
ln_SRAS,= ax_aa.plot([50,160], [P0]*2, color=C_SRAS, lw=1.8, ls='--')

# Faded default artists
ln_IS_def,  = ax_il.plot(Y_range, rIS(s0['IS_int']), color=C_IS,  lw=1.5, ls='--', alpha=0.3, visible=False)
ln_LM_def,  = ax_il.plot(Y_range, rLM(s0['LM_int']), color=C_LM,  lw=1.5, ls='--', alpha=0.3, visible=False)
ln_FE_def   = ax_il.axvline(s0['Y_star'], color=C_FE,  lw=1.5, ls='--', alpha=0.3, visible=False)
ln_AD_def,  = ax_aa.plot(Y_range, pAD(s0['AD_int']), color=C_AD,  lw=1.5, ls='--', alpha=0.3, visible=False)
ln_LRAS_def = ax_aa.axvline(s0['Y_star'], color=C_LRAS, lw=1.5, ls='--', alpha=0.3, visible=False)
ln_SRAS_def,= ax_aa.plot([50,160], [P0]*2, color=C_SRAS, lw=1.5, ls='--', alpha=0.3, visible=False)

default_artists_islm = [ln_IS_def, ln_LM_def, ln_FE_def, ln_AD_def, ln_LRAS_def, ln_SRAS_def]
s0_l = compute_labor({})
ln_ND_def, = ax_labor.plot(N_range, wND(s0_l['W_D_int']), color=C_IS, lw=1.5, ls='--', alpha=0.3, visible=False)
ln_NS_def, = ax_labor.plot(N_range, wNS(s0_l['W_S_int']), color=C_LM, lw=1.5, ls='--', alpha=0.3, visible=False)
default_artists_labor = [ln_ND_def, ln_NS_def]

ln_ND, = ax_labor.plot(N_range, wND(s0_l['W_D_int']), color=C_IS, lw=2.2)
ln_NS, = ax_labor.plot(N_range, wNS(s0_l['W_S_int']), color=C_LM, lw=2.2)

dot_l_star, = ax_labor.plot([s0_l['N_star']], [s0_l['W_star']], 'o', color=C_EQLR, ms=9, zorder=7)
gl_l_h, = ax_labor.plot([50, s0_l['N_star']], [s0_l['W_star']]*2, color='#888', lw=0.7, ls=':', alpha=0.8)
gl_l_v, = ax_labor.plot([s0_l['N_star']]*2, [0, s0_l['W_star']], color='#888', lw=0.7, ls=':', alpha=0.8)

dot_il_sr,= ax_il.plot([],[],'o',color=C_EQSR,ms=9,zorder=7)
dot_il_lr,= ax_il.plot([],[],'o',color=C_EQLR,ms=9,zorder=7)
dot_aa_sr,= ax_aa.plot([],[],'o',color=C_EQSR,ms=9,zorder=7)
dot_aa_lr,= ax_aa.plot([],[],'o',color=C_EQLR,ms=9,zorder=7)

gl_il_h, = ax_il.plot([],[],color='#888',lw=0.7,ls=':',alpha=0.8)
gl_il_v, = ax_il.plot([],[],color='#888',lw=0.7,ls=':',alpha=0.8)
gl_il_h2,= ax_il.plot([],[],color='#bbb',lw=0.7,ls=':',alpha=0.6)
gl_il_v2,= ax_il.plot([],[],color='#bbb',lw=0.7,ls=':',alpha=0.6)
gl_aa_h, = ax_aa.plot([],[],color='#888',lw=0.7,ls=':',alpha=0.8)
gl_aa_v, = ax_aa.plot([],[],color='#888',lw=0.7,ls=':',alpha=0.8)
path_il, = ax_il.plot([],[],color=C_PATH,lw=1.0,alpha=0.35,zorder=4)
path_aa, = ax_aa.plot([],[],color=C_PATH,lw=1.0,alpha=0.35,zorder=4)

kw = dict(fontweight='bold', va='center')
lbl = dict(
    IS  = ax_il.text(0,0,'IS',  color=C_IS,  fontsize=9, **kw),
    LM  = ax_il.text(0,0,'LM',  color=C_LM,  fontsize=9, **kw),
    FE  = ax_il.text(0,0,'FE',  color=C_FE,  fontsize=8, fontweight='bold', ha='center'),
    AD  = ax_aa.text(0,0,'AD',  color=C_AD,  fontsize=9, **kw),
    LRAS= ax_aa.text(0,0,'LRAS',color=C_LRAS,fontsize=8, fontweight='bold', ha='center'),
    SRAS= ax_aa.text(0,0,'SRAS',color=C_SRAS,fontsize=8, fontweight='bold'),
    ND  = ax_labor.text(0,0,'ND', color=C_IS, fontsize=9, **kw),
    NS  = ax_labor.text(0,0,'NS', color=C_LM, fontsize=9, **kw),
)

ax_il.legend(handles=[
    Line2D([0],[0],color=C_IS, lw=2,        label='IS curve'),
    Line2D([0],[0],color=C_LM, lw=2,        label='LM curve'),
    Line2D([0],[0],color=C_FE, lw=2,        label='FE line'),
    Line2D([0],[0],marker='o',color=C_EQLR,lw=0,ms=7,label='LR equilibrium'),
    Line2D([0],[0],marker='o',color=C_EQSR,lw=0,ms=7,label='SR equilibrium'),
],fontsize=7.5,loc='upper right',framealpha=0.88,edgecolor='#ccc')

ax_aa.legend(handles=[
    Line2D([0],[0],color=C_AD,  lw=2,        label='AD curve'),
    Line2D([0],[0],color=C_LRAS,lw=2,        label='LRAS'),
    Line2D([0],[0],color=C_SRAS,lw=2,ls='--',label='SRAS'),
    Line2D([0],[0],marker='o',color=C_EQLR,lw=0,ms=7,label='LR equilibrium'),
    Line2D([0],[0],marker='o',color=C_EQSR,lw=0,ms=7,label='SR equilibrium'),
],fontsize=7.5,loc='upper right',framealpha=0.88,edgecolor='#ccc')

ax_labor.legend(handles=[
    Line2D([0],[0],color=C_IS, lw=2, label='Labor Demand'),
    Line2D([0],[0],color=C_LM, lw=2, label='Labor Supply'),
    Line2D([0],[0],marker='o',color=C_EQLR,lw=0,ms=7,label='Equilibrium'),
],fontsize=7.5,loc='upper right',framealpha=0.88,edgecolor='#ccc')

# ── Blit support ──────────────────────────────────────────────────────────────
# Blitting redraws only the artists that change each animation frame instead of
# the entire canvas, which is dramatically faster on slow hardware.
_use_blit = getattr(fig.canvas, 'supports_blit', hasattr(fig.canvas, 'copy_from_bbox'))


# ── Sliders ───────────────────────────────────────────────────────────────────
# Left column  (IS, 6 sliders):  labels use 0..SL_X_IS, slider track SL_X_IS..+SL_W_IS
# Right column (LM 2 + FE 4):   labels use SL_X_IS+SL_W_IS..SL_X_RM, slider track SL_X_RM..+SL_W_RM
# Slider height=0.022, row spacing=0.030

SL_H    = 0.022
SL_DY   = 0.030
SL_W_IS = 0.24    # IS (left column) slider track width
SL_W_RM = 0.26    # LM/FE (right column) slider track width
SL_X_IS = 0.22    # IS left-column slider left edge  (labels occupy 0 → 0.22)
SL_X_RM = 0.70    # LM/FE right-column slider left edge (labels occupy 0.46 → 0.70)

# Positions: (sid, left, bottom)
IS_tops  = [0.270, 0.240, 0.210, 0.180, 0.150, 0.120]    # 6 IS sliders
LM_tops  = [0.270, 0.240]                                 # 2 LM sliders
FE_tops  = [0.200, 0.170, 0.140, 0.110]                   # 4 FE sliders (gap leaves room for label)

# Map sid → (left, bottom)
SL_POSITIONS = {}
is_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="IS"]
lm_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="LM"]
fe_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="FE"]
lab_ids = [s[0] for s in SL_DEFS_LABOR]
LB_tops = [0.270, 0.240, 0.210, 0.180, 0.150]


for sid, y in zip(is_ids, IS_tops):
    SL_POSITIONS[sid] = (SL_X_IS, y)
for sid, y in zip(lm_ids, LM_tops):
    SL_POSITIONS[sid] = (SL_X_RM, y)
for sid, y in zip(fe_ids, FE_tops):
    SL_POSITIONS[sid] = (SL_X_RM, y)
for sid, y in zip(lab_ids, LB_tops):
    SL_POSITIONS[sid] = (0.35, y)

sliders = {}
sl_vals = {sid: 0.0 for sid,*_ in SL_DEFS_ISLM + SL_DEFS_LABOR}

slider_axes_islm = []
slider_axes_labor = []

for sid, label, grp, color, sgn in SL_DEFS_ISLM + SL_DEFS_LABOR:
    left, bot = SL_POSITIONS[sid]
    sl_w = SL_W_IS if grp in ("IS", "ND", "NS") else SL_W_RM
    if grp in ('ND', 'NS'): sl_w = 0.30
    
    ax_s = fig.add_axes([left, bot, sl_w, SL_H], facecolor='#e8eef5')
    sl = Slider(ax_s, label, -30, 30, valinit=0, valstep=1,
                color=color, track_color='#ddd')
    sl.label.set_fontsize(8.2); sl.label.set_color('#333')
    sl.valtext.set_fontsize(8.2); sl.valtext.set_color('#222')
    sl.drawon = False
    sliders[sid] = sl
    
    if grp in ("IS", "LM", "FE"): slider_axes_islm.append(ax_s)
    else: slider_axes_labor.append(ax_s)

for ax in slider_axes_labor: ax.set_visible(False)

# Section headers above columns — centred over each slider track
txt_islm_1 = fig.text(SL_X_IS + SL_W_IS / 2, 0.300, "IS curve shifters",
         ha='center', fontsize=8.5, color=C_IS, fontstyle='italic', fontweight='bold')
txt_islm_2 = fig.text(SL_X_RM + SL_W_RM / 2, 0.300, "LM shifters",
         ha='center', fontsize=8.5, color=C_LM, fontstyle='italic', fontweight='bold')
txt_islm_3 = fig.text(SL_X_RM + SL_W_RM / 2, 0.228, "FE / LRAS shifters",
         ha='center', fontsize=8.5, color=C_FE, fontstyle='italic', fontweight='bold')

txt_labor_1 = fig.text(0.50, 0.300, "Labor Market shifters", ha='center', fontsize=8.5, color=C_IS, fontstyle='italic', fontweight='bold')
txt_labor_1.set_visible(False)

# ── Buttons ───────────────────────────────────────────────────────────────────
# Row 1 – preset scenarios (y=0.074)
PRESET_BTNS = [
    ("Reset",               [0.060, 0.074, 0.085, 0.028], '#e0e0e0'),
    ("Monetary expansion",  [0.153, 0.074, 0.145, 0.028], '#d0e4f5'),
    ("Adverse supply shock",[0.306, 0.074, 0.148, 0.028], '#fde0e0'),
    ("Increase in G",       [0.462, 0.074, 0.120, 0.028], '#dff0df'),
    ("Technology gain",     [0.590, 0.074, 0.120, 0.028], '#f5f0e0'),
    ("↑ Inflation exp.",    [0.718, 0.074, 0.120, 0.028], '#f0e0f5'),
]
# Row 2 – animation controls (y=0.036)
ANIM_BTNS = [
    ("Animate LR adjustment", [0.060, 0.036, 0.200, 0.030], '#fff3cd'),
    ("Stop / Restore",         [0.268, 0.036, 0.130, 0.030], '#f8d7da'),
]

btns = {}
for label, rect, col in PRESET_BTNS + ANIM_BTNS:
    ax_b = fig.add_axes(rect)
    b = Button(ax_b, label, color=col, hovercolor='#bbd8f0')
    b.label.set_fontsize(8.2)
    btns[label] = b

# Checkbox for faded base graphs
ax_cb = fig.add_axes([0.430, 0.036, 0.160, 0.030], frameon=False)
chk_base = CheckButtons(ax_cb, ['Show base graphs'], [False])
for txt in chk_base.labels:
    txt.set_fontsize(8.2)

def toggle_base(label):
    vis = chk_base.get_status()[0]
    for a in default_artists_islm + default_artists_labor:
        a.set_visible(vis)
    global _slider_bg
    _slider_bg = None
    fig.canvas.draw_idle()

chk_base.on_clicked(toggle_base)

def apply_switch_model(name):
    global CURRENT_MODEL, _slider_bg
    CURRENT_MODEL = name
    islm_vis = (name == 'islm')
    
    ax_il.set_visible(islm_vis)
    ax_aa.set_visible(islm_vis)
    ax_labor.set_visible(not islm_vis)
    
    for ax in slider_axes_islm: ax.set_visible(islm_vis)
    for ax in slider_axes_labor: ax.set_visible(not islm_vis)
    
    txt_islm_1.set_visible(islm_vis); txt_islm_2.set_visible(islm_vis); txt_islm_3.set_visible(islm_vis)
    txt_labor_1.set_visible(not islm_vis)
    
    for label, b in btns.items():
        if label not in ['Reset']:
            b.ax.set_visible(islm_vis)
    
    _slider_bg = None
    redraw()
    fig.canvas.draw_idle()

btn_tab_islm.on_clicked(lambda e: apply_switch_model('islm'))
btn_tab_labor.on_clicked(lambda e: apply_switch_model('labor'))


# ── Descriptions ──────────────────────────────────────────────────────────────
DESCS = {
    'baseline': "Baseline: general equilibrium — FE = IS = LM.  Orange dot = (Y*, r*, P*).",
    'mexp':  "↑M: LM shifts RIGHT → SR: r↓, Y↑ above Y*.  LR: P↑, LM returns, money neutral.",
    'supply':"↓A: FE/LRAS shift LEFT → lower Y*.  IS/LM unchanged.  LR: P↑, LM left, Y↓ r↑.",
    'gspend':"↑G: IS shifts RIGHT → SR: r↑, Y↑.  LR: P↑, LM shifts left, Y returns to Y*.",
    'tech':  "↑A: FE/LRAS shift RIGHT → higher Y*.  LR: P↓, LM right, Y rises to new Y*.",
    'piexp': "↑πe: LM shifts RIGHT → SR: r↓, Y↑ above Y*.  LR: P↑, LM returns left, Y back to Y*.",
}
current = ['baseline']

# ── Animation state ───────────────────────────────────────────────────────────
ANIM_FRAMES = 90
anim = dict(
    running=False, frame=0, timer=None,
    snap=None,                        # full state dict saved BEFORE animation starts
    IS_int=None, LM_int_start=None, LM_int_end=None,
    P_end=None, Y_star=None, r_lr=None, AD_int=None,
    _Y_il=None, _r_il=None, _Y_aa=None, _P_path=None,
    bg=None,                          # saved canvas background for blit rendering
)

# ── Drawing helpers ───────────────────────────────────────────────────────────
_ALL_ARTISTS_ISLM = [
    ln_IS, ln_LM, ln_FE, ln_AD, ln_LRAS, ln_SRAS,
    dot_il_sr, dot_il_lr, dot_aa_sr, dot_aa_lr,
    gl_il_h, gl_il_v, gl_il_h2, gl_il_v2,
    gl_aa_h, gl_aa_v,
    lbl['IS'], lbl['LM'], lbl['FE'], lbl['AD'], lbl['LRAS'], lbl['SRAS'],
    path_il, path_aa
]
_ALL_ARTISTS_LABOR = [
    ln_ND, ln_NS, dot_l_star, gl_l_h, gl_l_v, lbl['ND'], lbl['NS']
]
_ALL_ARTISTS = _ALL_ARTISTS_ISLM + _ALL_ARTISTS_LABOR

_slider_bg = None
_slider_bgs = {}

def get_slider_bg():
    global _slider_bg
    if _slider_bg is None and _use_blit:
        for a in _ALL_ARTISTS:
            a.set_animated(True)
        for sl in sliders.values():
            sl.poly.set_animated(True)
            sl.valtext.set_animated(True)
            if hasattr(sl, '_handle') and sl._handle is not None:
                sl._handle.set_animated(True)

        fig.canvas.draw()
        
        _slider_bg = [
            fig.canvas.copy_from_bbox(ax_il.bbox),
            fig.canvas.copy_from_bbox(ax_aa.bbox),
            fig.canvas.copy_from_bbox(ax_labor.bbox),
        ]
        
        _slider_bgs.clear()
        for sid, sl in sliders.items():
            _slider_bgs[sid] = fig.canvas.copy_from_bbox(sl.ax.bbox)
            
        for a in _ALL_ARTISTS:
            a.set_animated(False)
        for sl in sliders.values():
            sl.poly.set_animated(False)
            sl.valtext.set_animated(False)
            if hasattr(sl, '_handle') and sl._handle is not None:
                sl._handle.set_animated(False)
                
        # Crucial step: redraw full figure so other sliders don't vanish!
        fig.canvas.draw()
        
    return _slider_bg

def _invalidate_bg(*args):
    global _slider_bg
    _slider_bg = None

fig.canvas.mpl_connect('resize_event', _invalidate_bg)

def _update_labels_labor(W_D_int, W_S_int):
    N_lbl = 152
    lbl['ND'].set_position((N_lbl, max(0.4, min(19.5, W_D_int - slope_ND*(N_lbl-N0) - 0.5))))
    lbl['NS'].set_position((N_lbl, max(0.4, min(19.5, W_S_int + slope_NS*(N_lbl-N0) + 0.5))))

def _update_labels(IS_int, LM_int, Y_star, P_sras, AD_int):
    Y_lbl = 152
    lbl['IS'].set_position((Y_lbl, max(0.4, min(11.5, IS_int  - slope_IS*(Y_lbl-Y0) - 0.5))))
    lbl['LM'].set_position((Y_lbl, max(0.4, min(11.5, LM_int  + slope_LM*(Y_lbl-Y0) + 0.5))))
    lbl['FE'].set_position((Y_star+1, 11.2))
    lbl['AD'].set_position((Y_lbl, max(0.06, AD_int - slope_AD*(Y_lbl-Y0) - 0.07)))
    lbl['LRAS'].set_position((Y_star+1, 2.28))
    lbl['SRAS'].set_position((148, P_sras + 0.04))

def _draw_state(s, desc=""):
    if CURRENT_MODEL == 'islm':
        sr_differs = abs(s['Y_sr'] - s['Y_star']) > 1.5
        ln_IS.set_ydata(rIS(s['IS_int']))
        ln_LM.set_ydata(rLM(s['LM_int']))
        ln_FE.set_xdata([s['Y_star']]*2)
        ln_AD.set_ydata(pAD(s['AD_int']))
        ln_LRAS.set_xdata([s['Y_star']]*2)
        ln_SRAS.set_ydata([P0]*2)
        path_il.set_data([],[]); path_aa.set_data([],[])

        if sr_differs:
            dot_il_sr.set_data([s['Y_sr']],   [s['r_sr']])
            dot_il_lr.set_data([s['Y_star']], [s['r_lr']])
            gl_il_h.set_data([50,s['Y_sr']],    [s['r_sr']]*2)
            gl_il_v.set_data([s['Y_sr']]*2,     [0,s['r_sr']])
            gl_il_h2.set_data([50,s['Y_star']], [s['r_lr']]*2)
            gl_il_v2.set_data([s['Y_star']]*2,  [0,s['r_lr']])
            dot_aa_sr.set_data([s['Y_sr']],   [P0])
            dot_aa_lr.set_data([s['Y_star']], [s['P_lr']])
            gl_aa_h.set_data([50,s['Y_star']], [s['P_lr']]*2)
            gl_aa_v.set_data([s['Y_star']]*2,  [0,s['P_lr']])
        else:
            dot_il_sr.set_data([],[]); dot_aa_sr.set_data([],[])
            dot_il_lr.set_data([s['Y_sr']],   [s['r_sr']])
            dot_aa_lr.set_data([s['Y_star']], [s['P_lr']])
            gl_il_h.set_data([50,s['Y_sr']],   [s['r_sr']]*2)
            gl_il_v.set_data([s['Y_sr']]*2,    [0,s['r_sr']])
            gl_il_h2.set_data([],[]); gl_il_v2.set_data([],[])
            gl_aa_h.set_data([50,s['Y_star']], [s['P_lr']]*2)
            gl_aa_v.set_data([s['Y_star']]*2,  [0,s['P_lr']])

        _update_labels(s['IS_int'], s['LM_int'], s['Y_star'], P0, s['AD_int'])
    else:
        ln_ND.set_ydata(wND(s['W_D_int']))
        ln_NS.set_ydata(wNS(s['W_S_int']))
        dot_l_star.set_data([s['N_star']], [s['W_star']])
        gl_l_h.set_data([50, s['N_star']], [s['W_star']]*2)
        gl_l_v.set_data([s['N_star']]*2, [0, s['W_star']])
        _update_labels_labor(s['W_D_int'], s['W_S_int'])

    if not anim.get('running') and _use_blit:
        bg = get_slider_bg()
        if bg:
            if CURRENT_MODEL == 'islm':
                fig.canvas.restore_region(bg[0])
                fig.canvas.restore_region(bg[1])
            else:
                fig.canvas.restore_region(bg[2])
                
            for a in _ALL_ARTISTS:
                if a.get_visible() and a.axes.get_visible():
                    a.axes.draw_artist(a)
                    
            if CURRENT_MODEL == 'islm':
                fig.canvas.blit(ax_il.bbox)
                fig.canvas.blit(ax_aa.bbox)
            else:
                fig.canvas.blit(ax_labor.bbox)
            return

    fig.canvas.draw_idle()

_suppress_cb = [False]   # True during batch slider updates (preset apply)

# Artists that change on every animation frame — used for blit during animation.
# These are marked set_animated(True) only while animation is running, so they
# are excluded from the background capture and drawn per-frame via blit.
# Everything else (IS, FE, AD, LRAS, paths, LR dots) is static during animation
# and is naturally included in the background by fig.canvas.draw().
_BLIT_ARTISTS = [
    ln_LM, ln_SRAS,
    lbl['LM'], lbl['SRAS'],
    dot_il_sr, dot_aa_sr,
    gl_il_h, gl_il_v,
]

def redraw(_=None):
    if anim['running']:
        return
    if CURRENT_MODEL == 'islm':
        _draw_state(compute_islm(sl_vals), DESCS.get(current[0], "Sliders adjusted manually."))
    else:
        _draw_state(compute_labor(sl_vals), "Labor market adjusted.")

# ── Slider callbacks ──────────────────────────────────────────────────────────
def _make_cb(sid):
    def _cb(val):
        sl_vals[sid] = float(val)
        if _suppress_cb[0]:
            return                   # skip during batch preset update
        if anim['running']:
            _stop_and_restore()
        current[0] = 'manual'
        
        if _use_blit:
            get_slider_bg()
            if sid in _slider_bgs:
                sl = sliders[sid]
                fig.canvas.restore_region(_slider_bgs[sid])
                sl.ax.draw_artist(sl.poly)
                sl.ax.draw_artist(sl.valtext)
                if hasattr(sl, '_handle') and sl._handle is not None:
                    sl.ax.draw_artist(sl._handle)
                fig.canvas.blit(sl.ax.bbox)
                
        redraw()
    return _cb

for sid, *_ in SL_DEFS_ISLM + SL_DEFS_LABOR:
    sliders[sid].on_changed(_make_cb(sid))

# ── Presets ───────────────────────────────────────────────────────────────────
def _zero():
    return {sid: 0.0 for sid,*_ in SL_DEFS_ISLM + SL_DEFS_LABOR}

PRESETS = {
    'baseline': _zero(),
    'mexp':     {**_zero(), 'M': 25},
    'supply':   {**_zero(), 'A': -25},
    'gspend':   {**_zero(), 'G': 25},
    'tech':     {**_zero(), 'A': 25},
    'piexp':    {**_zero(), 'Pe': 20},
}

def apply_preset(key, _=None):
    if anim['running']:
        _stop_and_restore()
    current[0] = key
    p = PRESETS[key]
    _suppress_cb[0] = True          # block per-slider callbacks during batch update
    try:
        for sid, *_ in SL_DEFS_ISLM + SL_DEFS_LABOR:
            v = p.get(sid, 0.0)
            sl_vals[sid] = v
            sliders[sid].set_val(v)
    finally:
        _suppress_cb[0] = False
    redraw()                        # single redraw after all sliders are set
    fig.canvas.draw_idle()          # update slider graphics completely after preset

btns['Reset'].on_clicked(lambda e: apply_preset('baseline', e))
btns['Monetary expansion'].on_clicked(lambda e: apply_preset('mexp', e))
btns['Adverse supply shock'].on_clicked(lambda e: apply_preset('supply', e))
btns['Increase in G'].on_clicked(lambda e: apply_preset('gspend', e))
btns['Technology gain'].on_clicked(lambda e: apply_preset('tech', e))
btns['↑ Inflation exp.'].on_clicked(lambda e: apply_preset('piexp', e))

# ── Animation ─────────────────────────────────────────────────────────────────
def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3-2*t)

def start_animation(event):
    if anim['running']:
        return
    s = compute_islm(sl_vals)
    if abs(s['Y_sr'] - s['Y_star']) < 1.5:
        return

    # Save a deep copy of the state BEFORE animation begins
    anim['snap'] = dict(s)

    # Precompute smooth paths
    t_arr    = np.linspace(0, 1, 200)
    t_smooth = t_arr**2 * (3 - 2*t_arr)
    LM_path  = s['LM_int']  + t_smooth * (s['LM_int_lr'] - s['LM_int'])
    P_path   = P0            + t_smooth * (s['P_lr']      - P0)
    Y_il     = Y0 + (s['IS_int'] - LM_path) / (slope_IS + slope_LM)
    r_il     = s['IS_int'] - slope_IS * (Y_il - Y0)
    Y_aa     = Y0 + (s['AD_int'] - P_path) / slope_AD

    anim.update(
        running=True, frame=0,
        IS_int=s['IS_int'],
        LM_int_start=s['LM_int'], LM_int_end=s['LM_int_lr'],
        P_end=s['P_lr'], Y_star=s['Y_star'], r_lr=s['r_lr'], AD_int=s['AD_int'],
        _Y_il=Y_il, _r_il=r_il, _Y_aa=Y_aa, _P_path=P_path,
    )

    # Show full faint path trail immediately
    path_il.set_data(Y_il, r_il)
    path_aa.set_data(Y_aa, P_path)

    # Show LR target dot immediately
    dot_il_lr.set_data([s['Y_star']], [s['r_lr']])
    dot_aa_lr.set_data([s['Y_star']], [s['P_lr']])
    gl_il_h2.set_data([50, s['Y_star']], [s['r_lr']]*2)
    gl_il_v2.set_data([s['Y_star']]*2,   [0, s['r_lr']])
    gl_aa_h.set_data([50, s['Y_star']], [s['P_lr']]*2)
    gl_aa_v.set_data([s['Y_star']]*2,   [0, s['P_lr']])

    btns['Animate LR adjustment'].label.set_text('Animating...')

    if _use_blit:
        for a in _BLIT_ARTISTS:
            a.set_animated(True)
        fig.canvas.draw()                  # full draw to capture static background
        anim['bg'] = fig.canvas.copy_from_bbox(fig.bbox)
    else:
        anim['bg'] = None
        fig.canvas.draw_idle()

    timer = fig.canvas.new_timer(interval=40)
    timer.add_callback(_anim_step)
    anim['timer'] = timer
    timer.start()


def _anim_step():
    if not anim['running']:
        return
    f = anim['frame']
    if f >= ANIM_FRAMES:
        _finish_animation()
        return

    t      = _smoothstep(f / ANIM_FRAMES)
    LM_t   = anim['LM_int_start'] + t * (anim['LM_int_end'] - anim['LM_int_start'])
    P_t    = P0                    + t * (anim['P_end']      - P0)
    IS_int = anim['IS_int']
    Y_il   = Y0 + (IS_int - LM_t) / (slope_IS + slope_LM)
    r_il   = IS_int - slope_IS * (Y_il - Y0)
    Y_aa   = Y0 + (anim['AD_int'] - P_t) / slope_AD

    ln_LM.set_ydata(rLM(LM_t))
    ln_SRAS.set_ydata([P_t]*2)
    Y_lbl = 152
    lbl['LM'].set_position((Y_lbl, max(0.4, min(11.5, LM_t+slope_LM*(Y_lbl-Y0)+0.5))))
    lbl['SRAS'].set_position((148, P_t+0.04))
    dot_il_sr.set_data([Y_il], [r_il])
    gl_il_h.set_data([50,Y_il], [r_il]*2); gl_il_v.set_data([Y_il]*2, [0,r_il])
    dot_aa_sr.set_data([Y_aa], [P_t])

    anim['frame'] += 1
    if _use_blit and anim['bg'] is not None:
        fig.canvas.restore_region(anim['bg'])
        for a in _BLIT_ARTISTS:
            if getattr(a, 'axes', None) is not None:
                a.axes.draw_artist(a)
            else:
                fig.draw_artist(a)
        fig.canvas.blit(fig.bbox)
    else:
        fig.canvas.draw_idle()


def _finish_animation():
    """Called when animation reaches frame ANIM_FRAMES — snap to exact LR state."""
    if anim['timer']:
        anim['timer'].stop(); anim['timer'] = None
    anim['running'] = False
    anim['bg'] = None
    btns['Animate LR adjustment'].label.set_text('Animate LR adjustment')

    Y_star = anim['Y_star']; r_lr = anim['r_lr']; P_lr = anim['P_end']
    ln_LM.set_ydata(rLM(anim['LM_int_end']))
    ln_SRAS.set_ydata([P_lr]*2)
    dot_il_sr.set_data([],[]); dot_aa_sr.set_data([],[])
    dot_il_lr.set_data([Y_star], [r_lr])
    dot_aa_lr.set_data([Y_star], [P_lr])
    gl_il_h.set_data([50,Y_star], [r_lr]*2);  gl_il_v.set_data([Y_star]*2, [0,r_lr])
    gl_il_h2.set_data([],[]); gl_il_v2.set_data([],[])
    gl_aa_h.set_data([50,Y_star], [P_lr]*2);  gl_aa_v.set_data([Y_star]*2, [0,P_lr])
    _update_labels(anim['IS_int'], anim['LM_int_end'], Y_star, P_lr, anim['AD_int'])
    if _use_blit:
        for a in _BLIT_ARTISTS:
            a.set_animated(False)
    fig.canvas.draw_idle()


def _stop_and_restore(event=None):
    """Stop animation and restore the graph to the pre-animation state."""
    if anim['timer']:
        anim['timer'].stop(); anim['timer'] = None
    anim['running'] = False
    anim['bg'] = None
    if _use_blit:
        for a in _BLIT_ARTISTS:
            a.set_animated(False)
    btns['Animate LR adjustment'].label.set_text('Animate LR adjustment')

    snap = anim.get('snap')
    if snap is not None:
        # Restore the exact state that was saved before animation began
        _draw_state(snap, DESCS.get(current[0], "Sliders adjusted manually."))
    else:
        redraw()


btns['Animate LR adjustment'].on_clicked(start_animation)
btns['Stop / Restore'].on_clicked(_stop_and_restore)

# ── Launch ────────────────────────────────────────────────────────────────────
redraw()
plt.show()
