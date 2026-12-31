# Prep-Rashan Step 5 poster – runs INSIDE the Composio remote workbench (uses its helpers run_composio_tool,
# proxy_execute, upload_local_file). It is published on the main branch of the public repo
# preprashan-arch/prep-rashan-daily (no secrets in it) and loaded with:
#   import urllib.request; exec(urllib.request.urlopen(URL).read().decode())
#   print(post("<file>", "<post id>", {"YT_PPT": "...", ...}))
# Every function returns a dict: {"status": "done"|"pending"|"error", ...}. "pending" = call again later with the
# returned "resume" value (Reels still processing). Approved captions come from the day's manifest unchanged.
import datetime as dt, hashlib, html, json, os, re, shutil, threading, time, urllib.request

RAWBASE = "https://raw.githubusercontent.com/preprashan-arch/prep-rashan-daily/"
PAGE_ID = "1465479556641770"; TG_CHAT = "@Prep_Rashan"; TG_LINK = "https://t.me/Prep_Rashan"
YT_CHANNEL = "https://www.youtube.com/channel/UCSIYewCD5ru2dFNBJ373IPQ"
_MAN = {}
MAN_TTL = 60          # owner's yes, 3 Dec 2026 15:01: the manifest is re-read for every post (a copy older than 60 s is
                      # never used) – on 3 Dec a 10:27 copy kept in the workbench made a re-cut clip fail "download checksum mismatch"

def manifest(file):
    t, m = _MAN.get(file, (0, None))
    if m is None or time.time() - t > MAN_TTL:
        m = json.loads(urllib.request.urlopen(RAWBASE + f"d/{file}/manifest.json?t={int(time.time())}", timeout=60).read())
        _MAN[file] = (time.time(), m)
    return m

def item(file, pid):
    x = next(x for x in manifest(file)["posts"] if x["id"] == pid)
    # owner, 14 Nov 2026 11:01: the Full MCQs with Explanations (Complete) video of editions from 13 Nov 2026 (owner 11:14: "from today itself") is uploaded the day
    # before (with its edition's Full MCQs video) private + publishAt = its own day 05:00 IST – same rule as run_due.exp_early_patch
    if x.get("platform") == "youtube" and x.get("kind_yt") == "complete" and x.get("deck") == "d2" and not x.get("publish_at") \
            and not file.startswith("Compilation_"):
        try: d = dt.datetime.strptime(file, "%d_%B_%Y").date()
        except ValueError: d = None
        if d and d >= dt.date(2026, 11, 13):
            ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
            x = dict(x, exp_early=True, privacyStatus="private",
                     publish_at=dt.datetime.combine(d + dt.timedelta(days=x["day"]), dt.time(5, 0), ist).isoformat(timespec="minutes"))
    return x

# Owner's standing rule (5 Nov 2026): the first line of EVERY post (captions and YouTube descriptions; not the Telegram
# link replies) is this standard line. Added here so it also reaches posts staged before the rule; never added twice.
STD_LINE = f"Telegram – Daily PDFs: {TG_LINK} | YouTube – Full Videos: {YT_CHANNEL}"

def with_std(text):
    # 8 Nov 2026 fix: Instagram/Facebook captions carry the links line as LINE 2 (hook first – owner's rule 5 Nov evening);
    # this used to add it again on top, so those posts showed the links line twice. Now it is added only when missing.
    text = (text or "").strip()
    # 9 Nov 2026 (owner): compilation posts carry "Telegram – Daily PDFs: …" + the direct video links instead of the channel
    # link – any line that already names the Telegram link means the post has its links line, so nothing is added
    return text if (STD_LINE in text or f"Telegram – Daily PDFs: {TG_LINK}" in text) else (STD_LINE + "\n\n" + text).strip()

def fill_links(text, links, x=None):
    """Owner's rule (4 Nov 2026): a YouTube link is given only once that video is actually on YouTube – a line whose video
    is not uploaded yet is left out (no channel link as a stand-in), and no 'GS-wise clips (Instagram)' line, so a post
    never carries several confusing links. The video link reaches Telegram as a reply once the video is up."""
    out = []
    for line in text.split("\n"):
        if "GS-wise clips (Instagram)" in line: continue
        miss = False
        keys = ["YT_PPT", "YT_MCQ", "YT_EXP", "YT_CON", "YT_MAINS", "TG_CDCA", "TG_CMCQ", "TG_CEXP"] + re.findall(r"\{(IMG_\d\d|TG_DCA)\}", line)
        for k in keys:   # TG_C*: the combined GS-1 to GS-4 PDFs (16 Nov 2026); IMG_NN / TG_DCA: the Concept Image posts (prompt v28, 16 Nov 2026)
            if "{" + k + "}" in line:
                if (links or {}).get(k): line = line.replace("{" + k + "}", links[k])
                else: miss = True
        if not miss: out.append(line)
    text = "\n".join(out)
    while "\n\n\n" in text: text = text.replace("\n\n\n", "\n\n")
    # 14 Nov 2026 fix: the post is passed in by the caller (x) – the shared _CUR global could hold ANOTHER post when several
    # posts are prepared at the same time, which gave 11 Shorts a "▶️ Video:" link to the wrong full video
    return direct(with_std(text), x if x is not None else _CUR.get("x"), links)

# ---- owner's rule (9 Nov 2026, "always make it a rule"): ANY link posted under any content opens that content directly –
# a video link opens the video (never the channel page), a PDF link opens the PDF (the Telegram message), and so on.
# The standard links line (channel links) stays (owner 9 Nov 2026 16:22) and the post's own content links are added under
# it (links: YT_PPT/YT_MCQ/YT_EXP, TG_DCA/TG_MCQ/TG_EXP, TG_COMP from run_due.content_links); a content link is added only
# once that content is posted.
import re as _re
_CUR = {}
_YT_CH = "https://www.youtube.com/channel/UCSIYewCD5ru2dFNBJ373IPQ"
def direct(text, x, links):
    if not x: return text
    links = links or {}; d = x.get("deck"); pl = x["platform"]
    pdf = links.get({"ppt": "TG_DCA", "top": "TG_DCA", "d1": "TG_MCQ", "d2": "TG_EXP", "comp": "TG_COMP"}.get(d, ""))
    if x.get("kind_yt") == "comp" or str(x.get("id", "")).startswith("c"): pdf = links.get("TG_COMP")   # compilation posts carry deck ppt/d1/d2 (10 Nov 2026)
    vid = None if d == "comp" else links.get({"ppt": "YT_PPT", "d1": "YT_MCQ", "d2": "YT_EXP"}.get(d, ""))
    if pl == "telegram" and x.get("kind") == "pdf": pdf = None              # the post IS the PDF
    if pl == "youtube" and x.get("kind_yt") in ("complete", "comp"): vid = None   # the post IS the video
    # owner 9 Nov 2026 16:22: "keep this as a rule beyond the link" – the standard links line (Telegram channel | YouTube
    # channel) STAYS as it is, and the post's own content links are added right under it (each opens the video / the PDF)
    own = _re.search(r"Full (?:video|lecture): (https://youtu\.be/[\w-]{11})", text)
    if own and vid and vid != own.group(1): vid = None    # 14 Nov 2026: a Short's own full video is already linked – never a second, different one
    add = [f"▶️ Video: {vid}"] if vid and vid not in text else []
    add += [f"📥 PDF: {pdf}"] if pdf and pdf not in text else []
    if not add: return text
    L = text.split("\n")
    k = next((n for n, l in enumerate(L) if l.startswith("Telegram – Daily PDFs:") or l.startswith("Telegram – PDFs:")), None)
    if k is None: return text
    L.insert(k + 1, " | ".join(add))
    text = "\n".join(L)
    return text

def fetch(entry, d="/tmp/pr"):
    os.makedirs(d, exist_ok=True); out = os.path.join(d, entry["name"])
    md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
    if os.path.exists(out) and (not entry.get("md5") or md5(out) == entry["md5"]): return out
    with open(out, "wb") as fh:
        for u in entry["urls"]:
            with urllib.request.urlopen(u, timeout=170) as r: shutil.copyfileobj(r, fh, 1 << 20)
    if entry.get("md5"): assert md5(out) == entry["md5"], "download checksum mismatch"
    return out

def s3key(entry):
    up, err = upload_local_file(fetch(entry))
    if err: raise RuntimeError(f"upload failed: {err}")
    return up["s3key"]

def _ok(res, err):
    if err: raise RuntimeError(str(err)[:500])
    return res

def _ig(method, path, body=None):
    r, e = proxy_execute(method, path, "instagram", body=body) if body is not None else proxy_execute(method, path, "instagram")
    if e: raise RuntimeError(f"instagram {path}: {str(e)[:400]}")
    if isinstance(r, dict) and "error" in r: raise RuntimeError(f"instagram {path}: {r['error']}")
    return r

IG_STATUS_S, IG_STATUS_TRIES = 40, 3

def _ig_status(cid):
    """status_code of a container; None = no answer after all tries (owner's yes, 30 Dec 2026, point 11: a refused or silent status
    request is asked again, up to 3 times, 40 seconds each – two Stories were late on 30 Dec). Only this READ is repeated, never the
    publish request. Refused in every try -> raised as before, with the container id."""
    last = None
    for k in range(IG_STATUS_TRIES):
        box = {}
        def ask(box=box):
            try: box["st"] = _ig("GET", f"/{cid}?fields=status_code,status").get("status_code")
            except Exception as e: box["err"] = e
        th = threading.Thread(target=ask, daemon=True); th.start(); th.join(IG_STATUS_S)
        if "st" in box: return box["st"]
        last = box.get("err")                      # None = silent: this try is given up, a late answer is ignored
        if last is not None and k + 1 < IG_STATUS_TRIES: time.sleep(5)
    if last is not None: raise RuntimeError(f"instagram container {cid}: status refused {IG_STATUS_TRIES} times – {str(last)[:300]}")
    return None

def _ig_wait(cid, seconds):
    t0 = time.time()
    while time.time() - t0 < seconds:
        st = _ig_status(cid)
        if st is None: return False                # silent three times: pending + resume, the finished file is not made again
        if st == "FINISHED": return True
        if st in ("ERROR", "EXPIRED"): raise RuntimeError(f"instagram container {cid} {st}")
        time.sleep(5)
    return False

def _ig_publish(cid):
    for i in range(6):
        try:
            mid = _ig("POST", "/me/media_publish", {"creation_id": cid})["id"]; break
        except RuntimeError as e:
            if "9007" in str(e) or "not ready" in str(e).lower(): time.sleep(5); continue
            raise
    else: raise RuntimeError("instagram: media not ready")
    link = _ig("GET", f"/{mid}?fields=permalink").get("permalink")
    return {"status": "done", "id": mid, "url": link}

def ig_carousel(x, links, dry=False):
    kids = [_ig("POST", "/me/media", {"image_url": e["urls"][0], "is_carousel_item": True})["id"] for e in x["urls"]]
    for k in kids: _ig_wait(k, 60)
    cid = _ig("POST", "/me/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": fill_links(x["caption"], links, x)})["id"]
    ok = _ig_wait(cid, 60)
    if dry: return {"status": "dry", "container": cid, "finished": ok, "children": len(kids)}
    return _ig_publish(cid)

def ig_reel(x, links, resume=None, dry=False):
    body = {"media_type": "REELS", "video_url": x["urls"][0]["urls"][0], "caption": fill_links(x["caption"], links, x), "share_to_feed": True}
    # hook cover (P2, Option A 14 Nov 2026) – the question → answer pairs; the Concept Reels too (owner 16 Nov 2026 14:18)
    if (x.get("tag") in ("pair", "concept") or x.get("ig_cover")) and x.get("thumb_url"): body["cover_url"] = x["thumb_url"]   # ig_cover: weekly revision Reels (owner 23 Nov 2026 12:49)
    # never a Reel without its cover (owner, 2 Dec 2026 13:17 – "Should never happen again"; prompt v122): a staged cover whose
    # link does not open (e.g. media cleared before a re-post) stops the post – rebuild it with step5_publish/cover_fix.py
    if not resume and (x.get("cover") or body.get("cover_url")) and not _cover_ok(x.get("thumb_url")):
        return {"status": "error", "error": f"COVER_MISSING: the cover of {x.get('id')} does not open ({x.get('thumb_url')}) – not posted; "
                                            f"run: python3 step5_publish/cover_fix.py {x.get('_file')} {x.get('id')}, then post again"}
    cid = resume or _ig("POST", "/me/media", body)["id"]
    if not _ig_wait(cid, 140): return {"status": "pending", "resume": cid}
    if dry: return {"status": "dry", "container": cid, "finished": True}
    return _ig_publish(cid)

def fb_carousel(x, links):
    res = _ok(*run_composio_tool("FACEBOOK_CREATE_MULTI_PHOTO_POST", {"page_id": PAGE_ID, "photo_urls": [e["urls"][0] for e in x["urls"]],
                                                                    "message": fill_links(x["caption"], links, x)}))
    pid = json.dumps(res); m = re.search(r'"(?:post_)?id"\s*:\s*"(\d+_\d+)"', pid)
    post_id = m.group(1) if m else None
    return {"status": "done", "id": post_id, "url": f"https://www.facebook.com/{post_id}" if post_id else None, "raw": pid[:300]}

def fb_video(x, links):
    e = x["urls"][0]
    args = {"page_id": PAGE_ID, "title": x.get("title", "")[:250], "description": fill_links(x["caption"], links, x)}
    if len(e["urls"]) == 1: args["file_url"] = e["urls"][0]
    else: args["video"] = {"name": e["name"], "mimetype": "video/mp4", "s3key": s3key(e)}
    res = _ok(*run_composio_tool("FACEBOOK_CREATE_VIDEO_POST", args)); s = json.dumps(res)
    m = re.search(r'"id"\s*:\s*"(\d+)"', s); vid = m.group(1) if m else None
    return {"status": "done", "id": vid, "url": f"https://www.facebook.com/{PAGE_ID}/videos/{vid}" if vid else None, "raw": s[:300]}

def fb_photo(x, links, published=True):
    """prompt v28 (owner 16 Nov 2026 – "Post as pic as well as Facebook allows images"): the Concept Image as a Facebook photo
    post; published=False = an unpublished Page photo (for the Page Story)"""
    args = {"page_id": PAGE_ID, "url": x["urls"][0]["urls"][0]}
    k = f"IMG_{int(x['img']):02d}" if x.get("img") else None
    if published and k and not (links or {}).get(k) and x.get("_file"):
        # the Telegram image post usually goes out in the same run, after the links were read – look its link up in the record
        try:
            st = json.loads(urllib.request.urlopen(RAWBASE + f"main/state/{x['_file']}.json?t={int(time.time())}", timeout=60).read())
            tid = next((p["id"] for p in manifest(x["_file"])["posts"] if p.get("tag") == "conceptimg" and p["platform"] == "telegram"
                        and p.get("img") == x["img"]), None)
            u = (st.get("posts", {}).get(tid) or {}).get("url") if tid else None
            if u: links = dict(links or {}, **{k: u})
        except Exception: pass
    if published: args["message"] = fill_links(x["caption"], links, x)
    else: args["published"] = False
    res = _ok(*run_composio_tool("FACEBOOK_CREATE_PHOTO_POST", args)); s = json.dumps(res)
    m = re.search(r'"post_id"\s*:\s*"(\d+_\d+)"', s); ph = re.search(r'"id"\s*:\s*"(\d+)"', s)
    post_id = m.group(1) if m else None
    return {"status": "done", "id": post_id or (ph.group(1) if ph else None), "photo_id": ph.group(1) if ph else None,
            "url": f"https://www.facebook.com/{post_id}" if post_id else None, "raw": s[:300]}

def fb_story(x):
    """prompt v28 (owner 16 Nov 2026, Facebook Story: "Sure"): the Concept Image alone on the Page's Story – an unpublished Page
    photo first, then FACEBOOK_PUBLISH_PAGE_PHOTO_STORY with its photo id"""
    ph = fb_photo(x, None, published=False)
    if not ph.get("photo_id"): raise RuntimeError(f"facebook story: no photo id ({ph.get('raw', '')[:200]})")
    res = _ok(*run_composio_tool("FACEBOOK_PUBLISH_PAGE_PHOTO_STORY", {"page_id": PAGE_ID, "photo_id": ph["photo_id"]})); s = json.dumps(res)
    m = re.search(r'"(?:post_id|id)"\s*:\s*"([\d_]+)"', s)
    return {"status": "done", "id": m.group(1) if m else ph["photo_id"], "url": None, "raw": s[:300]}

def reshare(c, dry=False):
    """owner's yes, 10 Nov 2026: on a day without a new edition re-share one of the week's best Reels on Instagram AND Facebook
    (c = one candidate from reshare.py plan: ig_id, caption, title). The video Instagram already holds is posted again."""
    src = _ig("GET", f"/{c['ig_id']}?fields=media_url,media_type").get("media_url")
    if not src: raise RuntimeError(f"instagram {c['ig_id']}: no media_url")
    if dry: return {"status": "dry", "media_url": src[:80]}
    cid = _ig("POST", "/me/media", {"media_type": "REELS", "video_url": src, "caption": c["caption"], "share_to_feed": True})["id"]
    ig = _ig_publish(cid) if _ig_wait(cid, 140) else {"status": "pending", "resume": cid}
    try:
        res = _ok(*run_composio_tool("FACEBOOK_CREATE_VIDEO_POST", {"page_id": PAGE_ID, "title": c.get("title", "")[:250],
                                                                    "description": c["caption"], "file_url": src}))
        m = re.search(r'"id"\s*:\s*"(\d+)"', json.dumps(res)); vid = m.group(1) if m else None
        fb = {"status": "done", "id": vid, "url": f"https://www.facebook.com/{PAGE_ID}/videos/{vid}" if vid else None}
    except Exception as e: fb = {"status": "error", "error": str(e)[:300]}
    return {"ig": ig, "fb": fb, "source": c["ig_id"]}

def story(ig_id, src=None, dry=False):
    """owner's yes, 12 Nov 2026: one Instagram Story a day at 7 PM – the day's best-performing Reel (most views so far)
    shared to Stories. The video Instagram already holds is posted again as a Story (Stories carry no caption)."""
    # 12 Nov 2026: Instagram refuses its own CDN media_url for Stories (container ERROR) – pass our file's URL (src)
    src = src or _ig("GET", f"/{ig_id}?fields=media_url,media_type").get("media_url")
    if not src: raise RuntimeError(f"instagram {ig_id}: no media_url")
    if dry: return {"status": "dry", "media_url": src[:80]}
    cid = _ig("POST", "/me/media", {"media_type": "STORIES", "video_url": src})["id"]
    r = _ig_publish(cid) if _ig_wait(cid, 140) else {"status": "pending", "resume": cid}
    return dict(r, source=ig_id)

def tg_html(text):
    parts = re.split(r"(</?b>)", text)
    return "".join(p if p in ("<b>", "</b>") else html.escape(p, quote=False) for p in parts)

def tg_pdf(x, links):
    res = _ok(*run_composio_tool("TELEGRAM_SEND_DOCUMENT", {"chat_id": TG_CHAT, "document": x["urls"][0]["urls"][0],
                                                          "caption": tg_html(fill_links(x["caption"], links, x)), "parse_mode": "HTML"}))
    s = json.dumps(res); m = re.search(r'"message_id"\s*:\s*(\d+)', s); mid = int(m.group(1)) if m else None
    return {"status": "done", "id": mid, "url": f"{TG_LINK}/{mid}" if mid else None}

def _fb_copies(x):
    """Facebook's copies of the picture (largest first, then the 960-wide one): an UNPUBLISHED Page photo of our own file –
    nothing appears on the Page – used only when Telegram refuses our link"""
    r = fb_photo(x, None, published=False); ph = r.get("photo_id") or r.get("id")
    g, e = proxy_execute("GET", f"/{ph}", "facebook", query_params={"fields": "images"})
    imgs = sorted((g or {}).get("images") or [], key=lambda i: -int(i.get("width") or 0))
    big = [i["source"] for i in imgs if int(i.get("width") or 0) <= 2048][:1]
    mid = [i["source"] for i in imgs if int(i.get("width") or 0) == 960]
    return [(u, w) for u, w in [(big[0] if big else None, "largest"), (mid[0] if mid else None, "960 wide")] if u]

def tg_photo(x, caption):
    """owner, 19 Nov 2026 00:24 – choice A: our own full-quality link first, once more with a fresh link, and only if Telegram
    still refuses, Facebook's copy of the same picture (automatic; the result carries a note for the hourly update)"""
    url = x["urls"][0]["urls"][0]; errs = []
    args = {"chat_id": TG_CHAT, "caption": caption, "parse_mode": "HTML"}
    for u in (url, url + ("&" if "?" in url else "?") + f"v={int(time.time())}"):
        r, e = run_composio_tool("TELEGRAM_SEND_PHOTO", dict(args, photo=u))
        if not e: return r, None
        errs.append(str(e)[:160])
        if not re.search(r"URL content|wrong file|failed to get|fetch", str(e), re.I): raise RuntimeError(str(e)[:500])
        time.sleep(5)
    for u, w in _fb_copies(x):
        r, e = run_composio_tool("TELEGRAM_SEND_PHOTO", dict(args, photo=u))
        if not e: return r, f"Telegram refused our link twice – sent Facebook's copy ({w})"
        errs.append(str(e)[:160])
    raise RuntimeError("Telegram refused the picture (own link twice, Facebook copy too): " + " | ".join(errs))

def tg_pair(x, links):
    """owner, 14 Nov 2026 07:43: the hourly MCQ → answer pairs on Telegram – the slide as a photo with its caption (links line
    + the post's own Video | PDF links, added by fill_links/direct); under the question an anonymous regular poll a/b/c/d"""
    if poll_first(x): return tg_poll_first(x, links)
    res, note = tg_photo(x, tg_html(fill_links(x["caption"], links, x)))
    m = re.search(r'"message_id"\s*:\s*(\d+)', json.dumps(res)); mid = int(m.group(1)) if m else None
    out = {"status": "done", "id": mid, "url": f"{TG_LINK}/{mid}" if mid else None, **({"note": note} if note else {})}
    if x.get("poll"):
        try:
            P = x["poll"]; quiz = P.get("type") == "quiz"           # owner 15 Nov 2026: quiz mode – the answer shows on voting
            pr = _ok(*run_composio_tool("TELEGRAM_SEND_POLL", {"chat_id": TG_CHAT, "question": P["question"], "options": P["options"],
                                                             "type": "quiz" if quiz else "regular", "is_anonymous": True,
                                                             **({"correct_option_id": P["correct_option_id"]} if quiz else {}),
                                                             **({"explanation": P["explanation"]} if quiz and P.get("explanation") else {}),
                                                             **({"reply_to_message_id": mid} if mid else {})}))
            pm = re.search(r'"message_id"\s*:\s*(\d+)', json.dumps(pr)); out["poll"] = int(pm.group(1)) if pm else "sent"
        except Exception as e: out["poll"] = f"error: {str(e)[:200]}"      # the photo is out – the poll is noted, not retried twice
    return out

def poll_first(x):
    """owner, 3 Dec 2026 22:27 – "All Yes" (growth fix 1, zero Mains votes): the 3 PM Telegram Mains poll goes out FIRST, above the
    question picture (the 4:30 PM '30 minutes left' reminder is mains_remind.py)"""
    return x.get("platform") == "telegram" and x.get("tag") == "mains" and x.get("kind_mains") == "pm" and bool(x.get("poll"))

def tg_poll_first(x, links):
    P = x["poll"]
    pr = _ok(*run_composio_tool("TELEGRAM_SEND_POLL", {"chat_id": TG_CHAT, "question": P["question"], "options": P["options"],
                                                     "type": "regular", "is_anonymous": True}))
    pm = re.search(r'"message_id"\s*:\s*(\d+)', json.dumps(pr)); pid = int(pm.group(1)) if pm else None
    cap = re.sub(r"or vote in the poll below\.", "or vote in the poll just above.", x["caption"])
    res, note = tg_photo(x, tg_html(fill_links(cap, links, x)))
    m = re.search(r'"message_id"\s*:\s*(\d+)', json.dumps(res)); mid = int(m.group(1)) if m else None
    return {"status": "done", "id": mid, "url": f"{TG_LINK}/{mid}" if mid else None, "poll": pid or "sent", "poll_first": True,
            **({"note": note} if note else {})}

def tg_links(reply_to, text):
    res = _ok(*run_composio_tool("TELEGRAM_SEND_MESSAGE", {"chat_id": TG_CHAT, "text": text, "reply_to_message_id": reply_to,
                                                         "disable_web_page_preview": False}))
    m = re.search(r'"message_id"\s*:\s*(\d+)', json.dumps(res)); return {"status": "done", "id": int(m.group(1)) if m else None}

def yt_prepare(x):
    """stage the video (and thumbnail) for YouTube; the upload itself is one direct tool call (can exceed a cell)"""
    return {"status": "prepared", "s3key": s3key(x["urls"][0]), "name": x["urls"][0]["name"],
            "thumb_url": x.get("thumb_url")}

def yt_privacy(x):
    """morning Shorts (owner 13 Nov 2026): uploaded private with publish_at = their slot; once that moment has passed
    (e.g. a quota refusal rolled them to the next day's batch) they go up public straight away"""
    if x.get("publish_at"):
        return "private" if dt.datetime.fromisoformat(x["publish_at"]) > dt.datetime.now(dt.timezone.utc) else "public"
    return x["privacyStatus"]

def yt_args(x, links, prep):
    return {"title": x["title"], "description": fill_links(x["description"], links, x), "tags": x["tags"], "categoryId": x["categoryId"],
            "privacyStatus": yt_privacy(x), "videoFile": {"name": prep["name"], "mimetype": "video/mp4", "s3key": prep["s3key"]}}

def yt_lang(vid):
    """owner's yes (13 Nov 2026, step 4 "Fix the language setting to Hindi on every video"): the upload tool has no language
    fields, so after every upload set video language + audio language to Hindi (hi). Reads the snippet and writes it back
    unchanged (title, description, tags, category) + the two language fields. Returns (defaultLanguage, defaultAudioLanguage)."""
    r, e = proxy_execute("GET", "/videos", "youtube", query_params={"part": "snippet", "id": vid})
    if e: raise RuntimeError(f"read snippet: {str(e)[:200]}")
    items = (r.get("data", r) if isinstance(r, dict) else {}).get("items") or []
    if not items: raise RuntimeError(f"video {vid} not found")
    sn = items[0]["snippet"]
    if sn.get("defaultLanguage") == "hi" and sn.get("defaultAudioLanguage") == "hi": return ("hi", "hi")
    body = {k: sn[k] for k in ("title", "description", "categoryId", "tags") if sn.get(k)}
    body.update(defaultLanguage="hi", defaultAudioLanguage="hi")
    r, e = proxy_execute("PUT", "/videos", "youtube", query_params={"part": "snippet"}, body={"id": vid, "snippet": body})
    if e: raise RuntimeError(f"set language: {str(e)[:300]}")
    out = (r.get("data", r) if isinstance(r, dict) else {}).get("snippet") or {}
    if out.get("description", "") != body.get("description", "") or out.get("title") != body["title"]:
        raise RuntimeError("language update changed the title/description – check the video by hand")
    return (out.get("defaultLanguage"), out.get("defaultAudioLanguage"))

def yt_schedule(vid, publish_at):
    """set publishAt on a private upload (the upload tool has no such field): read the video's status, write it back
    unchanged + publishAt (a status update without a field would clear it). Returns the new status or raises."""
    when = dt.datetime.fromisoformat(publish_at).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    r, e = proxy_execute("GET", "/videos", "youtube", query_params={"part": "status", "id": vid})
    if e: raise RuntimeError(f"read status: {str(e)[:200]}")
    items = (r.get("data", r) if isinstance(r, dict) else {}).get("items") or []
    if not items: raise RuntimeError(f"video {vid} not found")
    st = {k: v for k, v in items[0]["status"].items() if k in ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")}
    st.update(privacyStatus="private", publishAt=when)
    r, e = proxy_execute("PUT", "/videos", "youtube", query_params={"part": "status"}, body={"id": vid, "status": st})
    if e: raise RuntimeError(f"set publishAt: {str(e)[:300]}")
    return (r.get("data", r) if isinstance(r, dict) else {}).get("status")

def yt_processing(vids):
    """owner's yes (29 Nov 2026 00:52, proposal 2): an upload is recorded "done" only after YouTube's processing reports
    succeeded. -> {video id: "succeeded" | "processing" | "failed: <reason>" | "missing"} (videos.list, 1 unit per 50 ids)"""
    ids = [vids] if isinstance(vids, str) else list(vids); out = {}
    for k in range(0, len(ids), 50):
        part = ids[k:k + 50]
        r, e = proxy_execute("GET", "/videos", "youtube", query_params={"part": "status,processingDetails", "id": ",".join(part)})
        if e: raise RuntimeError(f"read processing: {str(e)[:200]}")
        for it in (r.get("data", r) if isinstance(r, dict) else {}).get("items") or []:
            st, pd = it.get("status") or {}, it.get("processingDetails") or {}
            ps, us = pd.get("processingStatus"), st.get("uploadStatus")
            if ps in ("failed", "terminated") or us in ("failed", "rejected", "deleted"):
                why = pd.get("processingFailureReason") or st.get("failureReason") or st.get("rejectionReason") or ""
                out[it["id"]] = f"failed: {ps or us} {why}".strip()
            elif ps == "succeeded" or (us == "processed" and not ps): out[it["id"]] = "succeeded"
            else: out[it["id"]] = "processing"
        for v in part: out.setdefault(v, "missing")
    return out

def _head(u):
    r = urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=60)
    return r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length")

def _cover_ok(u):
    """the cover link opens an image (owner, 2 Dec 2026 – never a Reel without its cover)"""
    if not u: return False
    for _ in range(2):
        try:
            s, ct, _len = _head(u)
            if s == 200 and (ct or "").startswith("image"): return True
        except Exception: time.sleep(3)
    return False

def post(file, pid, links=None, resume=None, dry=False):
    """dry=True: everything except making it public (Instagram containers are created but not published;
    Facebook/Telegram/YouTube only check that the files can be fetched)"""
    x = dict(item(file, pid), _file=file); _CUR["x"] = x
    try:
        if dry and x["platform"] in ("facebook", "telegram"):
            return {"status": "dry", "files": [_head(e["urls"][0]) for e in x["urls"]], "text": fill_links(x.get("caption", ""), links, x)[:120]}
        if dry and x["platform"] == "youtube":
            return {"status": "dry", "files": [_head(u) for u in x["urls"][0]["urls"]], "title": x["title"]}
        if x["platform"] == "instagram":
            if x["kind"] == "story":          # prompt v28: the Concept Image Story (our own 1080 × 1920 file)
                r = story(None, x["urls"][0]["urls"][0], dry) if not resume else (_ig_publish(resume) if _ig_wait(resume, 140) else {"status": "pending", "resume": resume})
                return r
            return ig_carousel(x, links, dry) if x["kind"] == "carousel" else ig_reel(x, links, resume, dry)
        if x["platform"] == "facebook":
            if x["kind"] == "photo": return fb_photo(x, links)       # prompt v28: Concept Image photo posts
            if x["kind"] == "story": return fb_story(x)              # prompt v28: Concept Image Page Story
            return fb_carousel(x, links) if x["kind"] == "carousel" else fb_video(x, links)
        if x["platform"] == "telegram": return tg_pair(x, links) if x.get("tag") in ("pair", "concept", "conceptimg", "mains", "answers") else tg_pdf(x, links)   # concept: the DCA page photo (plan v2, 16 Nov 2026); conceptimg: the Concept Image (v28)
        if x["platform"] == "youtube":
            prep = yt_prepare(x); return {"status": "prepared", "prep": prep, "args": yt_args(x, links, prep)}
        return {"status": "error", "error": f"platform {x['platform']} not enabled"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:600]}
