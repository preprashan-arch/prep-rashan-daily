# Hourly reply check as ONE short cell (owner's yes, 26 Dec 2026, usage cut 4) – run the SAME cell again until it prints DONE:
#   import urllib.request,time
#   try: sweep_step
#   except NameError: exec(urllib.request.urlopen("https://raw.githubusercontent.com/preprashan-arch/prep-rashan-daily/main/reply_sweep.py?t=%d"%time.time(),timeout=30).read().decode(),globals())
#   sweep_step(OFFSET)
# Reads only – it never answers and never posts. Every call ends within 30 seconds (two chats share the workbench and its cells run one after another). No key, token or login is in here.
import builtins as _b, json as _j, sys as _s, threading as _th, time as _t, urllib.request as _u
from concurrent.futures import ThreadPoolExecutor as _SP
_SPR = getattr(_b, "_pr_real_print", None) or _b.print; _b._pr_real_print = _SPR
exec(_u.urlopen("https://raw.githubusercontent.com/preprashan-arch/prep-rashan-daily/main/reply_check.py?t=%d" % _t.time(), timeout=30).read().decode(), globals())
_SW = {}

def _sw_unloop():
    for s in (_s.stdout, _s.stderr):
        m = getattr(s, "_thread_to_parent", None) or {}
        for k in list(m):
            seen, c = set(), k
            while c in m and c not in seen: seen.add(c); c = m[c]
            if c in seen: m.pop(c, None)

def _sw_igone(m):
    try: return _ig_comments(m)
    except Exception as e: return [], ["instagram %s: %s" % (m.get("id"), str(e)[:120])]

def _sw_ig(w):
    try:
        ms = _ig_media(10); un, er = [], []
        with _SP(6) as ex:
            res, n = _rc_twice(_sw_igone, ms, ex)
            for u, e in res: un += u or []; er += e or []
        w["re_ig"] = n
        w["ig"] = (len(ms), un, er)
    except Exception as e: w["ig"] = (0, [], ["instagram: " + str(e)[:200]])

def _sw_tg(w, off):
    try: w["tg"] = _tg(off)
    except Exception as e: w["tg"] = ([], ["telegram: " + str(e)[:200]], off)

def _sw_fb(w):
    try:
        ids, er = _fb_objects(10); un = []
        def one(p):
            try: return _fb_comments(p)
            except Exception as e: return [], ["facebook %s: %s" % (p, str(e)[:120])]
        with _SP(4) as ex:
            res, n = _rc_twice(one, ids, ex)
            for u, e in res: un += u or []; er += e or []
        w["re_fb"] = n
        w["fb"] = (len(ids), un, er)
    except Exception as e: w["fb"] = (0, [], ["facebook: " + str(e)[:200]])

def sweep_step(offset, wait=25):
    """prints WORKING … (call again) or DONE {json}; a finished sweep is printed again for 3 minutes, a later call starts a new one"""
    w = _SW.get("w")
    last = _SW.get("last")  # the call that finished may have timed out: the same result is printed again for 3 minutes
    if not w and last and _t.time() - last[0] < 180 and last[1] == offset:
        _SPR("DONE", last[2]); return
    if not w:
        TG_POLLS.clear(); w = _SW["w"] = {"t0": _t.time()}
        w["jobs"] = {"ig": (_sw_ig, (w,)), "tg": (_sw_tg, (w, offset)), "fb": (_sw_fb, (w,))}; w["again"] = set()
        _sw_unloop(); [_th.Thread(target=f, args=a, daemon=True).start() for f, a in w["jobs"].values()]
    _b.print = lambda *a, **k: None
    try:
        end = _t.time() + wait
        while _t.time() < end and any(k not in w for k in w["jobs"]):
            if _t.time() - w["t0"] > 150:  # a read that hangs (26 Dec 2026: Facebook never answered) gets ONE second try; the first answer counts
                for k in set(w["jobs"]) - set(w) - w["again"]:
                    w["again"].add(k); f, a = w["jobs"][k]; _th.Thread(target=f, args=a, daemon=True).start()
            _t.sleep(1); _sw_unloop()
    finally: _b.print = _SPR
    sec = round(_t.time() - w["t0"])
    if any(k not in w for k in w["jobs"]):
        _SPR("WORKING", sec, "s – run this same cell again;", "ready:", [k for k in ("ig", "tg", "fb") if k in w])
        if sec > 420: _SW.clear(); _SPR("FAILED – over 7 minutes; not read:", [k for k in ("ig", "tg", "fb") if k not in w])
        return
    ig, tg, fb = w["ig"], w["tg"], w["fb"]; _SW.clear()
    bad = [n for n, c in (("instagram", ig[0]), ("facebook", fb[0])) if not c]
    out = _j.dumps(dict(instagram_posts=ig[0], facebook_posts=fb[0], unanswered=ig[1] + fb[1] + tg[0], errors=ig[2] + fb[2] + tg[1],
                              nothing_read=bad, tg_next=tg[2], polls=dict(TG_POLLS), seconds=sec, second_try=sorted(w["again"]), read_twice=w.get("re_ig", 0) + w.get("re_fb", 0), finished_utc=_t.strftime("%H:%M:%S", _t.gmtime())), ensure_ascii=False)
    _SW["last"] = (_t.time(), offset, out); _SPR("DONE", out)
