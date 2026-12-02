# -*- coding: utf-8 -*-
"""Motor current and cable voltage-drop calculator (pure Python). GPL-3.0-or-later.

Formulas are the public textbook ones, checked in CI against worked examples printed by public sources
(CABLE_SOURCES). Ampacity (current-carrying capacity) tables are NOT included: they come from paid standards and
depend on installation method, so the tool only reports voltage drop and current. A qualified engineer must size
the cable, check ampacity, derating and short-circuit withstand before real use.
"""
import math

S3 = math.sqrt(3.0)
KAPPA = {'copper': 56.0, 'aluminium': 35.0}      # m/(ohm mm2), as used by the cited calculator page
RHO20 = {'copper': 0.0175}                          # ohm mm2/m at 20 C, cited page; about 20 percent higher at 70 C
CABLE_SOURCES = [
    'https://calcometer.com/en/electrical/guides/three-phase-voltage-drop-calculation/',
    'https://engineerunderground.com/resources/electronics/electrical-power/cable-sizing-voltage-drop/',
    'https://drgmotor.com/en/blog/electric-motors/how-to-calculate-three-phase-motor-current',
]
STD_SIZES_MM2 = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300]


def motor_current(p_shaft_w, u_line, cos_phi, eta=1.0):
    """Three-phase: I = P / (sqrt3 U cos_phi eta)."""
    return p_shaft_w / (S3 * u_line * cos_phi * eta)


def vdrop_kappa(i, length, area_mm2, kappa=56.0, phases=3):
    k = S3 if phases == 3 else 2.0
    return k * length * i / (kappa * area_mm2)


def vdrop_rx(i, length, r_ohm_per_m, x_ohm_per_m, cos_phi, phases=3):
    k = S3 if phases == 3 else 2.0
    s = math.sqrt(max(0.0, 1.0 - cos_phi ** 2))
    return k * i * length * (r_ohm_per_m * cos_phi + x_ohm_per_m * s)


def percent(dv, u_nominal):
    return dv / u_nominal * 100.0


def smallest_size_for_drop(i, length, kappa, u_nominal, limit_pct, phases=3):
    """Smallest listed cross-section whose voltage drop is within the limit; None if none of the list qualifies.
    Voltage drop only: ampacity must still be checked by the engineer."""
    for a in STD_SIZES_MM2:
        if percent(vdrop_kappa(i, length, a, kappa, phases), u_nominal) <= limit_pct:
            return a
    return None


def report_ar(inp, i, dv, pct, size):
    lines = ['حاسبة التيار وهبوط الجهد للكابل (مرجع تصميمي، ويجب أن يراجعه مهندس مؤهل)',
             'القدرة: %.2f كيلوواط، الجهد: %.0f فولت، معامل القدرة: %.2f، الكفاءة: %.2f' % (inp['p_kw'], inp['u'], inp['cos'], inp['eta']),
             'التيار: %.2f أمبير' % i,
             'هبوط الجهد على %.0f م و %.1f مم²: %.2f فولت، أي %.2f بالمئة' % (inp['length'], inp['area'], dv, pct)]
    if size:
        lines.append('أصغر مقطع من القائمة يحقق حد الهبوط %.1f بالمئة: %s مم²' % (inp['limit'], size))
    else:
        lines.append('لا يوجد مقطع في القائمة يحقق حد الهبوط')
    lines.append('تنبيه: لا تشمل الحاسبة سعة تحمل التيار ولا معاملات التصحيح ولا تحمل القصر، ويجب التحقق منها وفق المواصفة المعتمدة')
    return '\n'.join(lines)
