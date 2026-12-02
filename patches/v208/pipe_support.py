# -*- coding: utf-8 -*-
"""Maximum horizontal pipe support spacing (pure Python). GPL-3.0-or-later.

Values: standard-weight steel pipe, straight horizontal run, no concentrated loads, as printed by the public
references in SUPPORT_SOURCES (MSS SP-69 / ASME B31.1 style charts). Only NPS values where two sources print the
same numbers are included; sizes printed by only one source (1/4, 3/8, 1 1/4, 3 1/2, 5, 30) are left out.
This is a rule-of-thumb chart, not a stress analysis. A qualified engineer must verify before real use.
"""
import math

SUPPORT_SOURCES = [
    'https://hardhatengineer.com/pipe-support-span-chart/',
    'https://www.engineeringtoolbox.com/piping-support-d_362.html',
    'https://www.stsindustrial.com/faqs/pipe-supports/pipe-hanger-spacing',
]
FT = 0.3048
# NPS (inches, as text) -> (water ft, steam/gas/air ft)
SPAN_FT = {
    '1/2': (7, 8), '3/4': (7, 9), '1': (7, 9), '1 1/2': (9, 12), '2': (10, 13), '2 1/2': (11, 14),
    '3': (12, 15), '4': (14, 17), '6': (17, 21), '8': (19, 24), '10': (22, 26), '12': (23, 30),
    '14': (25, 32), '16': (27, 35), '18': (28, 37), '20': (30, 39), '24': (32, 42),
}
SERVICE = {'water': 0, 'steam': 1}


def sizes():
    return list(SPAN_FT)


def max_span_m(nps, service='water'):
    return SPAN_FT[nps][SERVICE[service]] * FT


def supports_needed(length_m, nps, service='water'):
    """Supports for a straight run supported at both ends: ceil(L/span) + 1."""
    return int(math.ceil(length_m / max_span_m(nps, service) - 1e-9)) + 1


def report_ar(nps, service, length_m):
    sp = max_span_m(nps, service)
    n = supports_needed(length_m, nps, service)
    sv = 'ماء' if service == 'water' else 'بخار أو غاز أو هواء'
    return '\n'.join([
        'حاسبة مسافة تثبيت الأنابيب (جدول مرجعي، ويجب أن يراجعه مهندس مؤهل)',
        'المقاس: %s بوصة، الخدمة: %s، طول الخط المستقيم الأفقي: %.1f م' % (nps, sv, length_m),
        'أقصى مسافة بين المساند: %.1f م' % sp,
        'أقل عدد مساند: %d' % n,
        'تنبيه: الجدول لأنابيب الفولاذ بالسماكة القياسية دون أحمال مركزة. ضع مسندًا قرب كل محبس وفلنشة وتغيّر اتجاه، وتحقق من الإجهادات'])
