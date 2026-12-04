"""Pin specification of this board for pincheck.py (the harness skill pcb-circuit-design, scripts/).

Written from the datasheets and docs/design.md §1-2, not from the schematic. When a part, a pin assignment or a net is
changed on purpose, change this file from the datasheet first, then the schematic. Moved here unchanged from the
board's own pincheck.py on 2026-12-04, when the checks moved to the harness.
"""
NC = None   # a pin that must stay unconnected

# ref: (LCSC, {pin: (net, schematic pin function or '' when the symbol does not name it)})
PORT = {'1': ('GND', 'Pin_1'), '2': ('/BAT', 'Pin_2'), '3': ('/signal', 'Pin_3')}   # servo header: 1 GND, 2 VCC, 3 SIGNAL
SPEC = {
    # connectors
    'J1': ('C428721', {'1': ('GND', 'Pin_1'), '2': ('/BAT_IN', 'Pin_2')}),                   # XT30UPB-M: 1 = -, 2 = +
    'J2': ('C7429580', {'1': ('GND', 'Pin_1'), '2': ('+5V', 'Pin_2'),                        # Grove: black, red,
                        '3': ('/TX', 'Pin_3'), '4': ('/RX', 'Pin_4')}),                      # yellow = host TX, white = host RX
    'J3': ('C131339', PORT), 'J4': ('C131339', PORT), 'J5': ('C131339', PORT),
    'J6': ('C131339', PORT), 'J7': ('C131339', PORT),
    # ICs (TI DBV / Torex MR pinouts)
    'U1': ('C7835', {'1': (NC, 'NC'), '2': ('/RC', ''), '3': ('GND', 'GND'),                 # 74LVC1G14: 1 NC, 2 A, 4 Y
                     '4': ('/TXEN', ''), '5': ('+3.3V', 'VCC')}),
    'U2': ('C5446', {'1': ('GND', 'GND'), '2': ('+3.3V', 'VO'), '3': ('+5V', 'VI')}),        # XC6206P332MR: 1 VSS, 2 VOUT, 3 VIN
    'U3': ('C7834', {'1': ('/TXEN', ''), '2': ('/TX', ''), '3': ('GND', 'GND'),              # 74LVC1G126: 1 OE, 2 A, 4 Y
                     '4': ('/BUS', ''), '5': ('+3.3V', 'VCC')}),
    'U4': ('C23654', {'1': ('/TXEN', ''), '2': ('/BUS', ''), '3': ('GND', 'GND'),            # 74LVC1G125: 1 /OE, 2 A, 4 Y
                      '4': ('/RX', ''), '5': ('+3.3V', 'VCC')}),
    # host 5 V: BAT -> U5 (buck, TI DBV) -> L1 -> D2 -> U6 (OVP switch, Awinic FCQFN-12) -> +5V
    'U5': ('C5383002', {'1': ('GND', 'GND'), '2': ('/SW', 'SW'), '3': ('/BAT', 'VIN'),        # LMR51420: 1 GND, 2 SW,
                        '4': ('/FB', 'FB'), '5': ('/BAT', 'EN'), '6': ('/CB', 'CB')}),         # 3 VIN, 4 FB, 5 EN, 6 CB
    'U6': ('C407920', {'C2': ('/OVP_IN', 'IN'), 'C3': ('/OVP_IN', 'IN'), 'B3': ('/OVP_IN', 'IN'),   # AW32901
                       'A2': ('+5V', 'OUT'), 'A3': ('+5V', 'OUT'), 'B2': ('+5V', 'OUT'),
                       'A4': ('GND', 'GND'), 'B4': ('GND', 'GND'), 'C4': ('GND', 'GND'),
                       'A1': ('GND', '~{EN}'), 'C1': ('GND', 'OVLO'), 'B1': (NC, '~{ACOK}')}),   # EN low = on; OVLO
                                                                                                  # at GND: 5.95 V
    # fuse: J1 + -> F1 -> BAT (holder XFCN XF-508P-B-B; the fuse itself is user supplied)
    'F1': ('C19727305', {'1': ('/BAT_IN', ''), '2': ('/BAT', '')}),
    # polarised parts
    'D1': ('C7502691', {'1': ('/TX', 'K'), '2': ('/RC', 'A')}),                              # cathode on TX: TX low pulls RC low
    'C7': ('C3445238', {'1': ('/BAT', ''), '2': ('GND', '')}),                               # pin 1 = +
    'D2': ('C22452', {'1': ('/OVP_IN', 'K'), '2': ('/VBUCK', 'A')}),                         # anode on the buck output:
                                                                                             # +5V cannot feed U5 / BAT
    # passives (either way round)
    'R1': ('C23231', {'1': ('/TX', ''), '2': ('/RC', '')}),
    'R2': ('C23182', {'1': ('/BUS', ''), '2': ('/signal', '')}),
    'R3': ('C25804', {'1': ('+3.3V', ''), '2': ('/BUS', '')}),
    'R4': ('C23179', {'1': ('+3.3V', ''), '2': ('GND', '')}),
    'C1': ('C14663', {'1': ('+3.3V', ''), '2': ('GND', '')}),
    'C4': ('C14663', {'1': ('+3.3V', ''), '2': ('GND', '')}),
    'C5': ('C14663', {'1': ('+3.3V', ''), '2': ('GND', '')}),
    'C2': ('C15849', {'1': ('+5V', ''), '2': ('GND', '')}),
    'C3': ('C15849', {'1': ('+3.3V', ''), '2': ('GND', '')}),
    'C6': ('C14858', {'1': ('/RC', ''), '2': ('GND', '')}),
    'L1': ('C408410', {'1': ('/SW', ''), '2': ('/VBUCK', '')}),
    'R5': ('C31850', {'1': ('/VBUCK', ''), '2': ('/FB', '')}),                                # 22k / 3k: 5.0 V
    'R6': ('C4211', {'1': ('/FB', ''), '2': ('GND', '')}),
    'C8': ('C440198', {'1': ('/BAT', ''), '2': ('GND', '')}),
    'C9': ('C440198', {'1': ('/VBUCK', ''), '2': ('GND', '')}),
    'C10': ('C440198', {'1': ('/VBUCK', ''), '2': ('GND', '')}),
    'C11': ('C1525', {'1': ('/CB', ''), '2': ('/SW', '')}),
    'C12': ('C307331', {'1': ('/OVP_IN', ''), '2': ('GND', '')}),
    'C13': ('C52923', {'1': ('+5V', ''), '2': ('GND', '')}),
    'TP1': ('', {'1': ('/TXEN', '1')}),
}
SWAPPABLE = {'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'L1',                       # non-polarised: pin order does not matter
             'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13'}
# silkscreen labels on the board: (text, ref, pin it must sit next to). J2 names the board's own pins, as the
# M5Stack units do (Unit GPS: yellow UART_RX, white UART_TX): Rx (pin 3, yellow) receives the host TX
LABELS = [('Rx', 'J2', '3'), ('Tx', 'J2', '4'), ('V', 'J2', '2'), ('G', 'J2', '1'),
          ('Sig', 'J3', '3'), ('BAT', 'J3', '2'), ('GND', 'J3', '1')]
# silkscreen labels drawn in a footprint: (ref, text, pin it must sit next to)
FP_LABELS = [('J1', '+', '2'), ('J1', '-', '1')]   # XT30UPB-M: 1 = -, 2 = +
# footprints that are only on the board
SKIP = ('MH',)
