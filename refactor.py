with open('islm_adas.py', 'r', encoding='utf-8') as f:
    code = f.read()

code = code.replace(
'''# ── Parameters ────────────────────────────────────────────────────────────────
Y0       = 100.0
r0       = 5.0
P0       = 1.0          # sticky price level (SRAS always here in static view)
slope_IS = 0.08
slope_LM = 0.08
slope_AD = 0.012
Y_range  = np.array([50.0, 155.0])     # 2 pts — all curves are straight lines
_dY      = Y_range - Y0               # precomputed constant for curve functions

# ── Slider layout: (id, label, group, color, sign: +1 right, -1 left) ────────
SL_DEFS = [''',

'''# ── Parameters ────────────────────────────────────────────────────────────────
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
SL_DEFS_ISLM = [''')

code = code.replace(
'''    ("Tl",  "Labour taxes  Tl  [↑ = FE left]", "FE", C_FE, -1),
]

# ── Model ─────────────────────────────────────────────────────────────────────
def compute(vals):''',

'''    ("Tl",  "Labour taxes  Tl  [↑ = FE left]", "FE", C_FE, -1),
]

SL_DEFS_LABOR = [
    ("A_lab", "Productivity A", "ND", C_IS, +1),
    ("K_lab", "Capital stock K", "ND", C_IS, +1),
    ("Wealth", "Wealth (shifts NS left)", "NS", C_LM, -1),
    ("Taxes", "Taxes (shifts NS left)", "NS", C_LM, -1),
    ("Pop", "Working Age Pop", "NS", C_LM, +1),
]

# ── Model ─────────────────────────────────────────────────────────────────────
def compute_islm(vals):''')

code = code.replace(
'''    return dict(
        Y_sr=Y_sr,     r_sr=r_sr,
        Y_star=Y_star, r_lr=r_lr,
        P_lr=P_lr,
        IS_int=IS_int, LM_int=LM_int, LM_int_lr=LM_int_lr,
        AD_int=AD_int,
    )''',

'''    return dict(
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
    return dict(W_D_int=W_D_int, W_S_int=W_S_int, N_star=N_star, W_star=W_star)''')

code = code.replace('''def rIS(i): return i - slope_IS * _dY
def rLM(i): return i + slope_LM * _dY
def pAD(i): return i - slope_AD * _dY

# ── Figure ────────────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(13, 9.2), facecolor=BG)
fig.canvas.manager.set_window_title("IS-LM / AD-AS Interactive Model")

# Graphs occupy upper portion
gs = gridspec.GridSpec(1, 2,
    left=0.06, right=0.97, top=0.93, bottom=0.395, wspace=0.30)
ax_il = fig.add_subplot(gs[0])   # IS-LM
ax_aa = fig.add_subplot(gs[1])   # AD-AS''',

'''def rIS(i): return i - slope_IS * _dY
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
ax_labor.set_visible(False)''')

code = code.replace('''for ax, xl, yl, ti in [
    (ax_il, "Output  Y", "Real interest rate  r  (%)", "IS-LM Model"),
    (ax_aa, "Output  Y", "Price level  P",              "AD-AS Model"),
]:''',
'''for ax, xl, yl, ti in [
    (ax_il, "Output  Y", "Real interest rate  r  (%)", "IS-LM Model"),
    (ax_aa, "Output  Y", "Price level  P",              "AD-AS Model"),
    (ax_labor, "Employment  N", "Real Wage  w",         "Labor Market"),
]:''')

code = code.replace('''ax_il.set_xlim(50, 155); ax_il.set_ylim(0, 12)
ax_aa.set_xlim(50, 155); ax_aa.set_ylim(0.0, 2.4)''',
'''ax_il.set_xlim(50, 155); ax_il.set_ylim(0, 12)
ax_aa.set_xlim(50, 155); ax_aa.set_ylim(0.0, 2.4)
ax_labor.set_xlim(50, 155); ax_labor.set_ylim(0, 20)''')


code = code.replace('''# ── Graph artists ─────────────────────────────────────────────────────────────
s0 = compute({})''',
'''# ── Graph artists ─────────────────────────────────────────────────────────────
s0 = compute_islm({})''')


code = code.replace('''default_artists = [ln_IS_def, ln_LM_def, ln_FE_def, ln_AD_def, ln_LRAS_def, ln_SRAS_def]''',
'''default_artists_islm = [ln_IS_def, ln_LM_def, ln_FE_def, ln_AD_def, ln_LRAS_def, ln_SRAS_def]
s0_l = compute_labor({})
ln_ND_def, = ax_labor.plot(N_range, wND(s0_l['W_D_int']), color=C_IS, lw=1.5, ls='--', alpha=0.3, visible=False)
ln_NS_def, = ax_labor.plot(N_range, wNS(s0_l['W_S_int']), color=C_LM, lw=1.5, ls='--', alpha=0.3, visible=False)
default_artists_labor = [ln_ND_def, ln_NS_def]

ln_ND, = ax_labor.plot(N_range, wND(s0_l['W_D_int']), color=C_IS, lw=2.2)
ln_NS, = ax_labor.plot(N_range, wNS(s0_l['W_S_int']), color=C_LM, lw=2.2)

dot_l_star, = ax_labor.plot([s0_l['N_star']], [s0_l['W_star']], 'o', color=C_EQLR, ms=9, zorder=7)
gl_l_h, = ax_labor.plot([50, s0_l['N_star']], [s0_l['W_star']]*2, color='#888', lw=0.7, ls=':', alpha=0.8)
gl_l_v, = ax_labor.plot([s0_l['N_star']]*2, [0, s0_l['W_star']], color='#888', lw=0.7, ls=':', alpha=0.8)

lbl['ND'] = ax_labor.text(0,0,'ND', color=C_IS, fontsize=9, fontweight='bold', va='center')
lbl['NS'] = ax_labor.text(0,0,'NS', color=C_LM, fontsize=9, fontweight='bold', va='center')
''')

code = code.replace('''ax_aa.legend(handles=[
    Line2D([0],[0],color=C_AD,  lw=2,        label='AD curve'),
    Line2D([0],[0],color=C_LRAS,lw=2,        label='LRAS'),
    Line2D([0],[0],color=C_SRAS,lw=2,ls='--',label='SRAS'),
    Line2D([0],[0],marker='o',color=C_EQLR,lw=0,ms=7,label='LR equilibrium'),
    Line2D([0],[0],marker='o',color=C_EQSR,lw=0,ms=7,label='SR equilibrium'),
],fontsize=7.5,loc='upper right',framealpha=0.88,edgecolor='#ccc')''',
'''ax_aa.legend(handles=[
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
],fontsize=7.5,loc='upper right',framealpha=0.88,edgecolor='#ccc')''')


code = code.replace('''# Map sid → (left, bottom)
SL_POSITIONS = {}
is_ids  = [s for s,*_ in SL_DEFS if _[1]=="IS"]
lm_ids  = [s for s,*_ in SL_DEFS if _[1]=="LM"]
fe_ids  = [s for s,*_ in SL_DEFS if _[1]=="FE"]''',
'''# Map sid → (left, bottom)
SL_POSITIONS = {}
is_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="IS"]
lm_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="LM"]
fe_ids  = [s for s,*_ in SL_DEFS_ISLM if _[1]=="FE"]
lab_ids = [s[0] for s in SL_DEFS_LABOR]
LB_tops = [0.270, 0.240, 0.210, 0.180, 0.150]
''')

code = code.replace('''for sid, y in zip(fe_ids, FE_tops):
    SL_POSITIONS[sid] = (SL_X_RM, y)''',
'''for sid, y in zip(fe_ids, FE_tops):
    SL_POSITIONS[sid] = (SL_X_RM, y)
for sid, y in zip(lab_ids, LB_tops):
    SL_POSITIONS[sid] = (0.35, y)''')

code = code.replace('''sliders = {}
sl_vals = {sid: 0.0 for sid,*_ in SL_DEFS}

for sid, label, grp, color, sgn in SL_DEFS:
    left, bot = SL_POSITIONS[sid]
    sl_w = SL_W_IS if grp == "IS" else SL_W_RM
    ax_s = fig.add_axes([left, bot, sl_w, SL_H], facecolor='#e8eef5')
    sl = Slider(ax_s, label, -30, 30, valinit=0, valstep=1,
                color=color, track_color='#ddd')
    sl.label.set_fontsize(8.2); sl.label.set_color('#333')
    sl.valtext.set_fontsize(8.2); sl.valtext.set_color('#222')
    sl.drawon = False
    sliders[sid] = sl

# Section headers above columns — centred over each slider track
fig.text(SL_X_IS + SL_W_IS / 2, 0.300, "IS curve shifters",
         ha='center', fontsize=8.5, color=C_IS, fontstyle='italic', fontweight='bold')
fig.text(SL_X_RM + SL_W_RM / 2, 0.300, "LM shifters",
         ha='center', fontsize=8.5, color=C_LM, fontstyle='italic', fontweight='bold')
# FE sub-header in gap between LM and FE sliders on right column
fig.text(SL_X_RM + SL_W_RM / 2, 0.228, "FE / LRAS shifters",
         ha='center', fontsize=8.5, color=C_FE, fontstyle='italic', fontweight='bold')''',

'''sliders = {}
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
txt_labor_1.set_visible(False)''')

code = code.replace('''def toggle_base(label):
    vis = chk_base.get_status()[0]
    for a in default_artists:
        a.set_visible(vis)
    global _slider_bg
    _slider_bg = None
    fig.canvas.draw_idle()''',
'''def toggle_base(label):
    vis = chk_base.get_status()[0]
    for a in default_artists_islm + default_artists_labor:
        a.set_visible(vis)
    global _slider_bg
    _slider_bg = None
    fig.canvas.draw_idle()''')

code = code.replace('''chk_base.on_clicked(toggle_base)''',
'''chk_base.on_clicked(toggle_base)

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
btn_tab_labor.on_clicked(lambda e: apply_switch_model('labor'))''')

code = code.replace('''_ALL_ARTISTS = [
    ln_IS, ln_LM, ln_FE, ln_AD, ln_LRAS, ln_SRAS,
    dot_il_sr, dot_il_lr, dot_aa_sr, dot_aa_lr,
    gl_il_h, gl_il_v, gl_il_h2, gl_il_v2,
    gl_aa_h, gl_aa_v,
    lbl['IS'], lbl['LM'], lbl['FE'], lbl['AD'], lbl['LRAS'], lbl['SRAS'],
    path_il, path_aa
]''',
'''_ALL_ARTISTS_ISLM = [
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
_ALL_ARTISTS = _ALL_ARTISTS_ISLM + _ALL_ARTISTS_LABOR''')

# In get_slider_bg handling canvas copy:
code = code.replace('''        _slider_bg = [
            fig.canvas.copy_from_bbox(ax_il.bbox),
            fig.canvas.copy_from_bbox(ax_aa.bbox)
        ]''',
'''        _slider_bg = [
            fig.canvas.copy_from_bbox(ax_il.bbox),
            fig.canvas.copy_from_bbox(ax_aa.bbox),
            fig.canvas.copy_from_bbox(ax_labor.bbox),
        ]''')

code = code.replace('''def _update_labels(IS_int, LM_int, Y_star, P_sras, AD_int):''',
'''def _update_labels_labor(W_D_int, W_S_int):
    N_lbl = 152
    lbl['ND'].set_position((N_lbl, max(0.4, min(19.5, W_D_int - slope_ND*(N_lbl-N0) - 0.5))))
    lbl['NS'].set_position((N_lbl, max(0.4, min(19.5, W_S_int + slope_NS*(N_lbl-N0) + 0.5))))

def _update_labels(IS_int, LM_int, Y_star, P_sras, AD_int):''')

code = code.replace('''def _draw_state(s, desc=""):
    """Restore all graph artists to the state described by dict s."""
    sr_differs = abs(s['Y_sr'] - s['Y_star']) > 1.5

    ln_IS.set_ydata(rIS(s['IS_int']))
    ln_LM.set_ydata(rLM(s['LM_int']))
    ln_FE.set_xdata([s['Y_star']]*2)
    ln_AD.set_ydata(pAD(s['AD_int']))
    ln_LRAS.set_xdata([s['Y_star']]*2)
    ln_SRAS.set_ydata([P0]*2)          # SRAS always at sticky price P0 in static view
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

    if not anim.get('running') and _use_blit:
        bg = get_slider_bg()
        if bg:
            fig.canvas.restore_region(bg[0])
            fig.canvas.restore_region(bg[1])
            for a in _ALL_ARTISTS:
                if a.get_visible():
                    a.axes.draw_artist(a)
            fig.canvas.blit(ax_il.bbox)
            fig.canvas.blit(ax_aa.bbox)
            return''',
'''def _draw_state(s, desc=""):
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
            return''')

code = code.replace('''def redraw(_=None):
    """Recompute and redraw immediately; draw_idle coalesces with any queued redraws."""
    if anim['running']:
        return
    _draw_state(compute(sl_vals), DESCS.get(current[0], "Sliders adjusted manually."))''',
'''def redraw(_=None):
    if anim['running']:
        return
    if CURRENT_MODEL == 'islm':
        _draw_state(compute_islm(sl_vals), DESCS.get(current[0], "Sliders adjusted manually."))
    else:
        _draw_state(compute_labor(sl_vals), "Labor market adjusted.")''')

code = code.replace('''def _zero():
    return {sid: 0.0 for sid,*_ in SL_DEFS}''',
'''def _zero():
    return {sid: 0.0 for sid,*_ in SL_DEFS_ISLM + SL_DEFS_LABOR}''')

code = code.replace('''        for sid, *_ in SL_DEFS:
            v = p.get(sid, 0.0)''',
'''        for sid, *_ in SL_DEFS_ISLM + SL_DEFS_LABOR:
            v = p.get(sid, 0.0)''')

code = code.replace('''    s = compute(sl_vals)''',
'''    s = compute_islm(sl_vals)''')

with open('islm_adas.py', 'w', encoding='utf-8') as f:
    f.write(code)

