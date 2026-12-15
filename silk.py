"""Silkscreen: reference+value at the body centre, connector labels, module outlines, title."""
import pcbnew
from netlist import PARTS
mm = pcbnew.FromMM

SHORT = {'MCP4922-E/P': 'MCP4922', 'ESP32-D1-MINI': '', 'ADS1115-M': '', 'G5V-2 12V': 'G5V-2',
         'TSR1-2450': 'TSR1-2450', 'P6SMB24CA': 'TVS', 'BC337-40': 'BC337', 'X1 pedal': '', 'X2 12V': ''}

def text(b, s, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS, bold=False, just=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetLayer(layer); t.SetTextAngleDegrees(rot)
    if just < 0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just > 0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    b.Add(t); return t

def rect(b, x0, y0, x1, y1, w=0.15, layer=pcbnew.F_SilkS):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for a, c in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
        s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)

def apply(b):
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        fp.Value().SetVisible(False)
        r = fp.Reference()
        if ref.startswith('H'):
            r.SetVisible(False); continue
        val = PARTS.get(ref, (None, ''))[1]
        val = SHORT.get(val, val)
        lab = ref if ref.startswith('C') else (f'{ref} {val}' if val else ref)
        # body centre: bounding box of the fab layer
        bb = fp.GetBoundingBox(False, False)
        cx, cy = pcbnew.ToMM(bb.Centre().x), pcbnew.ToMM(bb.Centre().y)
        rot = fp.GetOrientationDegrees()
        size = 0.8
        if ref.startswith('R'):
            # resistor: body centre is between the two pads
            ps = [p.GetPosition() for p in fp.Pads()]
            cx = pcbnew.ToMM(ps[0].x + ps[1].x) / 2; cy = pcbnew.ToMM(ps[0].y + ps[1].y) / 2
            size = 0.8
        if ref.startswith('C'):
            ps = [p.GetPosition() for p in fp.Pads()]
            cx = pcbnew.ToMM(ps[0].x + ps[1].x) / 2; cy = pcbnew.ToMM(ps[0].y + ps[1].y) / 2
            if abs(rot) in (0, 180): cy -= 1.8
            else: cx -= 2.0
            size = 0.8
        if ref in ('U1', 'U5', 'J1', 'J2', 'K1', 'PS1', 'D4', 'Q1', 'D3'):
            r.SetVisible(False); continue
        r.SetText(lab)
        r.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        r.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); r.SetTextThickness(mm(size * 0.15))
        r.SetTextAngleDegrees(90 if (ref == 'U4' or abs(rot) not in (0, 180)) else 0)
        if ref in ('U2', 'U3') or (ref.startswith('C') and abs(rot) not in (0, 180)): r.SetTextAngleDegrees(-90 if abs(fp.GetOrientationDegrees())==90 else 0)
        r.SetLayer(pcbnew.F_SilkS)

def extras(b):
    # connector pinouts
    text(b, 'X1 PEDÁL (E5)', 77.8, 39.4, 0.8, bold=True, just=-1)
    for i, s in enumerate(['1 VPA be', '2 VPA2 be', '3 VPA ki', '4 VPA2 ki', '5 VC', '6 E2']):
        text(b, s, 78.6, 41.0 + i * 1.35, 0.8, just=-1)  # overridden below if it collides
    text(b, 'X2 12V', 1.0, 21.6, 0.9, bold=True, just=-1)
    for i, s in enumerate(['1 +B (E2-16)', '2 GND (E1)', '3 ST1- (E3-12)', '4 STP (E3-6)', '5 CCS (E3-22)', '6 SPD (E3-28)']):
        text(b, s, 13.8, 30.4 + i * 1.3, 0.8, just=-1)
    # modules
    text(b, 'K1 G5V-2', 72.6, 46.0, 0.9, rot=90, bold=True)
    text(b, 'PS1 TSR1-2450', 17.0, 8.4, 0.8)
    text(b, 'Q1 BC337', 81.5, 30.0, 0.8)
    text(b, 'D3 1N4148', 73.2, 30.4, 0.8)
    text(b, 'D4 TVS', 31.8, 6.0, 0.8, rot=90)
    # ADS1115 module body
    rect(b, 64.2, 1.4, 81.6, 28.6)
    text(b, 'U5 ADS1115 modul', 72.5, 13.0, 1.0, bold=True)
    text(b, '1. láb (fent) = VDD', 72.5, 15.2, 0.8)
    # ESP32
    text(b, 'U1 ESP32 D1 mini', 47.0, 40.0, 1.2, bold=True)
    text(b, 'csak a 2x10 belső sor', 47.0, 42.0, 0.8)
    text(b, 'ANTENNA', 47.0, 29.4, 1.0)
    # title
    text(b, 'IS200 tempomat v1.0', 14.0, 61.6, 1.0, bold=True)
    text(b, '2026-12', 26.0, 61.6, 0.8)
