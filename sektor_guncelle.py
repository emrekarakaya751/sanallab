#!/usr/bin/env python3
"""Sektör Takip akışını üretir: yalnızca izin verilen kaynak alan adlarından başlık toplar -> sektor.json"""
import json, re, sys, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

# (alan adı, dil, ek arama terimi) — listeyi buradan düzenle
KAYNAKLAR = [("osd.org.tr","tr",""),("odmd.org.tr","tr",""),("uib.org.tr","tr",""),
             ("acea.auto","en",""),("iea.org","en","electric vehicles"),("unece.org","en","vehicle"),
             ("sae.org","en",""),("euroncap.com","en",""),("reuters.com","en","automotive")]
KATEGORI = [("Elektrifikasyon", r"elektrik|\bEV\b|batter|batarya|şarj|charg|hybrid|hibrit"),
            ("Regülasyon", r"regülasyon|regulation|standard|emission|emisyon|WP\.29|Euro 7"),
            ("Güvenlik / ADAS", r"safety|güvenlik|ADAS|autonom|otonom|crash|NCAP|recall|geri çağır"),
            ("Pazar / Üretim", r"sales|satış|production|üretim|export|ihracat|registration|tescil|pazar|market")]

def kategori(t):
    for ad, rx in KATEGORI:
        if re.search(rx, t, re.I): return ad
    return "Genel"

def cek(alan, dil, ek):
    q = f"site:{alan} {ek} when:7d".replace("  ", " ").strip()
    loc = "hl=tr&gl=TR&ceid=TR:tr" if dil == "tr" else "hl=en-US&gl=US&ceid=US:en"
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&{loc}"
    xml = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"}), timeout=30).read()
    out = []
    for it in ET.fromstring(xml).iter("item"):
        src = it.find("source"); kaynak = (src.text if src is not None else alan)
        if src is not None and alan not in (src.get("url") or ""): continue  # alan adı doğrulaması
        baslik = re.sub(r"\s+-\s+"+re.escape(kaynak)+r"$", "", it.findtext("title","")).strip()
        try: d = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except Exception: continue
        out.append({"t":baslik,"l":it.findtext("link"),"s":kaynak,"d":d.isoformat(),"c":kategori(baslik)})
    return out

items, gorulen = [], set()
for a, d, e in KAYNAKLAR:
    try: bulunan = cek(a, d, e)
    except Exception as ex: print("HATA", a, ex, file=sys.stderr); continue
    for x in bulunan:
        k = x["t"].lower()
        if k not in gorulen: gorulen.add(k); items.append(x)
if not items: sys.exit("Hiç kayıt alınamadı; sektor.json değiştirilmedi.")
items.sort(key=lambda x: x["d"], reverse=True)
json.dump({"updated": datetime.now(timezone.utc).isoformat(), "items": items[:80]},
          open("sektor.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items[:80]), "kayıt yazıldı")
