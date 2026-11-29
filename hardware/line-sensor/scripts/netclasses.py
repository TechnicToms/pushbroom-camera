# Net classes and JLCPCB 4-layer rules into the project file.
import json, sys
P = sys.argv[1]
d = json.load(open(P))
base = d['net_settings']['classes'][0]
def nc(name, track, clr, via=0.6, drill=0.3, prio=10):
    c = dict(base); c.update(name=name, track_width=track, clearance=clr, via_diameter=via, via_drill=drill, priority=prio)
    return c
d['net_settings']['classes'] = [
    nc('Default', 0.2, 0.15, prio=2147483647),
    nc('SENSE', 0.15, 0.2, prio=1),      # sense nodes: short, thin, wide clearance against leakage
    nc('PIX', 0.15, 0.15, prio=2),       # follower outputs to the mux
    nc('ANALOG', 0.2, 0.15, prio=3),      # mux outputs, ribbon channels, ADC input, reference
    nc('POWER', 0.4, 0.15, 0.8, 0.4, prio=4),
    nc('GND', 0.4, 0.15, 0.6, 0.3, prio=5),
]
d['net_settings']['netclass_patterns'] = [
    {'netclass': 'SENSE', 'pattern': 'Net-(D???-K)'},
    {'netclass': 'PIX', 'pattern': '/Focal plane board/CH?/PIX*'},
    {'netclass': 'ANALOG', 'pattern': '/Focal plane board/MUX_OUT*'},
    {'netclass': 'ANALOG', 'pattern': '/Focal plane board/CH?'},
    {'netclass': 'ANALOG', 'pattern': '/Controller board/CH?_IN'},
    {'netclass': 'ANALOG', 'pattern': '/Controller board/ADC/*'},
    {'netclass': 'ANALOG', 'pattern': '/Focal plane board/VRST'},
    {'netclass': 'POWER', 'pattern': '5V_PIX'}, {'netclass': 'POWER', 'pattern': '5V_A'},
    {'netclass': 'POWER', 'pattern': '10V5_SW'}, {'netclass': 'POWER', 'pattern': 'VDD_SW'},
    {'netclass': 'POWER', 'pattern': 'C_3V3*'}, {'netclass': 'POWER', 'pattern': 'C_5V*'},
    {'netclass': 'POWER', 'pattern': 'C_10V5'}, {'netclass': 'POWER', 'pattern': '*12V_F'},
    {'netclass': 'POWER', 'pattern': '/Controller board/MCU/C_VBUS'}, {'netclass': 'POWER', 'pattern': '/Controller board/MCU/DVDD_1V1'},
    {'netclass': 'GND', 'pattern': 'GND'}, {'netclass': 'GND', 'pattern': 'C_GND'},
]
r = d['board']['design_settings']['rules']
r.update(min_clearance=0.1, min_track_width=0.1, min_via_diameter=0.45, min_through_hole_diameter=0.2,
         min_via_annular_width=0.1, min_copper_edge_clearance=0.3, min_hole_clearance=0.15, min_hole_to_hole=0.2)
json.dump(d, open(P, 'w'), indent=2)
print('net classes', [c['name'] for c in d['net_settings']['classes']])
