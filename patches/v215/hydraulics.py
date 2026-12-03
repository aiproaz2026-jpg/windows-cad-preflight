# -*- coding: utf-8 -*-
"""Pump-station hydraulic calculator (pure Python, SI units). GPL-3.0-or-later.

Formulas are the public textbook ones (Darcy-Weisbach with Colebrook-White solved by iteration, Swamee-Jain as a
cross-check, Hazen-Williams SI form, K-method minor losses, TDH, hydraulic power, NPSH available). They are
checked in CI against worked examples printed by public sources (see HYD_SOURCES). This is a design aid, not a
certified calculation: a qualified engineer must verify inputs, fluid data and results before real use.
"""
import math

G = 9.81
# kinematic viscosity of water (m2/s) and density (kg/m3): 5, 20, 40 degC as used by the cited worked example
WATER = {5: (1.52e-6, 1000.0), 20: (1.004e-6, 998.2), 40: (0.658e-6, 992.2)}
# commercial roughness (mm) as listed by the cited calculator pages
ROUGHNESS_MM = {'drawn plastic': 0.0015, 'commercial steel': 0.045, 'cast iron': 0.26, 'concrete': 1.0}

HYD_SOURCES = [
    'https://civilkit.io/calcs/learn/pipe-flow-darcy-weisbach-calculator/',
    'https://pvfcalculator.com/pipe-friction-loss-calculator/',
    'https://unseel.com/engineering/hazen-williams-head-loss',
    'https://engineeringbible.com/fluids/hazen-williams/',
    'https://fluidprops.com/problems/fluid-mechanics/pump-npsh/',
    'https://engineeringbible.com/fluids/pump-npsh/',
]
HYD_NOTE = ('Worked-example conflict recorded: https://engineersuniverse.com/studios/environmental-water/hazen-williams-worked-example-pump-selection '
            'prints 5.06 m for Q=0.06 m3/s, L=1500 m, C=120, D=0.3 m; the formula gives 4.34 m, so that page is not used.')


def area(d):
    return math.pi * d * d / 4.0


def velocity(q, d):
    return q / area(d)


def reynolds(v, d, nu):
    return v * d / nu


def friction_swamee_jain(re, rel):
    return 0.25 / (math.log10(rel / 3.7 + 5.74 / re ** 0.9)) ** 2


def friction_colebrook(re, rel):
    if re < 2300.0:
        return 64.0 / re
    f = friction_swamee_jain(max(re, 4000.0), rel)
    for _ in range(60):
        nf = (-2.0 * math.log10(rel / 3.7 + 2.51 / (re * math.sqrt(f)))) ** -2
        if abs(nf - f) < 1e-12:
            f = nf
            break
        f = nf
    return f


def darcy_loss(q, d, length, eps_mm, nu):
    v = velocity(q, d)
    re = reynolds(v, d, nu)
    rel = eps_mm / 1000.0 / d
    f = friction_colebrook(re, rel)
    hf = f * length / d * v * v / (2 * G)
    return {'v': v, 're': re, 'rel': rel, 'f': f, 'hf': hf, 'regime': 'laminar' if re < 2300 else ('transition' if re < 4000 else 'turbulent')}


def hazen_williams(q, d, length, c):
    return 10.67 * length * q ** 1.852 / (c ** 1.852 * d ** 4.87)


def minor_loss(k_sum, v):
    return k_sum * v * v / (2 * G)


def pump_duty(q, d, length, eps_mm, temp_c, static_head, k_sum, rho=None):
    nu, r = WATER[temp_c]
    rho = rho or r
    dl = darcy_loss(q, d, length, eps_mm, nu)
    hm = minor_loss(k_sum, dl['v'])
    tdh = static_head + dl['hf'] + hm
    return {'v': dl['v'], 're': dl['re'], 'f': dl['f'], 'hf': dl['hf'], 'hm': hm, 'h_loss': dl['hf'] + hm, 'tdh': tdh,
            'dp_kpa': rho * G * (dl['hf'] + hm) / 1000.0, 'p_hyd_kw': rho * G * q * tdh / 1000.0, 'regime': dl['regime']}


def pump_duty_hw(q, d, length, c, temp_c, static_head, k_sum, rho=None):
    """Same outputs as pump_duty, with Hazen-Williams friction loss (water only, C from a table or data sheet)."""
    nu, r = WATER[temp_c]
    rho = rho or r
    v = velocity(q, d)
    hf = hazen_williams(q, d, length, c)
    hm = minor_loss(k_sum, v)
    tdh = static_head + hf + hm
    return {'v': v, 're': reynolds(v, d, nu), 'f': None, 'hf': hf, 'hm': hm, 'h_loss': hf + hm, 'tdh': tdh,
            'dp_kpa': rho * G * (hf + hm) / 1000.0, 'p_hyd_kw': rho * G * q * tdh / 1000.0, 'regime': 'hazen-williams'}


def shaft_power_kw(p_hyd_kw, eta):
    return p_hyd_kw / eta


def npsh_available(p_surface_pa, p_vapor_pa, rho, z_s, hf_suction):
    """z_s: surface above the pump centreline (positive, flooded) or below it (negative, lift), in metres."""
    return (p_surface_pa - p_vapor_pa) / (rho * G) + z_s - hf_suction


def report_npsh_ar(npsha, npshr=0.0):
    lines = ['ارتفاع الشفط الصافي المتاح (NPSH) عند السحب: %.2f م' % npsha]
    if npshr and npshr > 0:
        m = npsha - npshr
        lines.append('ارتفاع الشفط الصافي المطلوب (NPSH) من منحنى المضخة: %.2f م، الهامش: %.2f م%s' % (npshr, m, '' if m > 0 else ' (سالب: خطر تكهف)'))
    else:
        lines.append('أدخل ارتفاع الشفط الصافي المطلوب (NPSH) من منحنى المضخة لحساب الهامش')
    return '\n'.join(lines)


def report_ar(inp, r):
    lines = ['حاسبة الهيدروليكا لمحطة الضخ (مرجع تصميمي وليست حسابًا معتمدًا، ويجب أن يراجعه مهندس مؤهل)',
             'التدفق: %.2f لتر/ث، القطر الداخلي: %.1f مم، الطول: %.1f م' % (inp['q'] * 1000, inp['d'] * 1000, inp['length']),
             'السرعة: %.2f م/ث، رقم رينولدز: %.0f، النظام: %s' % (r['v'], r['re'], {'laminar': 'انسيابي', 'transition': 'انتقالي', 'turbulent': 'مضطرب', 'hazen-williams': 'غير مطبق'}[r['regime']]),
             ('معامل الاحتكاك: %.4f، ' % r['f'] if r['f'] else 'طريقة هازن-ويليامز (للماء فقط)، ') + 'فاقد الاحتكاك: %.2f م، فاقد الوصلات: %.3f م' % (r['hf'], r['hm']),
             'الرفع الكلي المطلوب من المضخة: %.2f م، القدرة الهيدروليكية: %.2f كيلوواط' % (r['tdh'], r['p_hyd_kw'])]
    if r['v'] > 3.0:
        lines.append('تنبيه: السرعة أعلى من 3 م/ث، فكّر في قطر أكبر')
    return '\n'.join(lines)
