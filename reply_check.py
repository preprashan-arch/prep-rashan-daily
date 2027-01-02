# Prep-Rashan reply checker (owner, 16 Nov 2026 13:04 / 13:08: "Develop a individual checker for follow to answers every hour so
# that no reply is missed.") – loaded in the Composio workbench by its own hourly scheduled run (HH:20), separate from posting:
#   exec(urllib.request.urlopen("https://raw.githubusercontent.com/preprashan-arch/prep-rashan-daily/main/reply_check.py?t=%d" % time.time()).read().decode())
#   output = json.dumps(sweep())           # -> {"unanswered": [...], "checked": {...}, "errors": [...]}
# It reads EVERY post of the last DAYS days on Instagram, Facebook and YouTube (+ Telegram discussion messages after OFFSET)
# and lists each viewer comment that has no reply from us. The run then replies to each one (reply_ig / reply_fb / reply_yt /
# reply_tg) and records it (boost.py replied). Never wrap the thread pools in contextlib.redirect_stdout (16 Nov 2026).
import time
import datetime as _dt, json as _json
from concurrent.futures import ThreadPoolExecutor as _TPE

RC_PAGE = "1465479556641770"; RC_IG_USER = "prep_rashan"; RC_YT_CHANNEL = "UCSIYewCD5ru2dFNBJ373IPQ"
RC_TG_CHAT = "@Prep_Rashan"; RC_TG_GROUP = -1004345307059

def _since(days): return (_dt.datetime.utcnow() - _dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")

def _ig_media(days):
    out, after, since = [], None, _since(days)
    for _ in range(15):
        qp = {"fields": "id,permalink,timestamp,comments_count", "limit": "100"}
        if after: qp["after"] = after
        r, e = proxy_execute("GET", "/me/media", "instagram", query_params=qp)
        if e or not isinstance(r, dict): raise RuntimeError(f"instagram media list: {str(e)[:200]}")
        d = r.get("data", []); out += d
        if not d or d[-1]["timestamp"] < since: break
        after = ((r.get("paging") or {}).get("cursors") or {}).get("after")
        if not after: break
    return [m for m in out if m["timestamp"] >= since]

def _rc_twice(read, posts, ex, pause=8):
    """owner, 2 Jan 2027 (proposal 7, "Yes"): a post that could not be read is read ONCE more, a little later, in the same run.
    -> (results in the order of posts, number of posts read a second time); still failing = its error stays in the result"""
    posts = list(posts); res = list(ex.map(read, posts)); bad = [i for i, x in enumerate(res) if x[1]]
    if bad:
        time.sleep(pause)
        for i, x in zip(bad, ex.map(read, [posts[i] for i in bad])): res[i] = x
    return res, len(bad)

def _is_us_ig(c): return c.get("username") == RC_IG_USER or (c.get("from") or {}).get("username") == RC_IG_USER

def _ig_comments(m):
    r, e = run_composio_tool("INSTAGRAM_GET_IG_MEDIA_COMMENTS", {"ig_media_id": m["id"], "fields": "id,text,username,from,timestamp,replies{id,username,from,text,timestamp}"})
    if e: return [], [f"instagram {m['id']}: {str(e)[:120]}"]
    cs = (r.get("data") or {}).get("data") or []
    out = []
    # Instagram lists replies inside a thread as top-level items too: a comment counts as answered when we replied after it
    # in its thread (under it, or under the comment it belongs to)
    threads = {}
    for c in cs:
        for x in ((c.get("replies") or {}).get("data") or []): threads[x["id"]] = c["id"]
    our_reply_times = {}
    for c in cs:
        reps = (c.get("replies") or {}).get("data") or []
        ts = [x.get("timestamp", "") for x in reps if _is_us_ig(x)]
        # replies' from/username can come back empty – look the reply up in the top-level list, which carries them
        for x in reps:
            top = next((y for y in cs if y["id"] == x["id"]), None)
            if top and _is_us_ig(top): ts.append(top.get("timestamp", ""))
        if ts: our_reply_times[c["id"]] = max(ts)
    for c in cs:
        if _is_us_ig(c): continue
        root = threads.get(c["id"], c["id"])
        if our_reply_times.get(c["id"], "") >= c.get("timestamp", "z") or our_reply_times.get(root, "") >= c.get("timestamp", "z"): continue
        out.append(dict(platform="instagram", post=m["id"], link=m.get("permalink"), comment_id=c["id"],
                        reply_to=root, user=(c.get("from") or {}).get("username") or c.get("username"),
                        text=c.get("text", ""), time=c.get("timestamp", "")))
    return out, []

def _rc_timed(fn, secs=20):
    """a read with a time limit, tried twice (2 Jan 2027: a Facebook list page never answered and the whole check waited)"""
    import threading
    for _ in range(2):
        box = {}
        def go(box=box):
            try: box["x"] = fn()
            except Exception as ex: box["x"] = ({}, str(ex) or "error")
        t = threading.Thread(target=go, daemon=True); t.start(); t.join(secs)
        if "x" in box and not box["x"][1]: return box["x"]
    return box.get("x") or ({}, f"no answer within {secs} s, tried twice")

def _rc_tool(slug, args, secs=20): return _rc_timed(lambda: run_composio_tool(slug, args), secs)

_FB_IN = "id,created_time,comments.limit(50){id,message,created_time,from,comments.limit(25){from,created_time}}"
def _fb_walk(read, days, pages):
    """Facebook ignores "after" here and gives the newest 100 again and again (found 2 Jan 2027: only about 4 of the 10 days were read).
    So the list is walked back by time: "until" = the time of the last item read"""
    got, until, since = {}, None, _since(days)
    for _ in range(pages):
        r, e = _rc_timed(lambda: read(until))
        if e: return got, [str(e)[:120]]
        d = r if isinstance(r, dict) else {}
        d = d["data"] if isinstance(d.get("data"), dict) else d
        it = d.get("data") or []; new = [x for x in it if x["id"] not in got]
        got.update({x["id"]: x for x in new})
        if not new or it[-1].get("created_time", "") < since: return got, []
        until = int(_dt.datetime.strptime(it[-1]["created_time"], "%Y-%m-%dT%H:%M:%S%z").timestamp()) + 1
    return got, [f"more than {pages} list pages, older posts not read"]

def _fb_all(days):
    """every post of the last days with its comments in ONE list read -> (number of posts, unanswered, errors, ids still to be read one by one)"""
    def posts(u):
        a = {"page_id": RC_PAGE, "limit": 50, "fields": _FB_IN}
        if u: a["until"] = str(u)
        return run_composio_tool("FACEBOOK_GET_PAGE_POSTS", a)
    def videos(u):
        q = {"limit": "100", "fields": "id,created_time,post_id,comments.limit(0).summary(true)"}
        if u: q["until"] = str(u)
        return proxy_execute("GET", f"/{RC_PAGE}/videos", "facebook", query_params=q)
    P, e1 = _fb_walk(posts, days, 40); V, e2 = _fb_walk(videos, days, 15); since = _since(days); out, single = [], []
    for p in P.values():
        cs = (p.get("comments") or {}).get("data") or []
        if len(cs) >= 50: single.append(p["id"]); continue
        out += _fb_open(p["id"], cs)
    seen = {x.split("_")[-1] for x in P}
    for v in V.values():
        n = ((v.get("comments") or {}).get("summary") or {}).get("total_count")
        if v.get("created_time", "") >= since and n != 0 and str(v.get("post_id", "")).split("_")[-1] not in seen: single.append(v["id"])
    return len(P), out, [f"facebook posts list: {x}" for x in e1] + [f"facebook videos list: {x}" for x in e2], single

def _fb_objects(days):
    """ids only, for workbench_helpers.py (fbobj)"""
    def ids(u):
        a = {"page_id": RC_PAGE, "limit": 100, "fields": "id,created_time"}
        if u: a["until"] = str(u)
        return run_composio_tool("FACEBOOK_GET_PAGE_POSTS", a)
    got, e = _fb_walk(ids, days, 20); return list(got), e

def _fb_open(pid, cs):
    out = []
    for c in cs:
        if (c.get("from") or {}).get("id") == RC_PAGE: continue
        if any((x.get("from") or {}).get("id") == RC_PAGE for x in (c.get("comments") or {}).get("data") or []): continue
        out.append(dict(platform="facebook", post=pid, link=f"https://www.facebook.com/{pid}", comment_id=c["id"], reply_to=c["id"],
                        user=(c.get("from") or {}).get("name"), text=c.get("message", ""), time=c.get("created_time", "")))
    return out

def _fb_comments(pid):
    r, e = run_composio_tool("FACEBOOK_GET_COMMENTS", {"object_id": pid, "fields": "id,message,created_time,from,comments{from,created_time}"})
    if e and "several Facebook Pages" in str(e):
        # 8 Dec 2026 17:24: the connection now manages several Pages – a bare video id must name our Page
        r, e = run_composio_tool("FACEBOOK_GET_COMMENTS", {"object_id": pid, "page_id": RC_PAGE,
                                                           "fields": "id,message,created_time,from,comments{from,created_time}"})
    if e:
        return [], ([] if "does not exist" in str(e) else [f"facebook {pid}: {str(e)[:120]}"])
    return _fb_open(pid, (r.get("data") or {}).get("data") or []), []

def _yt_threads(days):
    out, errs, token, since = [], [], None, _since(days)
    for _ in range(10):
        a = {"allThreadsRelatedToChannelId": RC_YT_CHANNEL, "part": "snippet,replies", "maxResults": 100}
        if token: a["pageToken"] = token
        # 22 Nov 2026: YouTube refuses some comment-thread pages at random ("Access forbidden") – the same call works
        # on a retry or with another page size, so try up to 4 times (100, 50, 50, 20) before calling it an error
        for mr in (100, 50, 50, 20):
            a["maxResults"] = mr
            r, e = run_composio_tool("YOUTUBE_LIST_COMMENT_THREADS", a)
            if not e: break
            time.sleep(2)
        if e: errs.append(f"youtube: {str(e)[:160]}"); break
        d = r.get("data") or {}
        for t in d.get("items", []):
            s = t["snippet"]["topLevelComment"]["snippet"]
            if s.get("publishedAt", "") < since: continue
            if (s.get("authorChannelId") or {}).get("value") == RC_YT_CHANNEL: continue
            reps = (t.get("replies") or {}).get("comments") or []
            if any((x["snippet"].get("authorChannelId") or {}).get("value") == RC_YT_CHANNEL for x in reps): continue
            out.append(dict(platform="youtube", post=s.get("videoId"), link=f"https://youtu.be/{s.get('videoId')}", comment_id=t["id"],
                            reply_to=t["snippet"]["topLevelComment"]["id"], user=s.get("authorDisplayName"),
                            text=s.get("textOriginal", ""), time=s.get("publishedAt", "")))
        token = d.get("nextPageToken")
        if not token: break
    return out, errs

TG_POLLS = {}      # owner 23 Nov 2026 02:21 ("Okay"): the latest state of every poll our bot sent (Mains vote poll) – sweep()["polls"]
def _tg(offset):
    r, e = run_composio_tool("TELEGRAM_GET_UPDATES", {"offset": offset, "allowed_updates": ["message", "poll"]})
    if e: return [], [f"telegram: {str(e)[:120]}"], offset
    rs = ((r.get("data") or {}).get("result") or [])
    out = []
    for u in rs:
        p = u.get("poll")
        if p:      # bots receive the new state of polls they sent: option texts with voter counts
            TG_POLLS[p.get("id")] = dict(question=p.get("question", ""), total=p.get("total_voter_count", 0),
                                         options=[(o.get("text", ""), o.get("voter_count", 0)) for o in p.get("options", [])])
            continue
        m = u.get("message") or {}
        if m.get("is_automatic_forward") or (m.get("sender_chat") or {}).get("username") == RC_TG_CHAT.lstrip("@"): continue
        if m.get("from", {}).get("is_bot"): continue
        out.append(dict(platform="telegram", post=(m.get("reply_to_message") or {}).get("message_id"), link=None,
                        comment_id=m.get("message_id"), reply_to=m.get("message_id"), chat=(m.get("chat") or {}).get("id"),
                        user=(m.get("from") or {}).get("username") or (m.get("from") or {}).get("first_name"),
                        text=m.get("text") or m.get("caption") or "", time=_dt.datetime.utcfromtimestamp(m.get("date", 0)).isoformat()))
    nxt = max([u["update_id"] for u in rs] + [offset - 1]) + 1
    return out, [], nxt

def sweep(days=10, tg_offset=None, youtube=True):
    """-> dict(unanswered=[...], checked={platform: count}, errors=[...], tg_next=offset)"""
    U, E, C = [], [], {}
    try:
        media = [m for m in _ig_media(days) if m.get("comments_count", 0) > 0]
        with _TPE(12) as ex: res = _rc_twice(_ig_comments, media, ex)[0]
        for o, e in res: U += o; E += e
        C["instagram_posts_with_comments"] = len(media)
    except Exception as ex: E.append(f"instagram: {ex}"[:200])
    n, o, e, ids = _fb_all(days); U += o; E += e
    with _TPE(4) as ex: res = _rc_twice(_fb_comments, ids, ex)[0]
    for o, e in res: U += o; E += e
    C["facebook_posts"] = n
    if youtube:
        o, e = _yt_threads(days); U += o; E += e; C["youtube_threads_unanswered"] = len(o)
    nxt = tg_offset
    if tg_offset is not None:
        o, e, nxt = _tg(tg_offset); U += o; E += e; C["telegram_messages"] = len(o)
    U.sort(key=lambda x: x.get("time", ""))
    return dict(unanswered=U, checked=C, errors=E, tg_next=nxt, polls=dict(TG_POLLS))

def reply_ig(comment_id, text):
    r, e = run_composio_tool("INSTAGRAM_POST_IG_COMMENT_REPLIES", {"ig_comment_id": comment_id, "message": text}); return e or (r.get("data") or {}).get("id")
def reply_fb(comment_id, text):
    r, e = run_composio_tool("FACEBOOK_CREATE_COMMENT", {"object_id": comment_id, "message": text}); return e or (r.get("data") or {}).get("id")
def reply_yt(parent_id, text):
    # 22 Nov 2026: the Composio tool YOUTUBE_REPLY_TO_COMMENT is gone (404 ToolNotFound) – the YouTube API directly
    r, e = proxy_execute("POST", "https://www.googleapis.com/youtube/v3/comments", "youtube", query_params={"part": "snippet"},
                         body={"snippet": {"parentId": parent_id, "textOriginal": text}})
    return e or (r or {}).get("id")
def reply_tg(chat, message_id, text):
    r, e = run_composio_tool("TELEGRAM_SEND_MESSAGE", {"chat_id": chat, "text": text, "reply_to_message_id": message_id})
    return e or ((r.get("data") or {}).get("result") or {}).get("message_id")
