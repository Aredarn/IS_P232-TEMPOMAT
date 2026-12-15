"""Átlátható render: F.Cu piros, B.Cu kék, padok, vinek, alkatrész-körvonalak, referenciák."""
import sys, pcbnew, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
mm = pcbnew.ToMM
f = sys.argv[1]; out = sys.argv[2]
b = pcbnew.LoadBoard(f)
bb = b.GetBoardEdgesBoundingBox()
W, H = mm(bb.GetWidth()), mm(bb.GetHeight())
fig, ax = plt.subplots(figsize=(W / 6.0, H / 6.0), dpi=110)
ax.add_patch(Rectangle((0, 0), W, H, fc='#0f3d1f', ec='#cccc00', lw=1.2))
for z in b.Zones():
    if z.GetIsRuleArea():
        o = z.Outline().Outline(0)
        pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
        ax.add_patch(Polygon(pts, fc='none', ec='#ffaa00', lw=0.8, ls='--'))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition(); ax.add_patch(Circle((mm(p.x), mm(p.y)), mm(t.GetWidth()) / 2, fc='#dddddd', ec='k', lw=0.3, zorder=6))
        ax.add_patch(Circle((mm(p.x), mm(p.y)), 0.2, fc='k', zorder=7))
        continue
    s, e = t.GetStart(), t.GetEnd()
    col = '#e0302a' if t.GetLayer() == pcbnew.F_Cu else '#3b7cf0'
    z = 4 if t.GetLayer() == pcbnew.F_Cu else 3
    ax.plot([mm(s.x), mm(e.x)], [mm(s.y), mm(e.y)], color=col, lw=mm(t.GetWidth()) * 72 / 6.0 * 0.95 * 6.0 / 6.0 * (110 / 72) * 0 + mm(t.GetWidth()) * 12.2, solid_capstyle='round', zorder=z, alpha=0.9)
for fp in b.GetFootprints():
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        o = cy.Outline(0)
        pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
        ax.add_patch(Polygon(pts, fc='none', ec='#9aa', lw=0.5, zorder=2))
    for p in fp.Pads():
        pos = p.GetPosition(); x, y = mm(pos.x), mm(pos.y)
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            ax.add_patch(Circle((x, y), mm(p.GetDrillSize().x) / 2, fc='k', ec='#888', lw=0.5, zorder=5)); continue
        poly = p.GetEffectivePolygon().Outline(0)
        pts = [(mm(poly.CPoint(i).x), mm(poly.CPoint(i).y)) for i in range(poly.PointCount())]
        ax.add_patch(Polygon(pts, fc='#d4af37', ec='none', zorder=5))
        if p.GetDrillSize().x > 0:
            ax.add_patch(Circle((x, y), mm(p.GetDrillSize().x) / 2, fc='k', zorder=6))
    pos = fp.GetPosition()
    bbx = fp.GetBoundingBox(False, False)
    ax.text(mm(bbx.Centre().x), mm(bbx.Centre().y), fp.GetReference(), color='white', fontsize=7,
            ha='center', va='center', zorder=9, weight='bold',
            bbox=dict(fc='black', alpha=0.45, lw=0, pad=0.5))
ax.set_xlim(-1, W + 1); ax.set_ylim(H + 1, -1); ax.set_aspect('equal'); ax.axis('off')
plt.tight_layout(pad=0.1); plt.savefig(out, facecolor='#222')
