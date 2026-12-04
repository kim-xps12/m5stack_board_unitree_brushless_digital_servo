"""Per-part corrections of this board for tools/jlcpcb_export.py (the JLCPCB order files and the CPL check).

The rotations and origins were found by fitting each JLCPCB (EasyEDA) land pattern to the KiCad pads by pin function
(diode cathode, IC pin 1, connector body); see docs/design.md §5. Find them again when a part number or a footprint
changes. Parts not listed (0402/0603/0805 resistors and capacitors, J2, F1, C7) need no correction.
"""

# LCSC part -> (rotation to add [deg, CCW], JLCPCB origin in KiCad footprint coordinates [mm])
CORRECTION = {
    'C7502691': (0, (0, 0)),       # RB751V-40 (hongjiacheng) SOD-323; pin 1 = cathode on the left, as in KiCad
    'C7835': (180, (0, 0)),        # SN74LVC1G14DBVR   SOT-23-5
    'C7834': (180, (0, 0)),        # SN74LVC1G126DBVR  SOT-23-5
    'C23654': (270, (0, 0)),       # SN74LVC1G125DBVR  SOT-23-5, drawn pin 1 bottom-left
    'C5446': (180, (0, 0)),        # XC6206P332MR-G    SOT-23
    'C131339': (180, (2.0, 0)),    # JST B3B-PH-K-S: pin 1 on the other side, origin at the body centre
    'C428721': (0, (2.5, 0)),      # Amass XT30UPB-M (pin 1 = -)
    'C5383002': (270, (0, 0)),     # LMR51420YDDCR     SOT-23-6, drawn pin 1 bottom-left
    'C407920': (0, (0, 0)),        # AW32901FCR        FCQFN-12, pin A1 top left, as in KiCad
    'C22452': (0, (0, 0)),         # SS54 (MDD) SMA: cathode on the left, as in KiCad (JLCPCB numbers it pin 2)
    'C408410': (180, (0, 0)),      # Sunlord MWSA0503S-4R7MT: pad 1 on the other side (no polarity)
}

# BOM comment instead of the value, where the value names something JLCPCB does not supply
COMMENT = {
    'C19727305': 'XF-508P-B-B fuse holder (fuse not included)',   # F1: the value is the user's fuse
}

# CPL check: KiCad pad -> land pattern pad, where the land pattern numbers the pads otherwise
PADMAP = {
    'C22452': {'1': '2', '2': '1'},   # SS54: KiCad pad 1 = cathode, JLCPCB pin 2 = cathode
}

# CPL check: compare each pad with the nearest land pad of any number
NEAREST = {
    'C19727305',   # F1: the KiCad footprint numbers both tails of a clip alike (1, 1, 2, 2)
}

# CPL check limits other than 0.4 mm
LIMIT = {
    # SS54: JLCPCB's pads sit 0.5 mm further out than the maker's suggested layout that the board follows; turned
    # round, they would move by about 4 mm (docs/design.md §5)
    'C22452': 0.6,
}
