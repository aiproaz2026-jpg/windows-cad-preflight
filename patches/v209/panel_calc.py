# -*- coding: utf-8 -*-
"""Control panel helpers: wire duct fill and enclosure heat rise (pure Python). GPL-3.0-or-later.

Formulas are the public ones printed by the sources in PANEL_SOURCES and checked in CI against their worked
examples. The effective enclosure surface uses the simplified free-standing form attributed to IEC 60890 by the
cited pages; it is a first-pass estimate, not the standard's full method, and ignores solar load and internal air
movement. A qualified engineer must verify before real use.
"""
import math

PANEL_SOURCES = [
    'https://leipole.com.sg/technical-articles/wiring-duct-size-chart-how-to-size-pvc-cable-trunking-for-control-panels/',
    'https://control-panels.org/procedures/panel-design-layout',
    'https://engineerunderground.com/resources/automation/system-integration/panel-layout-heat-enclosures/',
    'https://plantaxiom.com/tools/panel-heat/',
    'https://www.ajpowerapps.com/calculators/enclosure-cooling',
    'https://nema4enclosure.com/guides/enclosure-heat-calculation/',
]
PANEL_NOTES = ('Duct fill limit: leipole gives 50 percent (NFPA 79 for machinery ducts) and a 40 percent design target; '
               'control-panels.org gives 40-50 percent for power and 50-60 for control wiring, so 50 percent is the only upper limit both agree on. '
               'Fan flow: engineerunderground and ajpowerapps use 3.1*P/dT; plantaxiom uses 3.1*(P-Qs)/dT, a lower figure, shown as the second value.')
K_PAINTED_STEEL = 5.5     # W/m2K, printed by all four heat sources
DUCT_LIMIT_PCT = 50.0
DUCT_DESIGN_PCT = 40.0


def duct_fill_pct(wire_areas_mm2, duct_internal_mm2):
    """wire_areas_mm2: list of (count, area per insulated wire in mm2 taken from the wire data sheet)."""
    total = sum(n * a for n, a in wire_areas_mm2)
    return total, total / duct_internal_mm2 * 100.0


def duct_min_area(total_wire_mm2, fill_pct):
    return total_wire_mm2 / (fill_pct / 100.0)


def effective_surface(h, w, d):
    """Free-standing enclosure, simplified IEC 60890 form: A = 1.8 H (W + D) + 1.4 W D (metres)."""
    return 1.8 * h * (w + d) + 1.4 * w * d


def temp_rise(p_w, area, k=K_PAINTED_STEEL):
    return p_w / (k * area)


def dissipation(area, d_t, k=K_PAINTED_STEEL):
    return k * area * d_t


def fan_flow(p_w, d_t):
    return 3.1 * p_w / d_t


def fan_flow_net(p_w, qs, d_t):
    return 3.1 * (p_w - qs) / d_t


def report_ar(p_w, h, w, d, t_amb, t_max, wires, duct_mm2):
    a = effective_surface(h, w, d)
    dt = t_max - t_amb
    rise = temp_rise(p_w, a)
    qs = dissipation(a, dt)
    lines = ['حاسبة لوحة التحكم (تقدير أولي، ويجب أن يراجعه مهندس مؤهل)',
             'السطح الفعّال للصندوق: %.2f م²' % a,
             'ارتفاع الحرارة من %.0f واط: %.1f درجة، أي %.1f درجة داخل الصندوق' % (p_w, rise, t_amb + rise)]
    if rise <= dt:
        lines.append('الصندوق يكفي بالتهوية الطبيعية للحد %.0f درجة' % t_max)
    else:
        lines.append('الصندوق يشتت %.0f واط فقط عند الحد %.0f درجة. الزائد %.0f واط يحتاج مروحة أو مبادلًا أو صندوقًا أكبر' % (qs, t_max, p_w - qs))
        lines.append('تدفق المروحة التقريبي: %.0f م³/س (وبخصم التشتت الطبيعي: %.0f م³/س)' % (fan_flow(p_w, dt), fan_flow_net(p_w, qs, dt)))
    if wires and duct_mm2:
        tot, pct = duct_fill_pct(wires, duct_mm2)
        v = 'ضمن هدف التصميم 40 بالمئة' if pct <= DUCT_DESIGN_PCT else ('ضمن حد 50 بالمئة لكن فوق هدف التصميم' if pct <= DUCT_LIMIT_PCT else 'أعلى من حد 50 بالمئة، كبّر المجرى')
        lines.append('امتلاء مجرى الأسلاك: %.1f بالمئة من %.0f مم²، %s' % (pct, duct_mm2, v))
    lines.append('تنبيه: لا تشمل الحاسبة الحمل الشمسي ولا حركة الهواء الداخلية ولا المسافات النظامية بين الأجهزة')
    return '\n'.join(lines)
