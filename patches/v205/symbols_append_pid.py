# -*- coding: utf-8 -*-
# ---- v205: P&ID / instrument symbols, registered on top of the v60 library (append AFTER symbols_append2.py) ----


def _pid_merge():
    try:
        from . import pid_lib as _p
    except Exception:
        import pid_lib as _p
    for _k, (_lab, _term, _pr) in _p.LIB_PID.items():
        V60_LIB[_k] = (_lab, tuple(_term), _pr)
        TEMPLATES.setdefault(_k, (_lab, tuple(_term)))
    return len(_p.LIB_PID)


PID_LIB_COUNT = _pid_merge()
