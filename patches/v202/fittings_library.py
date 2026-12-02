# SPDX-License-Identifier: GPL-3.0-or-later
"""Source-cited nominal fitting dimensions (ASME B16.9 fittings, ASME B16.5 Class 150 flanges).

Data only: nominal millimetre dimensions transcribed from the published sources listed per
table below. No standard text, drawings or CAD assets copied. These are dimensional values,
not a rating, material, tolerance or design-approval library. Every value below was checked
against the cited fetched sources on 2026-11-26; fields where the fetched sources disagreed
are marked in FIELD_NOTES and use the stated convention.
"""

NPS_RANGE = ['1', '1 1/4', '1 1/2', '2', '2 1/2', '3', '3 1/2', '4', '5', '6', '8', '10', '12', '14', '16', '18', '20', '24']
# v132: NPS 14, 16, 18, 20 and 24 added (NPS 22 has no value in all sources, so it is not offered). Each added value read from two independently fetched sources on 2026-11-28 and agrees.
# v129: NPS 10 and 12 added. Each added value was read from two independently fetched sources on 2026-11-28 and agrees (notes inline).
# v122: NPS 5, 6 and 8 added. Each added value was read from two independently fetched sources on 2026-11-28 and agrees (notes inline).

# --- ASME B16.9 long-radius 90-degree elbow, center-to-end A (mm) ---
# Sources (fetched 2026-11-26, values identical in both for NPS 1..4):
#  S1 https://reynoldsbauhm.co.uk/pipe-elbow-dimensions (states transcription from ASME B16.9-2018 Table 6.1-1)
#  S2 https://teshigroup.com/dimensional-standards/asme-b16-9-elbow-dimensions/
ELBOW_90_LR_A = {'1': 38, '1 1/4': 48, '1 1/2': 57, '2': 76, '2 1/2': 95, '3': 114, '3 1/2': 133, '4': 152,
                '5': 190, '6': 229, '8': 305, '10': 381, '12': 457, '14': 533, '16': 610, '18': 686, '20': 762, '24': 914}  # NPS 10/12 (v129): reynoldsbauhm.co.uk + teshigroup.com agree; NPS 5/6/8: reynoldsbauhm.co.uk + teshigroup.com (and htsteelpipe.com, leraccordement.com) agree
ELBOW_90_LR_SOURCES = ['https://reynoldsbauhm.co.uk/pipe-elbow-dimensions',
                       'https://teshigroup.com/dimensional-standards/asme-b16-9-elbow-dimensions/']
ELBOW_90_LR_REVISION = 'ASME B16.9-2018 Table 6.1-1 (as stated by source S1)'

# --- ASME B16.9 long-radius 45-degree elbow, center-to-end B (mm); same two sources, identical values ---
ELBOW_45_LR_B = {'1': 22, '1 1/4': 25, '1 1/2': 29, '2': 35, '2 1/2': 44, '3': 51, '3 1/2': 57, '4': 64,
                '5': 79, '6': 95, '8': 127, '10': 159, '12': 190, '14': 222, '16': 254, '18': 286, '20': 318, '24': 381}  # NPS 10/12 (v129): reynoldsbauhm.co.uk + teshigroup.com agree; NPS 5/6/8: reynoldsbauhm.co.uk + teshigroup.com agree
ELBOW_45_LR_SOURCES = ELBOW_90_LR_SOURCES
ELBOW_45_LR_REVISION = ELBOW_90_LR_REVISION

# --- ASME B16.9 short-radius 90-degree elbow, center-to-end A (mm); same two sources, identical values ---
ELBOW_90_SR_A = {'1': 25, '1 1/4': 32, '1 1/2': 38, '2': 51, '2 1/2': 64, '3': 76, '3 1/2': 89, '4': 102,
                '5': 127, '6': 152, '8': 203, '10': 254, '12': 305, '14': 356, '16': 406, '18': 457, '20': 508, '24': 610}  # NPS 10/12 (v129): reynoldsbauhm.co.uk + teshigroup.com agree; NPS 5/6/8: reynoldsbauhm.co.uk + teshigroup.com agree
ELBOW_90_SR_SOURCES = ELBOW_90_LR_SOURCES
ELBOW_90_SR_REVISION = 'ASME B16.9-2018 Table 6.1-4 (as stated by source S1)'

# --- ASME B16.9 equal straight tee, center-to-end C (run) and M (outlet) (mm) ---
# Sources (fetched 2026-11-26, values identical in both for NPS 1..4):
#  S1 https://www.wermac.org/fittings/dim_tees_eq.html
#  S2 https://www.piping-world.com/dimensions-of-equal-straight-tees (page marked Last Updated 31 May 2023)
TEE_EQ_CM = {'1': (38, 38), '1 1/4': (48, 48), '1 1/2': (57, 57), '2': (64, 64),
             '2 1/2': (76, 76), '3': (86, 86), '3 1/2': (95, 95), '4': (105, 105),
             '5': (124, 124), '6': (143, 143), '8': (178, 178), '10': (216, 216), '12': (254, 254), '14': (279, 279), '16': (305, 305), '18': (343, 343), '20': (381, 381), '24': (432, 432)}  # NPS 10/12 (v129): wermac.org + piping-world.com agree; NPS 5/6/8: wermac.org + piping-world.com agree
TEE_EQ_SOURCES = ['https://www.wermac.org/fittings/dim_tees_eq.html',
                  'https://www.piping-world.com/dimensions-of-equal-straight-tees']
TEE_EQ_REVISION = 'ASME B16.9 equal tee dimensions as published by both sources'

# --- ASME B16.9 concentric/eccentric reducer, end-to-end length H (mm) ---
# Sources (fetched 2026-11-26, values identical in both for all in-range pairs):
#  S1 https://www.wermac.org/fittings/dim_reducers.html
#  S2 https://www.lfpiping.com/wp-content/uploads/2023/08/Dimensions-of-concentric-eccentric-reducers-ASME-B16.9.pdf
REDUCER_H = {('1 1/4', '1'): 51, ('1 1/2', '1'): 64, ('1 1/2', '1 1/4'): 64,
             ('2', '1'): 76, ('2', '1 1/4'): 76, ('2', '1 1/2'): 76,
             ('2 1/2', '1'): 89, ('2 1/2', '1 1/4'): 89, ('2 1/2', '1 1/2'): 89, ('2 1/2', '2'): 89,
             ('3', '1 1/4'): 89, ('3', '1 1/2'): 89, ('3', '2'): 89, ('3', '2 1/2'): 89,
             ('3 1/2', '1 1/4'): 102, ('3 1/2', '1 1/2'): 102, ('3 1/2', '2'): 102, ('3 1/2', '2 1/2'): 102, ('3 1/2', '3'): 102,
             ('4', '1 1/2'): 102, ('4', '2'): 102, ('4', '2 1/2'): 102, ('4', '3'): 102, ('4', '3 1/2'): 102,
             ('5', '4'): 127, ('5', '3 1/2'): 127, ('5', '3'): 127, ('5', '2 1/2'): 127, ('5', '2'): 127,
             ('6', '5'): 140, ('6', '4'): 140, ('6', '3 1/2'): 140, ('6', '3'): 140, ('6', '2 1/2'): 140,
             ('8', '6'): 152, ('8', '5'): 152, ('8', '4'): 152, ('8', '3 1/2'): 152,
             ('10', '8'): 178, ('10', '6'): 178, ('10', '5'): 178, ('10', '4'): 178,
             ('12', '10'): 203, ('12', '8'): 203, ('12', '6'): 203, ('12', '5'): 203,
             ('14', '12'): 330, ('14', '10'): 330, ('14', '8'): 330, ('14', '6'): 330,
             ('16', '14'): 356, ('16', '12'): 356, ('16', '10'): 356, ('16', '8'): 356,
             ('18', '16'): 381, ('18', '14'): 381, ('18', '12'): 381, ('18', '10'): 381,
             ('20', '18'): 508, ('20', '16'): 508, ('20', '14'): 508, ('20', '12'): 508,
             ('24', '20'): 508, ('24', '18'): 508, ('24', '16'): 508}  # v129 NPS 10/12 pairs: only pairs printed by both wermac.org and lfpiping.com (10x8/6/5/4 = 178, 12x10/8/6/5 = 203); NPS 5/6/8 pairs: only pairs printed by both wermac.org and lfpiping.com
REDUCER_SOURCES = ['https://www.wermac.org/fittings/dim_reducers.html',
                   'https://www.lfpiping.com/wp-content/uploads/2023/08/Dimensions-of-concentric-eccentric-reducers-ASME-B16.9.pdf']
REDUCER_REVISION = 'ASME B16.9 reducer dimensions as published by both sources'

# --- ASME B16.5 Class 150 weld-neck flange connection dimensions (mm) ---
# Sources (fetched 2026-11-26):
#  S1 https://reynoldsbauhm.co.uk/pipe-flange-dimensions (exact-mm table; thickness INCLUDES the 1.6 mm raised face)
#  S2 https://rajendradatacenter.com/flanges/class-150/ (thickness EXCLUDES the 1.6 mm raised face, stated convention)
#  S3 https://www.zickwolff.de/wissen/en/flanges/dimensions-asme/ (connection dimensions: OD, bolt circle, holes, stud, RF)
# S1 and S2 thickness values agree after applying the stated 1.6 mm raised-face convention.
# FIELD_NOTES:
#  bolt_circle_mm: S1 gives 79.4 for NPS 1; S2/S3 print 79.2 (3.12 in rounded). 3-1/8 in = 79.375 mm; S1's 79.4 recorded.
#  hole_dia_mm: S1 15.9 / S2-equivalent 15.88 vs S3 15.7 for 1/2-in bolts; 15.9 (5/8 in) recorded.
#  thickness_min_mm: MINIMUM flange thickness WITHOUT raised face (B16.5 convention as stated by S2).
#  rf_height_mm: 1.6 (0.06 in) per S3 for Class 150-600.
FLANGE_CL150 = {
    '1':     {'od': 108.0, 'bolt_circle': 79.4,  'holes': 4, 'hole_dia': 15.9, 'bolt_in': '1/2', 'rf_dia': 50.8,  'thickness_min': 12.7},
    '1 1/4': {'od': 117.5, 'bolt_circle': 88.9,  'holes': 4, 'hole_dia': 15.9, 'bolt_in': '1/2', 'rf_dia': 63.5,  'thickness_min': 14.2},
    '1 1/2': {'od': 127.0, 'bolt_circle': 98.6,  'holes': 4, 'hole_dia': 15.9, 'bolt_in': '1/2', 'rf_dia': 73.0,  'thickness_min': 15.9},
    '2':     {'od': 152.4, 'bolt_circle': 120.7, 'holes': 4, 'hole_dia': 19.1, 'bolt_in': '5/8', 'rf_dia': 92.1,  'thickness_min': 17.5},
    '2 1/2': {'od': 177.8, 'bolt_circle': 139.7, 'holes': 4, 'hole_dia': 19.1, 'bolt_in': '5/8', 'rf_dia': 104.8, 'thickness_min': 20.6},
    '3':     {'od': 190.5, 'bolt_circle': 152.4, 'holes': 4, 'hole_dia': 19.1, 'bolt_in': '5/8', 'rf_dia': 127.0, 'thickness_min': 22.4},
    '3 1/2': {'od': 215.9, 'bolt_circle': 177.8, 'holes': 8, 'hole_dia': 19.1, 'bolt_in': '5/8', 'rf_dia': 139.7, 'thickness_min': 22.3},
    '4':     {'od': 228.6, 'bolt_circle': 190.5, 'holes': 8, 'hole_dia': 19.1, 'bolt_in': '5/8', 'rf_dia': 157.2, 'thickness_min': 22.4},
    # NPS 5/6/8 (v122). OD, bolt circle, hole count and bolt size agree in S1/S2/S3. hole_dia 22.2 (7/8 in, S1) vs 22.4 in S3 (S3 also 22.4 for 3/4 in: same inch-based rule as above, 22.2 recorded).
    # rf_dia: S1 185.7/215.9/269.9; S3 185.7/215.9/269.7 for NPS 8 (S1 recorded). thickness_min: S2 value (no raised face); S1 less 1.6 mm RF gives 22.3/23.8/26.8, within 0.1 mm.
    '5':     {'od': 254.0, 'bolt_circle': 215.9, 'holes': 8, 'hole_dia': 22.2, 'bolt_in': '3/4', 'rf_dia': 185.7, 'thickness_min': 22.4},
    '6':     {'od': 279.4, 'bolt_circle': 241.3, 'holes': 8, 'hole_dia': 22.2, 'bolt_in': '3/4', 'rf_dia': 215.9, 'thickness_min': 23.9},
    '8':     {'od': 342.9, 'bolt_circle': 298.5, 'holes': 8, 'hole_dia': 22.2, 'bolt_in': '3/4', 'rf_dia': 269.9, 'thickness_min': 26.9},
    # NPS 10/12 (v129): OD 406.4/482.6 (S1 reynoldsbauhm and S3 zickwolff; RIC prints 406/483, teshigroup prints 405/485 and is not used), bolt circle 362.0/431.8 and 12 holes of 25.4 mm (7/8 in) in S1, S2, S3.
    # rf_dia 323.9/381.0 (S1, S3; teshigroup 323.8). thickness_min = S1 thickness less the 1.6 mm raised face (30.2-1.6 = 28.6, 31.8-1.6 = 30.2), matching teshigroup 28.6/30.2; RIC prints 28.4 (1.12 in) for NPS 10.
    '10':    {'od': 406.4, 'bolt_circle': 362.0, 'holes': 12, 'hole_dia': 25.4, 'bolt_in': '7/8', 'rf_dia': 323.9, 'thickness_min': 28.6},
    '12':    {'od': 482.6, 'bolt_circle': 431.8, 'holes': 12, 'hole_dia': 25.4, 'bolt_in': '7/8', 'rf_dia': 381.0, 'thickness_min': 30.2},
    # NPS 14..24 (v132): OD, bolt circle, holes, RF from reynoldsbauhm (S1) and zickwolff (S3); teshigroup agrees on thickness and (within 0.1 to 0.2 mm) on the rest.
    # hole_dia follows the inch rule (1 in bolt -> 28.6, 1 1/8 -> 31.8, 1 1/4 -> 35.1); S3 prints 28.4 for the 1 in bolt. thickness_min = S1 thickness less the 1.6 mm raised face (35.0-1.6 = 33.4 and so on), teshigroup agrees; NPS 24: S1-1.6 = 46.2, teshigroup 46.1.
    '14':    {'od': 533.4, 'bolt_circle': 476.3, 'holes': 12, 'hole_dia': 28.6, 'bolt_in': '1', 'rf_dia': 412.8, 'thickness_min': 33.4},
    '16':    {'od': 596.9, 'bolt_circle': 539.8, 'holes': 16, 'hole_dia': 28.6, 'bolt_in': '1', 'rf_dia': 469.9, 'thickness_min': 35.0},
    '18':    {'od': 635.0, 'bolt_circle': 577.9, 'holes': 16, 'hole_dia': 31.8, 'bolt_in': '1 1/8', 'rf_dia': 533.4, 'thickness_min': 38.1},
    '20':    {'od': 698.5, 'bolt_circle': 635.0, 'holes': 20, 'hole_dia': 31.8, 'bolt_in': '1 1/8', 'rf_dia': 584.2, 'thickness_min': 41.3},
    '24':    {'od': 812.8, 'bolt_circle': 749.3, 'holes': 20, 'hole_dia': 35.1, 'bolt_in': '1 1/4', 'rf_dia': 692.2, 'thickness_min': 46.2},
}
FLANGE_RF_HEIGHT = 1.6
FLANGE_SOURCES = ['https://reynoldsbauhm.co.uk/pipe-flange-dimensions',
                  'https://rajendradatacenter.com/flanges/class-150/',
                  'https://www.zickwolff.de/wissen/en/flanges/dimensions-asme/']
FLANGE_REVISION = 'ASME B16.5 Class 150 as published by the cited sources'

SCOPE_TEXT = ('Nominal fitting/flange dimensions only, from the recorded published sources. '
              'No material, pressure rating, tolerance, wall schedule, approval or design compliance inherited. '
              'A human piping engineer must sign off any real use.')


def record(obj, fitting_type, preset, sources, revision):
    for key in ('FittingPreset', 'FittingType', 'DimensionSource', 'DimensionRevision', 'DimensionScope'):
        if not hasattr(obj, key):
            obj.addProperty('App::PropertyString', key, 'Dimensional provenance')
    obj.FittingType = fitting_type
    obj.FittingPreset = preset
    obj.DimensionSource = ' | '.join(sources)
    obj.DimensionRevision = revision
    obj.DimensionScope = SCOPE_TEXT
    for key in ('FittingPreset', 'FittingType', 'DimensionSource', 'DimensionRevision', 'DimensionScope'):
        obj.setEditorMode(key, 1)


def status(fitting_type, preset):
    """Human-readable provenance summary for one fitted object."""
    table = {'elbow_90_lr': (ELBOW_90_LR_A, ELBOW_90_LR_SOURCES, ELBOW_90_LR_REVISION),
             'elbow_45_lr': (ELBOW_45_LR_B, ELBOW_45_LR_SOURCES, ELBOW_45_LR_REVISION),
             'elbow_90_sr': (ELBOW_90_SR_A, ELBOW_90_SR_SOURCES, ELBOW_90_SR_REVISION),
             'tee_eq': (TEE_EQ_CM, TEE_EQ_SOURCES, TEE_EQ_REVISION),
             'reducer': (REDUCER_H, REDUCER_SOURCES, REDUCER_REVISION),
             'flange_cl150_wn': (FLANGE_CL150, FLANGE_SOURCES, FLANGE_REVISION)}
    data, sources, revision = table[fitting_type]
    return {'preset': preset, 'dimensions_mm': data.get(preset) if not isinstance(preset, tuple) else data.get(preset),
            'sources': sources, 'revision': revision, 'scope': SCOPE_TEXT}


# ===== v135: large NPS (22, 26-36) and extra schedules. Every value below is printed identically by two sources unless a comment says otherwise. =====
# Pipe walls (ASME B36.10M): S1 https://pipedata.org/pipes/ (per-size pages) vs S2 https://www.wermac.org/pipes/dim_pipes_large.html and dim_pipes_c.html; only values on which both agree are kept (NPS 14 Sch 60: pipedata 15.09 and skfitting 15.09 agree as of 2026-12-01 (0.594 in = 15.0876 mm); wermac prints 15.06, a recorded conflict, not used -> 15.09 added).
WALLS_AGREED = {"1": {"Sch 5": 1.65, "Sch 10": 2.77, "Sch 30": 2.9, "Sch 40": 3.38, "STD": 3.38, "Sch 80": 4.55, "XS": 4.55, "Sch 160": 6.35, "XXS": 9.09}, "1 1/4": {"Sch 5": 1.65, "Sch 10": 2.77, "Sch 30": 2.97, "Sch 40": 3.56, "STD": 3.56, "Sch 80": 4.85, "XS": 4.85, "Sch 160": 6.35, "XXS": 9.7}, "1 1/2": {"Sch 5": 1.65, "Sch 10": 2.77, "Sch 30": 3.18, "Sch 40": 3.68, "STD": 3.68, "Sch 80": 5.08, "XS": 5.08, "Sch 160": 7.14, "XXS": 10.15}, "2": {"Sch 5": 1.65, "Sch 10": 2.77, "Sch 30": 3.18, "Sch 40": 3.91, "STD": 3.91, "Sch 80": 5.54, "XS": 5.54, "Sch 160": 8.74, "XXS": 11.07}, "2 1/2": {"Sch 5": 2.11, "Sch 10": 3.05, "Sch 30": 4.78, "Sch 40": 5.16, "STD": 5.16, "Sch 80": 7.01, "XS": 7.01, "Sch 160": 9.53, "XXS": 14.02}, "3": {"Sch 5": 2.11, "Sch 10": 3.05, "Sch 30": 4.78, "Sch 40": 5.49, "STD": 5.49, "Sch 80": 7.62, "XS": 7.62, "Sch 160": 11.13, "XXS": 15.24}, "3 1/2": {"Sch 5": 2.11, "Sch 10": 3.05, "Sch 30": 4.78, "Sch 40": 5.74, "STD": 5.74, "Sch 80": 8.08, "XS": 8.08}, "4": {"Sch 5": 2.11, "Sch 10": 3.05, "Sch 30": 4.78, "Sch 40": 6.02, "STD": 6.02, "Sch 80": 8.56, "XS": 8.56, "Sch 120": 11.13, "Sch 160": 13.49, "XXS": 17.12}, "5": {"Sch 5": 2.77, "Sch 10": 3.4, "Sch 40": 6.55, "STD": 6.55, "Sch 80": 9.53, "XS": 9.53, "Sch 120": 12.7, "Sch 160": 15.88, "XXS": 19.05}, "6": {"Sch 5": 2.77, "Sch 10": 3.4, "Sch 40": 7.11, "STD": 7.11, "Sch 80": 10.97, "XS": 10.97, "Sch 120": 14.27, "Sch 160": 18.26, "XXS": 21.95}, "8": {"Sch 5": 2.77, "Sch 10": 3.76, "Sch 20": 6.35, "Sch 30": 7.04, "Sch 40": 8.18, "STD": 8.18, "Sch 60": 10.31, "Sch 80": 12.7, "XS": 12.7, "Sch 100": 15.09, "Sch 120": 18.26, "Sch 140": 20.62, "Sch 160": 23.01, "XXS": 22.23}, "10": {"Sch 5": 3.4, "Sch 10": 4.19, "Sch 20": 6.35, "Sch 30": 7.8, "Sch 40": 9.27, "STD": 9.27, "Sch 60": 12.7, "Sch 80": 15.09, "XS": 12.7, "Sch 100": 18.26, "Sch 120": 21.44, "Sch 140": 25.4, "Sch 160": 28.58, "XXS": 25.4}, "12": {"Sch 5": 3.96, "Sch 10": 4.57, "Sch 20": 6.35, "Sch 30": 8.38, "Sch 40": 10.31, "STD": 9.53, "Sch 60": 14.27, "Sch 80": 17.48, "XS": 12.7, "Sch 100": 21.44, "Sch 120": 25.4, "Sch 140": 28.58, "Sch 160": 33.32, "XXS": 25.4}, "14": {"Sch 5": 3.96, "Sch 10": 6.35, "Sch 20": 7.92, "Sch 30": 9.53, "Sch 40": 11.13, "STD": 9.53, "Sch 60": 15.09, "Sch 80": 19.05, "XS": 12.7, "Sch 100": 23.83, "Sch 120": 27.79, "Sch 140": 31.75, "Sch 160": 35.71}, "16": {"Sch 5": 4.19, "Sch 10": 6.35, "Sch 20": 7.92, "Sch 30": 9.53, "Sch 40": 12.7, "STD": 9.53, "Sch 60": 16.66, "Sch 80": 21.44, "XS": 12.7, "Sch 100": 26.19, "Sch 120": 30.96, "Sch 140": 36.53, "Sch 160": 40.49}, "18": {"Sch 5": 4.19, "Sch 10": 6.35, "Sch 20": 7.92, "Sch 30": 11.13, "Sch 40": 14.27, "STD": 9.53, "Sch 60": 19.05, "Sch 80": 23.83, "XS": 12.7, "Sch 100": 29.36, "Sch 120": 34.93, "Sch 140": 39.67, "Sch 160": 45.24}, "20": {"Sch 5": 4.78, "Sch 10": 6.35, "Sch 20": 9.53, "Sch 30": 12.7, "Sch 40": 15.09, "STD": 9.53, "Sch 60": 20.62, "Sch 80": 26.19, "XS": 12.7, "Sch 100": 32.54, "Sch 120": 38.1, "Sch 140": 44.45, "Sch 160": 50.01}, "22": {"Sch 5": 4.78, "Sch 10": 6.35, "Sch 20": 9.53, "Sch 30": 12.7, "STD": 9.53, "Sch 60": 22.23, "Sch 80": 28.58, "XS": 12.7, "Sch 100": 34.93, "Sch 120": 41.28, "Sch 140": 47.63, "Sch 160": 53.98}, "24": {"Sch 5": 5.54, "Sch 10": 6.35, "Sch 20": 9.53, "Sch 30": 14.27, "Sch 40": 17.48, "STD": 9.53, "Sch 60": 24.61, "Sch 80": 30.96, "XS": 12.7, "Sch 100": 38.89, "Sch 120": 46.02, "Sch 140": 52.37, "Sch 160": 59.54}, "26": {"Sch 10": 7.92, "Sch 20": 12.7, "STD": 9.53, "XS": 12.7}, "28": {"Sch 10": 7.92, "Sch 20": 12.7, "Sch 30": 15.88, "STD": 9.53, "XS": 12.7}, "30": {"Sch 5": 6.35, "Sch 10": 7.92, "Sch 20": 12.7, "Sch 30": 15.88, "STD": 9.53, "XS": 12.7}, "32": {"Sch 10": 7.92, "Sch 20": 12.7, "Sch 30": 15.88, "Sch 40": 17.48, "STD": 9.53, "XS": 12.7}, "34": {"Sch 10": 7.92, "Sch 20": 12.7, "Sch 30": 15.88, "Sch 40": 17.48, "STD": 9.53, "XS": 12.7}, "36": {"Sch 10": 7.92, "Sch 20": 12.7, "Sch 30": 15.88, "Sch 40": 19.05, "STD": 9.53, "XS": 12.7}}
NPS_LARGE = ['22', '26', '28', '30', '32', '34', '36']
# B16.47 Series A class 150 (apiint.com Series A page in inches converted, vs catalog.coastalflange.com 150-SERIES-A-WN.pdf; third source tescoflanges.com agrees). thickness_min excludes the 1.6 mm RF; Y_incl_rf = length through hub measured from the raised face.
FLANGE_A_LARGE = {"26": {"od": 869.9, "bolt_circle": 806.4, "holes": 24, "hole_dia": 34.9, "bolt_in": "1.25", "rf_dia": 749.3, "thickness_min": 66.8, "X": 676.1, "Y_incl_rf": 120.6}, "28": {"od": 927.1, "bolt_circle": 863.6, "holes": 28, "hole_dia": 34.9, "bolt_in": "1.25", "rf_dia": 800.1, "thickness_min": 69.8, "X": 726.9, "Y_incl_rf": 125.5}, "30": {"od": 984.2, "bolt_circle": 914.4, "holes": 28, "hole_dia": 34.9, "bolt_in": "1.25", "rf_dia": 857.2, "thickness_min": 73.2, "X": 781.0, "Y_incl_rf": 136.7}, "32": {"od": 1060.5, "bolt_circle": 977.9, "holes": 28, "hole_dia": 41.3, "bolt_in": "1.5", "rf_dia": 914.4, "thickness_min": 79.5, "X": 831.8, "Y_incl_rf": 144.5}, "34": {"od": 1111.2, "bolt_circle": 1028.7, "holes": 32, "hole_dia": 41.3, "bolt_in": "1.5", "rf_dia": 965.2, "thickness_min": 81.0, "X": 882.6, "Y_incl_rf": 149.4}, "36": {"od": 1168.4, "bolt_circle": 1085.8, "holes": 32, "hole_dia": 41.3, "bolt_in": "1.5", "rf_dia": 1022.3, "thickness_min": 88.9, "X": 933.4, "Y_incl_rf": 157.2}}
# Reducer lengths H, NPS 22..36 large end: wermac dim_reducers vs lfpiping ASME B16.9 PDF, only pairs printed identically by both.
REDUCER_H_LARGE = {('22', '20'): 508, ('22', '18'): 508, ('22', '16'): 508, ('22', '14'): 508, ('26', '24'): 610, ('26', '22'): 610, ('26', '20'): 610, ('26', '18'): 610, ('28', '26'): 610, ('28', '24'): 610, ('28', '20'): 610, ('28', '18'): 610, ('30', '28'): 610, ('30', '26'): 610, ('30', '24'): 610, ('30', '20'): 610, ('32', '30'): 610, ('32', '28'): 610, ('32', '26'): 610, ('32', '24'): 610, ('34', '32'): 610, ('34', '30'): 610, ('34', '26'): 610, ('34', '24'): 610, ('36', '34'): 610, ('36', '32'): 610, ('36', '30'): 610, ('36', '26'): 610, ('36', '24'): 610}
# Elbows (B16.9): LR 90 A, 45 B: reynoldsbauhm.co.uk/pipe-elbow-dimensions, pipingengineer, decktwin, pipingpipeline all print these. SR 90 exists for NPS 22 only (559, same sources).
ELBOW_90_LR_A.update({'22': 838, '26': 991, '28': 1067, '30': 1143, '32': 1219, '34': 1295, '36': 1372})
ELBOW_45_LR_B.update({'22': 343, '26': 406, '28': 438, '30': 470, '32': 502, '34': 533, '36': 565})
ELBOW_90_SR_A.update({'22': 559})
# Equal tee C=M: piping-world.com, decktwin.com, teshigroup.com agree.
TEE_EQ_CM.update({'22': (419, 419), '26': (495, 495), '28': (521, 521), '30': (559, 559), '32': (597, 597), '34': (635, 635), '36': (673, 673)})
REDUCER_H_BASE = dict(REDUCER_H)
for _k, _v in REDUCER_H_LARGE.items():
    REDUCER_H.setdefault(_k, _v)
for _n, _f in FLANGE_A_LARGE.items():
    FLANGE_CL150[_n] = {'od': _f['od'], 'bolt_circle': _f['bolt_circle'], 'holes': _f['holes'], 'hole_dia': _f['hole_dia'], 'bolt_in': _f['bolt_in'],
                        'rf_dia': _f['rf_dia'], 'thickness_min': _f['thickness_min']}
WN_LARGE = {_n: (_f['X'], _f['Y_incl_rf']) for _n, _f in FLANGE_A_LARGE.items()}
FLANGE_LARGE_NOTE = 'NPS 26-36 flange and weld-neck: ASME B16.47 Series A (not Series B), class 150'
RANGE_ELBOW = list(NPS_RANGE) + ['22', '26', '28', '30', '32', '34', '36']
RANGE_ELBOW_SR = list(NPS_RANGE) + ['22']
RANGE_FLANGE = list(NPS_RANGE) + ['26', '28', '30', '32', '34', '36']
LARGE_SOURCES = ['https://pipedata.org/pipes/', 'https://www.wermac.org/pipes/dim_pipes_large.html', 'https://apiint.com/flange-dimensions/ansi-asme-b16-47-series-a/class-150-series-a/',
                 'https://catalog.coastalflange.com/Asset/150-SERIES-A-WN.pdf', 'https://decktwin.com/dimensions/reducer-dimensions',
                 'https://www.lfpiping.com/wp-content/uploads/2023/08/Dimensions-of-concentric-eccentric-reducers-ASME-B16.9.pdf']

# ===== v148: NPS 22 class 150 flange plate (slip-on style). OD 749.3, bolt circle 692.2, 20 holes, 1 1/4 in bolts, RF 641.4 agree across
# S1 https://reynoldsbauhm.co.uk/pipe-flange-dimensions, S2 https://www.weldflange.com/pdf/ANSI-ASME-B16-47-FLANGE-series-A-mss-sp44-dimensions-class-150lbs-900lbs.pdf (hole 35.05 mm, RF 641.35 mm)
# and S3 https://skfitting.com for OD/BC/RF. Thickness: S1 46 mm and S2 1.81 in = 45.97 mm agree; both include the 1.6 mm raised face (same convention S2 uses for NPS 26: 68.33 incl RF vs 66.7 excl), so thickness_min = 46.0 - 1.6 = 44.4.
# A third page (a flange list with 34.925 mm for NPS 22) disagrees and is discarded. Weld-neck hub for NPS 22 is printed only by S2: NOT added (weld-neck and valves stay unavailable for NPS 22).
FLANGE_CL150['22'] = {'od': 749.3, 'bolt_circle': 692.2, 'holes': 20, 'hole_dia': 35.1, 'bolt_in': '1.25', 'rf_dia': 641.4, 'thickness_min': 44.4}
RANGE_FLANGE = list(NPS_RANGE) + ['22', '26', '28', '30', '32', '34', '36']
RANGE_WN = [n for n in RANGE_FLANGE if n != '22']

# v190: NPS22 class150 weld-neck, MSS SP-44 (not B16.47).
# Two fetched references agree X=24.00 in and Y=5.88 in; Y includes raised face.
# Preserve one-decimal mm convention used by this library.
WN_LARGE['22']=(round(24.00*25.4,1),round(5.88*25.4,1))
RANGE_WN=list(RANGE_FLANGE)
NPS22_WN_SOURCES=['https://www.yaang.com/Pdf/ANSI_flanges_data_chart/ANSI_B16.47_FLANGE_series_A_mss_sp44.pdf',
'https://teshigroup.com/dimensional-standards/mss-sp-44-class-150-flange-dimensions/']


# ===== v199: NPS 38 to 48 (elbows 90 LR, 45 LR and straight pipe). Sources:
# Elbow centre-to-end (B16.9): reynoldsbauhm.co.uk/pipe-elbow-dimensions, pipingengineer.org (butt-weld long radius metric) and teshigroup.com B16.9 elbow dimensions print identical values.
# Pipe wall STD 9.53 and XS 12.70 mm: kaizenalloys.com/resources/pipe-schedules/ and lfpiping.com B36.10M wall thickness PDF agree for all six sizes.
# OD = NPS x 25.4 as for NPS 26-36. Short radius elbows stop at NPS 24 (B16.9), equal tees C/M from piping-world.com/dimensions-of-equal-straight-tees and teshigroup.com B16.9 tee dimensions (identical). Reducers and flanges above 36 are NOT added (no agreed sources yet).
NPS_XL = ['38', '40', '42', '44', '46', '48']
NPS_LARGE = list(NPS_LARGE) + NPS_XL
for _n in NPS_XL:
    WALLS_AGREED[_n] = {'STD': 9.53, 'XS': 12.7}
ELBOW_90_LR_A.update({'38': 1448, '40': 1524, '42': 1600, '44': 1676, '46': 1753, '48': 1829})
ELBOW_45_LR_B.update({'38': 600, '40': 632, '42': 660, '44': 695, '46': 727, '48': 759})
TEE_EQ_CM.update({'38': (711, 711), '40': (749, 749), '42': (762, 711), '44': (813, 762), '46': (851, 800), '48': (889, 838)})  # piping-world.com and teshigroup.com agree; C (run) and M (outlet) differ from NPS 42
RANGE_ELBOW = list(RANGE_ELBOW) + NPS_XL
XL_SOURCES = ['https://reynoldsbauhm.co.uk/pipe-elbow-dimensions', 'https://www.pipingengineer.org/butt-weld-long-radius-elbow-metric-dimensions-as-per-asme-b16-9/',
              'https://teshigroup.com/dimensional-standards/asme-b16-9-elbow-dimensions/', 'https://kaizenalloys.com/resources/pipe-schedules/',
              'https://www.piping-world.com/dimensions-of-equal-straight-tees', 'https://teshigroup.com/dimensional-standards/asme-b16-9-tee-dimensions/', 'https://www.lfpiping.com/wp-content/uploads/2023/07/Wall-Thickness-and-unit-weight-of-welded-and-seamless-wrought-steel-pipe-ASME-B36.10M.pdf']
LARGE_SOURCES = list(LARGE_SOURCES) + XL_SOURCES
# Reducer H NPS 40-48 large end: lfpiping ASME B16.9 PDF (per pair) and zcpipefittings.com/concentric-reducer.html (H per large end: 40,42,44=610; 46,48=711) agree. NPS 38 large end listed only by zcpipefittings, so omitted.
REDUCER_H_XL = {('40', '30'): 610, ('40', '32'): 610, ('40', '34'): 610, ('40', '36'): 610, ('40', '38'): 610, ('42', '30'): 610, ('42', '32'): 610, ('42', '34'): 610, ('42', '36'): 610, ('42', '38'): 610, ('42', '40'): 610, ('44', '36'): 610, ('44', '38'): 610, ('44', '40'): 610, ('44', '42'): 610, ('46', '38'): 711, ('46', '40'): 711, ('46', '42'): 711, ('46', '44'): 711, ('48', '40'): 711, ('48', '42'): 711, ('48', '44'): 711, ('48', '46'): 711}
for _k, _v in REDUCER_H_XL.items():
    REDUCER_H.setdefault(_k, _v)
REDUCER_SOURCES = list(REDUCER_SOURCES) + ['http://www.zcpipefittings.com/concentric-reducer.html']
# Class 150 flanges NPS 38-48, ASME B16.47 Series A: apiint.com Series A page (inches, converted x25.4) and catalog.coastalflange.com 150-SERIES-A-WN.pdf agree on OD, RF dia, bolt circle, holes, hole dia, hub X, top of hub A; Y_incl_rf = coastal Y (= apiint Y + 1.6 mm RF); thickness_min from apiint like NPS 26-36. NPS 50-60 agree too but have no pipe data here, so not added.
FLANGE_A_XL = {'38': {'od': 1238.2, 'bolt_circle': 1149.3, 'holes': 32, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1073.1, 'thickness_min': 85.9, 'X': 990.6, 'Y_incl_rf': 157.2}, '40': {'od': 1289.0, 'bolt_circle': 1200.1, 'holes': 36, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1124.0, 'thickness_min': 88.9, 'X': 1041.4, 'Y_incl_rf': 163.6}, '42': {'od': 1346.2, 'bolt_circle': 1257.3, 'holes': 36, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1193.8, 'thickness_min': 95.2, 'X': 1092.2, 'Y_incl_rf': 171.4}, '44': {'od': 1403.3, 'bolt_circle': 1314.4, 'holes': 40, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1244.6, 'thickness_min': 100.1, 'X': 1143.0, 'Y_incl_rf': 177.8}, '46': {'od': 1454.1, 'bolt_circle': 1365.2, 'holes': 40, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1295.4, 'thickness_min': 101.6, 'X': 1196.8, 'Y_incl_rf': 185.7}, '48': {'od': 1511.3, 'bolt_circle': 1422.4, 'holes': 44, 'hole_dia': 41.3, 'bolt_in': '1.5', 'rf_dia': 1358.9, 'thickness_min': 106.4, 'X': 1247.6, 'Y_incl_rf': 192.0}}
for _n, _f in FLANGE_A_XL.items():
    FLANGE_A_LARGE[_n] = _f
    FLANGE_CL150[_n] = {'od': _f['od'], 'bolt_circle': _f['bolt_circle'], 'holes': _f['holes'], 'hole_dia': _f['hole_dia'], 'bolt_in': _f['bolt_in'],
                        'rf_dia': _f['rf_dia'], 'thickness_min': _f['thickness_min']}
    WN_LARGE[_n] = (_f['X'], _f['Y_incl_rf'])
RANGE_FLANGE = list(RANGE_FLANGE) + [_n for _n in FLANGE_A_XL if _n not in RANGE_FLANGE]
RANGE_WN = list(RANGE_FLANGE)
