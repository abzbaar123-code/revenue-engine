import json, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

TG_TOKEN = "9208348976:AAHfY-Jcfbjs5fPNdLF3D-ci5-cho1chhnQ"
TG_CHAT = "9186739370"
TALLY_URL = "https://tally.so"
"

FEEDS = [
    "https://producthunt.com",
    "https://weworkremotely.com",
    "https://remotive.com",
]

SEEN_FILE = Path("seen.txt")
seen = set(SEEN_FILE.read_text().splitlines()) if SEEN_FILE.exists() else set()

def get_url(url, timeout=12):
    t0 = time.perf_counter()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Chrome/131.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", errors="ignore"), round((time.perf_counter() - t0) * 1000)
    except Exception:
        return 0, "", 0

def send_tg(msg):
    data = json.dumps({"chat_id": TG_CHAT, "text": msg}).encode()
    req = urllib.request.Request(
        f"https://telegram.org{TG_TOKEN}/sendMessage",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass

send_tg("🚀 GitHub Cloud Sniper Started! Scanning live buyer feeds...")

for feed in FEEDS:
    st, xml_txt, _ = get_url(feed)
    if st != 200:
        continue
    root = ET.fromstring(xml_txt)
    items = root.findall(".//item") or root.findall(".//{http://w3.org}entry")
    for item in items[:8]:
        title = (item.findtext("title") or item.findtext("{http://w3.org}title") or "").strip()
        link_el = item.find("link")
        post_link = (link_el.text if link_el is not None and link_el.text else (link_el.attrib.get("href", "") if link_el is not None else "")).strip()
        if not post_link or post_link in seen:
            continue
        seen.add(post_link)

        st2, page_html, _ = get_url(post_link)
        if st2 != 200:
            continue
        ext_urls = [
            u for u in re.findall(r"https?://[^\s\"'<>]+", page_html)
            if not any(b in u for b in ["producthunt", "weworkremotely", "remotive", "twitter", "x.com", "linkedin", "facebook", "google", "github", "w3.org", "schema.org"])
        ]
        if not ext_urls:
            continue

        target = ext_urls[0]
        st3, site_html, site_ms = get_url(target)
        if st3 != 200:
            continue

        domain = re.sub(r"^https?://(www\.)?", "", target).split("/")[0].lower()
        stack = [n for s, n in [("fbq(", "Meta_Pixel"), ("gtag(", "GA4_Ads"), ("stripe.com", "Stripe"), ("shopify.com", "Shopify")] if s in site_html]

        prompt = f"Senior conversion engineer auditing {domain} ({title}). Load={site_ms}ms, Stack={stack}. Write 2 short bullet points on conversion/speed leaks and a 48-hour fix."
        _, ai_notes, _ = get_url(f"https://pollinations.ai{urllib.parse.quote(prompt[:2200])}", timeout=25)
        if len(ai_notes.strip()) < 25:
            ai_notes = "• Slow initial server response dropping mobile signups.\n• Missing server-side ad attribution events."

        pitch = (
            f"Saw {domain} ({title[:35]}) — ran a live wire check ({site_ms}ms load, stack: {', '.join(stack) or 'custom'}):\n"
            f"{ai_notes.strip()}\n\n"
            f"Happy to deploy a 48-hour fix for you — approve scope here: {TALLY_URL}"
        )
        send_tg(f"🎯 NEW BUYER: {domain}\n🔗 Post/Apply Link: {post_link}\n\n📋 COPY & PASTE REPLY:\n{pitch}")

SEEN_FILE.write_text("\n".join(list(seen)[-200:]))
