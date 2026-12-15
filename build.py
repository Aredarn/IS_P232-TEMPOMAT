import os, sys, pcbnew
from netlist import PARTS, FP
mm = pcbnew.FromMM
W, H = 100.0, 64.0
LIB = '/usr/share/kicad/footprints/'

# (x, y, rot) of footprint origin
PL = {
 # left side: X2, power, LM393, steering-column switch
 'J2': (8.92, 36.0, 90),
 'D1': (9.0, 3.5, 0),
 'D4': (29.0, 6.0, 90),
 'PS1':(11.5, 13.0, 0),
 'D2': (12.0, 18.5, 0),
 'R17':(17.0, 23.0, 0), 'R18':(17.0, 27.0, 0), 'C7':(24.5, 31.0, 0),
 'C3': (24.0, 40.5, 0),
 'U4': (22.5, 44.0, 0),
 'R11':(8.5, 42.0, 0), 'R12':(8.5, 45.0, 0), 'R13':(8.5, 48.0, 0), 'R14':(8.5, 51.0, 0),
 'R15':(8.5, 54.0, 0), 'R16':(8.5, 57.0, 0),
 # middle: ESP32, DAC + HCT above it
 'U1': (47.0, 45.7, 0),
 'U2': (34.0, 10.6, 90),
 'U3': (34.0, 21.6, 90),
 'C1': (53.0, 7.0, 90),
 'C2': (53.0, 18.0, 90),
 # top right: ADS1115 module + dividers
 'U5': (80.0, 3.5, 0),
 'R5': (83.5, 8.5, 0), 'R6': (83.5, 11.5, 0), 'R7': (83.5, 14.5, 0), 'R8': (83.5, 17.5, 0),
 'R9': (83.5, 20.5, 0), 'R10':(83.5, 23.5, 0),
 'C4': (84.0, 27.0, 0), 'C5': (88.6, 27.0, 0), 'C6': (93.2, 27.0, 0),
 # bottom right: X1, relay, driver, output resistors
 'J1': (91.08, 40.0, 270),
 'K1': (68.0, 36.5, 0),
 'D3': (68.0, 32.5, 0),
 'Q1': (79.0, 32.5, 0),
 'R3': (67.0, 57.5, 0), 'R4': (67.0, 60.5, 0),
 'R1': (80.5, 54.5, 0), 'R2': (80.5, 57.5, 0),
}
MH = [(3.5, 33.0), (96.5, 60.5), (3.5, 64-3.5+100), (96.5, 31.5)]  # last two adjusted later

def load(fpkey):
    lib, name = FP[fpkey].split(':')
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib.pretty') if lib == 'lib' else LIB + lib + '.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    assert fp, FP[fpkey]
    return fp

def build(out='tempomat.kicad_pcb'):
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetTrackWidth(mm(0.4)); nc.SetClearance(mm(0.25))
    nc.SetViaDiameter(mm(0.8)); nc.SetViaDrill(mm(0.4))
    ds.m_TrackMinWidth = mm(0.2); ds.m_MinClearance = mm(0.2)
    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
        return nets[n]
    for ref, (fpk, val, pads, *_) in PARTS.items():
        fp = load(fpk)
        fp.SetReference(ref); fp.SetValue(val)
        x, y, r = PL[ref]
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(r)
        for p in fp.Pads():
            n = p.GetNumber()
            if n.isdigit() and int(n) in pads:
                p.SetNet(net(pads[int(n)]))
        b.Add(fp)
    for i, (x, y) in enumerate(MHOLES):
        fp = load('MH'); fp.SetReference(f'H{i+1}'); fp.SetValue('M3')
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); b.Add(fp)
    # outline
    pts = [(0,0),(W,0),(W,H),(0,H),(0,0)]
    for a, c in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)
    pcbnew.SaveBoard(out, b)
    return b

MHOLES = [(3.5, 3.5), (96.5, 3.5), (96.5, 60.5), (3.5, 60.5)]
if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'tempomat.kicad_pcb')
    print('ok')
