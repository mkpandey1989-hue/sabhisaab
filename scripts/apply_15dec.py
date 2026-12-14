#!/usr/bin/env python3
# =====================================================================================================
#  FIX 15 DEC 2026 (Claude, owner: "sab pending ek saath") - Nifty + Delta. STRATEGY / SETTING / ORDER KUCH NAHI BADALTA.
#  Sirf jhoothe alarm + faltu sandesh:
#   D3 Delta: "🚨 ORDER ... 20s se khula" jhootha - owner ka niyam 30s khada-limit hai. Ab alarm limit_wait + 10 sec ke baad hi.
#   D4 Delta: "✅ TRADE NIYAM JAANCH: sab niyam ke andar" har trade par Telegram (72 baar/5 din) -> sirf log/app; TOOTA ho tab hi Telegram.
#   D5 Delta: "📱 DELTA APP ab Cloudflare se" har start par -> din mein ek baar.
#   N3 Nifty: "🚨 PRO INVARIANT: legs ki ginti ghati" jhootha (niyam se ek leg band hona) -> sirf audit log, Telegram nahi.
#   N4 Nifty: "✅ RULE AUDIT: trade niyam ke andar" -> sirf log; galti ho tab hi Telegram.
#   N5 Nifty: TG LOG sandesh "15 din" -> "30 din" (asal mein 30 din rakhta hai).
#   D6 Delta DOCTOR: server 502 / net toota (pal bhar, bot khud dobara) din mein 5 baar se kam = Telegram nahi, sirf GitHub log.
#   D7 Delta DOCTOR: 'insufficient_commission' = wallet mein paisa kam -> saaf batata hai Delta app mein paisa daalo (pehle 'code galti').
#   D8/N7 Chowkidar ke 'Password reset' button (2 baar pakka) se Delta / Nifty+chart ka naya password unki apni chat mein.
#   D9 Delta Telegram: chhoti khabar hubahu dohri 10 min mein ek + ghante mein max 40 (ban se bachao); zaroori kabhi nahi rukti.
#   N6 Nifty app: 20 galat password par SAB ke liye 15 min lock hata (hamlavar aapko bahar na kar sake); har IP ka 5-galat lock waisa hi.
#  Restart: khula trade / Nifty market ho to NAHI - Chowkidar 5.3 ko line mein deta hai, safe hote hi wo karega.
#  Chalana: python3 apply_15dec.py [--check | --quiet | --rollback | --install-cron]   Backup: ~/backups/fix15dec/
# =====================================================================================================
import os, sys, time, shutil, subprocess, glob, datetime

H = os.environ.get("FIX15_HOME", os.environ.get("FIX14_HOME", "/home/ubuntu"))   # test ke liye badal sakte
BK = os.path.join(H, "backups", "fix15dec")
ARGS = set(a for a in sys.argv[1:])
CHECK = "--check" in ARGS
QUIET = "--quiet" in ARGS
NORESTART = "--no-restart" in ARGS or QUIET
ME = os.path.abspath(__file__)
LOG = os.path.join(H, "fix15dec.log")


def say(m, force=False):
    if force or not QUIET:
        print(m, flush=True)
    try:
        with open(LOG, "a") as f:
            f.write(time.strftime("%F %T ") + m + "\n")
    except Exception:
        pass


def sh(c, t=60):
    try:
        r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return 1, str(e)


NIFTY = os.path.join(H, "nifty_option_LIVE.py")
DLIVE = os.path.join(H, "deltabot", "delta_btc_LIVE.py")
DPRO = os.path.join(H, "deltabot", "delta_pro.py")
CMAINT = os.path.join(H, "nifty_chart", "chart_maint.sh")

# (id, file, marker, old, new)  - old EXACT ek hi baar milna chahiye, warna wo patch nahi lagta (file badal gayi = Claude ko batao)
P = []

P.append(("D3", DPRO, "FIX15DEC-D3",
"""        if age > HARD["order_urgent_s"] and o["warn"] < 2:""",
"""        if age > max(HARD["order_urgent_s"], float(RT.get("limit_wait", 30) or 30) + 10) and o["warn"] < 2:   # FIX15DEC-D3: 30s khada-limit ke beech nahi"""))

P.append(("D4", DPRO, "FIX15DEC-D4",
"""        eng.tg.send_quiet(("✅ TRADE NIYAM JAANCH: sab niyam ke andar" if not bad else "🚨 TRADE NIYAM TOOTA: " + "; ".join(bad))
                          + (f" | exit SL se {gap:.4g} neeche/upar (slippage)" if gap else ""))""",
"""        _m15 = (("✅ TRADE NIYAM JAANCH: sab niyam ke andar" if not bad else "🚨 TRADE NIYAM TOOTA: " + "; ".join(bad))
                + (f" | exit SL se {gap:.4g} neeche/upar (slippage)" if gap else ""))
        if bad: eng.tg.send_quiet(_m15)                    # FIX15DEC-D4: sab theek = sirf log (Telegram spam/ban nahi)
        else: _log(_m15)"""))

P.append(("D5", DPRO, "FIX15DEC-D5",
"""            eng.tg.send_quiet(f"📱 DELTA APP ab Cloudflare (https) se: https://{host}/app")""",
"""            if first("appurl" + time.strftime("%Y%m%d")):   # FIX15DEC-D5: din mein ek baar
                eng.tg.send_quiet(f"📱 DELTA APP ab Cloudflare (https) se: https://{host}/app")"""))

P.append(("N3", NIFTY, "FIX15DEC-N3",
"""            if len(eng.legs) < inv.get("legs", 0): eng.tg.send("🚨 PRO INVARIANT: legs ki ginti ghati - 'diag' bhejo!")""",
"""            if len(eng.legs) < inv.get("legs", 0): _pro_audit("INV_LEGS", {"from": inv.get("legs", 0), "to": len(eng.legs)})   # FIX15DEC-N3: niyam se leg band = alarm nahi"""))

P.append(("N4", NIFTY, "FIX15DEC-N4",
"""        eng.tg.send_quiet(("✅ RULE AUDIT: trade niyam ke andar" if not bad else "⚠️ RULE AUDIT: " + " | ".join(bad)) + f" | adherence {sc_}/100")""",
"""        if bad: eng.tg.send_quiet("⚠️ RULE AUDIT: " + " | ".join(bad) + f" | adherence {sc_}/100")   # FIX15DEC-N4: sab theek = Telegram nahi"""))

P.append(("N5", NIFTY, "FIX15DEC-N5",
"""GitHub branch tg-logs/tglog/nifty (15 din, secrets hataye)""",
"""GitHub branch tg-logs/tglog/nifty (30 din, secrets hataye; FIX15DEC-N5)"""))

P.append(("N6", NIFTY, "FIX15DEC-N6",
"""            _LOGIN_FAIL[ip] = (n, now + 900 if n >= 5 else 0); _LOGIN_FAIL["*"] = (g, now + 900 if g >= 20 else 0)""",
"""            _LOGIN_FAIL[ip] = (n, now + 900 if n >= 5 else 0); _LOGIN_FAIL["*"] = (g, 0)   # FIX15DEC-N6: sab-ke-liye lock nahi"""))

P.append(("D6", DPRO, "FIX15DEC-D6",
'        if t - d["said"] > 3600:\n            d["said"] = t\n            msg = (f"🩺 DOCTOR: {d[\'txt\']} ({d[\'n\']} baar aaj)\\n{line[:160]}\\n"\n                   + (f"✅ khud ilaaj: {d[\'fix\']}" if d["fix"] else\n                      "ℹ️ khud theek karne layak nahi (code/Delta) - GitHub log par gaya. Claude ko \'doctor\' report bhejo."))\n            try: _tgl().add("DOCTOR", msg.replace("\\n", " | "))\n            except Exception: pass\n            H = [x for x in RT.get("doc_tg", []) if t - x < 3600]\n            if len(H) < DOC_TG_HOUR and name not in ("http4",) or d["fix"]:\n                try: eng.tg.send_quiet(msg); H.append(t)\n                except Exception: pass\n            RT["doc_tg"] = H\n',
'        _quiet15 = name in ("http5", "net") and d["n"] < 5          # FIX15DEC-D6: Delta server 502 / net toota pal bhar = khud dobara;\n        if _quiet15:                                                   # din mein 5 baar se kam = sirf GitHub log, Telegram nahi\n            try: _tgl().add("DOCTOR", f"(chup) {d[\'txt\']} ({d[\'n\']} baar aaj) | {line[:160]}")\n            except Exception: pass\n        elif t - d["said"] > 3600:\n            d["said"] = t\n            _owner15 = {"balance": "👉 AAPKO: Delta app → Wallet mein paisa daalo (commission/margin ke liye kam hai). Tab tak naya trade nahi lagega - bot ka koi dosh nahi.",\n                        "http5": "ℹ️ Delta ka server baar-baar 5xx de raha - bot har baar khud dobara koshish karta hai. 1 ghante tak rahe to Delta app/status dekhein.",\n                        "net": "ℹ️ Delta se jod baar-baar toot raha - bot khud dobara jodta hai. Chowkidar internet dekh raha hai."}.get(name)\n            msg = (f"🩺 DOCTOR: {d[\'txt\']} ({d[\'n\']} baar aaj)\\n{line[:160]}\\n"\n                   + (f"✅ khud ilaaj: {d[\'fix\']}" if d["fix"] else _owner15 or\n                      "ℹ️ khud theek karne layak nahi (code/Delta) - GitHub log par gaya. Claude ko \'doctor\' report bhejo."))\n            try: _tgl().add("DOCTOR", msg.replace("\\n", " | "))\n            except Exception: pass\n            H = [x for x in RT.get("doc_tg", []) if t - x < 3600]\n            if len(H) < DOC_TG_HOUR and name not in ("http4",) or d["fix"]:\n                try: eng.tg.send_quiet(msg); H.append(t)\n                except Exception: pass\n            RT["doc_tg"] = H\n'))

P.append(("D7", DPRO, "FIX15DEC-D7",
"""DOC_RULES = (
    ("order_id",""",
"""DOC_RULES = (
    ("balance", re.compile(r"insufficient_(commission|margin|balance)|insufficient margin", re.I), None, "Delta wallet mein paisa kam - order mana (FIX15DEC-D7)"),
    ("net", re.compile(r"Connection (aborted|reset)|ConnectionResetError|RemoteDisconnected|Read timed out|Max retries exceeded", re.I), None, "Delta se jod pal bhar toota"),
    ("order_id","""))

P.append(("D8", DPRO, "FIX15DEC-D8",
"""def _b3_tick(eng, t, hm):
    c = B.CONFIG; tr = eng.trade""",
"""def _b3_tick(eng, t, hm):
    c = B.CONFIG; tr = eng.trade
    try:                                                            # FIX15DEC-D8: Chowkidar se password reset (owner ne wahan 2 baar pakka kiya)
        _rq = os.path.expanduser("~/chowkidar/data/pass_reset_delta.json")
        if os.path.exists(_rq):
            _ok = time.time() - os.path.getmtime(_rq) < 300; os.remove(_rq)
            if _ok: eng.tg.send(_pass_reset(eng))
    except Exception:
        pass"""))

P.append(("D9", DLIVE, "FIX15DEC-D9",
"""    def send_quiet(self, text):
        _push_log(text)
        self.post("sendMessage", {"text": text})              # PRO-2: background
    def send(self, text):
        _push_log(text); _ntfy_push(text)
        self.post("sendMessage", {"text": text})              # PRO-2: background""",
"""    def _budget15(self, text, quiet):
        # FIX15DEC-D9: Telegram ban (3-8 Dec roz ~18 ghante) se bachao - chhoti khabar: hubahu dohri 10 min mein ek, ghante mein max 40.
        # Zaroori (send) kabhi nahi rukti, sirf hubahu wahi 2 min mein dobara ho to. Ruki khabar log/app/GitHub tg-logs par rehti hai.
        import hashlib as _h
        now_ = time.time(); k = _h.md5(str(text).encode("utf-8", "ignore")).hexdigest()
        seen = getattr(self, "_seen15", {}); self._seen15 = {a: b for a, b in seen.items() if now_ - b < 600}
        if k in self._seen15 and now_ - self._seen15[k] < (600 if quiet else 120): return False
        self._seen15[k] = now_
        if quiet:
            hr = [x for x in getattr(self, "_hr15", []) if now_ - x < 3600]
            if len(hr) >= 40: self._hr15 = hr; return False
            hr.append(now_); self._hr15 = hr
        return True
    def send_quiet(self, text):
        _push_log(text)
        if self._budget15(text, True):
            self.post("sendMessage", {"text": text})              # PRO-2: background
    def send(self, text):
        _push_log(text); _ntfy_push(text)
        if self._budget15(text, False):
            self.post("sendMessage", {"text": text})              # PRO-2: background"""))

P.append(("N7", NIFTY, "FIX15DEC-N7",
"""    # Sr 49: chalte trade ke niyam - floor kabhi neeche nahi, add-on ginti kabhi kam nahi, trade/din ulta nahi (sirf alert)""",
"""    try:                                                            # FIX15DEC-N7: Chowkidar se password reset (owner ne wahan 2 baar pakka kiya)
        _rq = os.path.expanduser("~/chowkidar/data/pass_reset_nifty.json")
        if os.path.exists(_rq):
            _ok = time.time() - os.path.getmtime(_rq) < 300; os.remove(_rq)
            if _ok: eng.tg.send(_pass_reset())
    except Exception:
        pass
    # Sr 49: chalte trade ke niyam - floor kabhi neeche nahi, add-on ginti kabhi kam nahi, trade/din ulta nahi (sirf alert)"""))

SVC_OF = {NIFTY: "nifty-live", DLIVE: "delta-live", DPRO: "delta-live"}


def trade_open(svc):
    if svc == "nifty-live":
        return [f for f in glob.glob(H + "/pro_trade_*.pkl") if os.path.getsize(f) > 0]
    if svc == "delta-live":
        out = []
        for pat in ("/deltabot/dpro_trade_*.json", "/deltabot/*/dpro_trade_*.json", "/deltabot/*/*/dpro_trade_*.json"):
            out += [f for f in glob.glob(H + pat) if os.path.getsize(f) > 2]
        return out
    return []


def nse_hours():
    n = datetime.datetime.now()
    return n.weekday() < 5 and "09:13" <= n.strftime("%H:%M") <= "15:32"


def plan():
    """-> {file: (new_text, [ids], [skipped(id, why)])}"""
    res = {}
    for pid, f, mark, old, new in P:
        if not os.path.exists(f):
            res.setdefault(f, [None, [], []])[2].append((pid, "file nahi mili"))
            continue
        cur = res.get(f, [None])[0] or open(f, encoding="utf-8").read()
        ent = res.setdefault(f, [cur, [], []])
        if mark in cur:
            ent[2].append((pid, "pehle se laga"))
            continue
        n = cur.count(old)
        if n != 1:
            ent[2].append((pid, "ANCHOR %d baar mila (file badli?) - ye patch NAHI laga, Claude ko batao" % n))
            continue
        ent[0] = cur.replace(old, new)
        ent[1].append(pid)
    return res


def queue_restart(svc, why):
    """Chowkidar 5.3 ki line (~/chowkidar/data/restart_want.json) - wo khula trade/market/video dekh kar safe samay par restart karta hai."""
    import json
    p = os.path.join(H, "chowkidar", "data", "restart_want.json")
    try:
        d = json.load(open(p)) if os.path.exists(p) else {}
    except Exception:
        d = {}
    d[svc] = {"t": time.time(), "why": why, "rollback": "/usr/bin/python3 %s --rollback" % ME}
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w") as f:
            json.dump(d, f)
        os.replace(p + ".tmp", p)
    except Exception as e:
        say("line mein nahi daal paya: %s" % e, True)


def wait_ok(svc, secs=25):
    rc, nr0 = sh("systemctl show %s -p NRestarts --value" % svc)
    t0 = time.time()
    while time.time() - t0 < secs:
        time.sleep(3)
    rc, st = sh("systemctl is-active %s" % svc)
    rc, nr = sh("systemctl show %s -p NRestarts --value" % svc)
    return st.strip() == "active" and nr.strip() == nr0.strip()


def main():
    if "--rollback" in ARGS:
        done = 0
        for f in set(x[1] for x in P):
            b = sorted(glob.glob(os.path.join(BK, os.path.basename(f) + ".*")))
            if b:
                shutil.copy2(b[-1], f); done += 1; say("wapas: %s <- %s" % (f, b[-1]), True)
        say("Rollback: %d file. Ab: sudo systemctl restart delta-live (trade band ho tab) | nifty-live bazaar band hone par." % done, True)
        return 0
    res = plan()
    changed = {f: v for f, v in res.items() if v[1]}
    for f, (txt, ids, skip) in res.items():
        for pid, why in skip:
            say("  %s %s: %s" % (pid, os.path.basename(f), why), force=("ANCHOR" in why))
        if ids:
            say("  %s: lagega -> %s" % (os.path.basename(f), ", ".join(ids)))
    if not changed:
        say("✅ Sab patch pehle se lage hain / lagane ko kuch nahi.")
        return 0
    if CHECK:
        say("(--check: kuch nahi badla)", True)
        return 0
    os.makedirs(BK, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    applied = []
    for f, (txt, ids, _) in changed.items():
        bak = os.path.join(BK, os.path.basename(f) + "." + ts)
        shutil.copy2(f, bak)
        tmp = f + ".fix15.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(txt)
        shutil.copymode(f, tmp)
        try:
            if f.endswith(".sh"):
                rc, o = sh("bash -n %s" % tmp)
                if rc != 0:
                    raise RuntimeError(o[:200])
            else:
                compile(txt, f, "exec")                      # syntax jaanch (memory mein, koi kachra file nahi)
        except Exception as e:
            os.remove(tmp)
            say("❌ %s: jaanch FAIL (%s) - ye file NAHI badli" % (os.path.basename(f), str(e)[:200]), True)
            continue
        os.replace(tmp, f)
        applied.append((f, bak, ids))
        say("✅ %s: %s laga (backup %s)" % (os.path.basename(f), ", ".join(ids), bak), True)
    if NORESTART:
        if applied:
            say("Restart NAHI kiya (--quiet/--no-restart). Bot ke agle start par naya code chalega.", True)
        return 0
    svcs = sorted(set(SVC_OF[f] for f, _, _ in applied if SVC_OF.get(f)))
    for svc in svcs:
        tr = trade_open(svc)
        if tr or (svc == "nifty-live" and nse_hours()):
            queue_restart(svc, "fix15dec naya code")
            say("⏸ %s: %s - abhi restart NAHI. Chowkidar 5.3 safe samay par khud karega (line mein daala)." %
                (svc, "TRADE KHULA (%s)" % ", ".join(os.path.basename(x) for x in tr) if tr else "NSE bazaar khula"), True)
            continue
        say("🔄 %s restart..." % svc, True)
        sh("sudo systemctl restart %s" % svc, 90)
        if wait_ok(svc):
            say("✅ %s naye code ke saath 25 sec stable." % svc, True)
            continue
        say("🚨 %s stable nahi - AUTO-ROLLBACK" % svc, True)
        for f, bak, _ in applied:
            if SVC_OF.get(f) == svc:
                shutil.copy2(bak, f)
        sh("sudo systemctl restart %s" % svc, 90)
        say("   purana code wapas: %s | log: journalctl -u %s -n 40" % (sh("systemctl is-active %s" % svc)[1], svc), True)
    return 0


def install_cron():
    rc, cur = sh("crontab -l 2>/dev/null")
    if "apply_15dec.py" in cur:
        say("cron pehle se laga hai", True)
        return
    line = "\n# fix15dec: update ne trading file badli to 15 Dec ke patch wapas (idempotent, restart nahi)\n56 20 * * * /usr/bin/python3 %s --quiet\n" % ME
    p = subprocess.run(["crontab", "-"], input=cur.rstrip("\n") + "\n" + line, text=True, capture_output=True)
    say("cron laga (roz 20:56, chup)" if p.returncode == 0 else "cron nahi laga: " + p.stderr[:120], True)


if __name__ == "__main__":
    rc = main()
    if "--install-cron" in ARGS:
        install_cron()
    sys.exit(rc)
