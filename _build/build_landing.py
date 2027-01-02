"""Build the localized UnderBlue landing pages.

Store copy comes from the app repo's docs/AppStoreMetadata.md and
scripts/app_store_screenshots/captions.json. Only page chrome is written here.

Usage: python3 -I _build/build_landing.py <path to the underblue app repo>
Pages: / (en), /ko/, /ja/, /zh-hans/, /zh-hant/, /es/ and sitemap.xml.

Guides: _build/guides/<locale key>.json holds the guide articles for one
language. Each guide is written to <locale dir>/guides/<slug>/index.html.
A language without a JSON file, or without a slug, has no page for it.
The landing page of a language links to its guides. Guide text is site-only
copy, so it lives here and not in the app repo.
"""
import html
import json
import os
import re
import sys
from pathlib import Path

# The main site is https://underblue.enheart.me (Jake, 18 Nov 2026).
# This github.io copy uses the same canonical, hreflang and sitemap URLs.
# UNDERBLUE_SITE can set another address.
SITE = os.environ.get("UNDERBLUE_SITE", "https://underblue.enheart.me").rstrip("/")
NAVER_SITE_VERIFICATION = "43d8ad26a6beb90956e334e1559de20fb61f7ee1"
APP_STORE = "https://apps.apple.com/app/id6815881625"
# Sister apps by the same seller (Enheart), linked from every landing and guide page.
SISTER_APP = "https://apps.apple.com/app/id6813368660"
DIVE_PHONE_APP = "https://apps.apple.com/app/id6853574512"
DIVE_PHONE_SITE = "https://divephone.enheart.me"
# The Mac app is a separate App Store record. Set its link when it is live;
# the Mac section then shows a Mac App Store badge instead of "coming soon".
MAC_APP_STORE = "https://apps.apple.com/app/id6824797138"
# App Store Connect campaign provider token (App Analytics > Campaigns). One per developer account:
# Apple counts a campaign (ct) only when the link also carries pt.
APPLE_PROVIDER_TOKEN = "128472423"
# Sitemap <lastmod> for pages whose date is not in the guide JSON files.
# Update LANDING_MODIFIED when the landing copy changes, and PAGES_MODIFIED
# when support/ or privacy/ change, so crawlers see which pages are new.
LANDING_MODIFIED = "2026-12-16"
PAGES_MODIFIED = "2026-11-18"


def store_link(url, campaign):
    """App Store link tagged with the page it sits on, so App Analytics shows which page sent the install."""
    params = ([("pt", APPLE_PROVIDER_TOKEN)] if APPLE_PROVIDER_TOKEN else []) + [("ct", campaign[:40]), ("mt", "8")]
    return url + "?" + "&amp;".join(f"{k}={v}" for k, v in params)
ROOT = Path(__file__).resolve().parent.parent
GUIDES_DIR = ROOT / "_build" / "guides"
GUIDE_ORDER = ["underwater-photo-tips", "underwater-video-tips", "snorkeling-photo-tips",
               "smartphone-underwater-housing", "action-camera-underwater", "underwater-red-filter",
               "underwater-color-correction-apps", "lightroom-vs-underwater-color-correction-apps", "fix-blue-green-underwater-photos",
               "underwater-video-color-correction", "gopro-underwater-video-color-correction", "batch-underwater-photos-mac"]

# Two or three guides on the same topic, linked inside each guide's article.
# The "More guides" list after the article still links every guide.
RELATED = {
    "underwater-photo-tips": ["fix-blue-green-underwater-photos", "underwater-red-filter", "snorkeling-photo-tips"],
    "underwater-video-tips": ["underwater-video-color-correction", "action-camera-underwater", "underwater-red-filter"],
    "snorkeling-photo-tips": ["smartphone-underwater-housing", "underwater-photo-tips", "fix-blue-green-underwater-photos"],
    "smartphone-underwater-housing": ["snorkeling-photo-tips", "underwater-photo-tips", "underwater-video-tips"],
    "action-camera-underwater": ["gopro-underwater-video-color-correction", "underwater-red-filter", "underwater-video-tips"],
    "underwater-red-filter": ["fix-blue-green-underwater-photos", "underwater-video-color-correction", "action-camera-underwater"],
    "underwater-color-correction-apps": ["fix-blue-green-underwater-photos", "underwater-video-color-correction", "batch-underwater-photos-mac"],
    "fix-blue-green-underwater-photos": ["underwater-color-correction-apps", "underwater-red-filter", "underwater-photo-tips"],
    "underwater-video-color-correction": ["gopro-underwater-video-color-correction", "underwater-video-tips", "underwater-color-correction-apps"],
    "gopro-underwater-video-color-correction": ["underwater-video-color-correction", "action-camera-underwater", "underwater-video-tips"],
    "lightroom-vs-underwater-color-correction-apps": ["underwater-color-correction-apps", "fix-blue-green-underwater-photos", "batch-underwater-photos-mac"],
    "batch-underwater-photos-mac": ["underwater-color-correction-apps", "fix-blue-green-underwater-photos", "underwater-video-color-correction"],
}

# key: url dir, html lang, metadata name, captions.json key, og locale
LOCALES = [
    ("en", "", "en", "English", None, "en_US"),
    ("ko", "ko/", "ko", "Korean", "ko", "ko_KR"),
    ("ja", "ja/", "ja", "Japanese", "ja", "ja_JP"),
    ("zh-hans", "zh-hans/", "zh-Hans", "Simplified Chinese", "zh-Hans", "zh_CN"),
    ("zh-hant", "zh-hant/", "zh-Hant", "Traditional Chinese", "zh-Hant", "zh_TW"),
    ("es", "es/", "es", "Spanish (Spain)", "es-ES", "es_ES"),
]

NATIVE = {"en": "English", "ko": "한국어", "ja": "日本語", "zh-hans": "简体中文",
          "zh-hant": "繁體中文", "es": "Español"}

# English captions live in the screenshot README, not in captions.json.
EN_CAPTIONS = ["Bring back the real colour.", "Reef colour, restored.", "Video, fixed too.",
               "Pick a look. Set the strength.", "Stays on your iPhone."]

# "h1" and "desc" are site-only, keyword-first copy for the landing H1 and the meta
# description (Jake, 12 Dec 2026). The store subtitle and promo text stay as they are:
# the promo text is still the lead paragraph.
UI = {
    "en": {
        "badge_note": "Free to try · No account · Processed on your device",
        "h1": 'Underwater photo and video color correction', "desc": 'Fix blue and green underwater photos and videos on iPhone and Mac. UnderBlue brings back natural color on your device, with no account. Try it free.',
        "title": "UnderBlue — Underwater Photo & Video Color Correction for iPhone & Mac",
        "mac_name": "UnderBlue for Mac", "soon": "coming soon",
        "mac_p": "Fix a whole dive in one batch. Photos and videos together, on your Mac.",
        "mac_alt": "UnderBlue for Mac correcting a batch of dive photos and videos",
        "cta_h": "Try it free",
        "support": "Support", "privacy": "Privacy Policy", "lang": "Language",
        "shots": "Screenshots",
        "sister_h": "Also by Enheart", "sister_p": "a dive logbook for scuba divers and freedivers.",
        "divephone_p": "an iPhone underwater camera app for dive housings.",
    },
    "ko": {
        "badge_note": "무료 체험 · 계정 불필요 · 기기 안에서 처리",
        "h1": '수중 사진·영상 색보정 앱', "desc": '파랗거나 초록빛으로 나온 수중 사진과 다이빙 영상의 색을 iPhone과 Mac에서 보정하세요. 기기 안에서 처리하고 계정이 필요 없습니다. 무료로 써 볼 수 있습니다.',
        "title": "UnderBlue — 수중 사진·영상 색보정 앱 (iPhone·Mac)",
        "mac_name": "Mac 버전", "soon": "출시 예정",
        "mac_p": "다이빙 한 번의 사진과 영상을 Mac에서 한꺼번에 보정하세요.",
        "mac_alt": "여러 다이빙 사진과 영상을 한 번에 보정하는 Mac용 UnderBlue",
        "cta_h": "무료로 써 보세요",
        "support": "지원", "privacy": "개인정보 처리방침", "lang": "언어",
        "shots": "스크린샷",
        "sister_h": "Enheart의 다른 앱", "sister_p": "스쿠버 다이버와 프리다이버를 위한 다이브 로그북입니다.",
        "divephone_p": "다이빙 하우징에 넣은 iPhone을 위한 수중 카메라 앱입니다.",
    },
    "ja": {
        "badge_note": "無料でお試し · アカウント不要 · 端末内で処理",
        "h1": '水中写真・水中動画の色補正アプリ', "desc": '青や緑になった水中写真とダイビング動画の色を、iPhoneとMacで補正。処理はデバイス上で完結し、アカウントは不要です。無料で試せます。',
        "title": "UnderBlue — 水中写真・水中動画の色補正アプリ（iPhone・Mac）",
        "mac_name": "Mac版", "soon": "近日公開",
        "mac_p": "1回のダイビングの写真とビデオを、Macでまとめて補正できます。",
        "mac_alt": "ダイビングの写真とビデオをまとめて補正するMac版UnderBlue",
        "cta_h": "無料で試せます",
        "support": "サポート", "privacy": "プライバシーポリシー", "lang": "言語",
        "shots": "スクリーンショット",
        "sister_h": "Enheartのほかのアプリ", "sister_p": "スクーバダイバーとフリーダイバーのためのダイブログブックです。",
        "divephone_p": "ダイビングハウジングに入れたiPhone向けの水中カメラアプリです。",
    },
    "zh-hans": {
        "badge_note": "免费试用 · 无需账号 · 在设备上处理",
        "h1": '水下照片与视频色彩校正 App', "desc": '在 iPhone 和 Mac 上修正偏蓝、偏绿的水下照片和潜水视频。在设备上处理，无需账户，可免费试用。',
        "title": "UnderBlue — 水下照片与视频色彩校正 App（iPhone 与 Mac）",
        "mac_name": "Mac 版", "soon": "即将推出",
        "mac_p": "在 Mac 上一次批量校正整次潜水的照片和视频。",
        "mac_alt": "在 Mac 上批量校正潜水照片和视频的 UnderBlue",
        "cta_h": "免费试用",
        "support": "支持", "privacy": "隐私政策", "lang": "语言",
        "shots": "截图",
        "sister_h": "Enheart 的其他应用", "sister_p": "为水肺潜水员和自由潜水员打造的潜水日志。",
        "divephone_p": "为装在潜水防水壳中的 iPhone 打造的水下相机 App。",
    },
    "zh-hant": {
        "badge_note": "免費試用 · 不需帳號 · 在裝置上處理",
        "h1": '水下照片與影片色彩校正 App', "desc": '在 iPhone 和 Mac 上修正偏藍、偏綠的水下照片與潛水影片。在裝置上處理，不需帳號，可免費試用。',
        "title": "UnderBlue — 水下照片與影片色彩校正 App（iPhone 與 Mac）",
        "mac_name": "Mac 版", "soon": "即將推出",
        "mac_p": "在 Mac 上一次批次校正整趟潛水的照片與影片。",
        "mac_alt": "在 Mac 上批次校正潛水照片與影片的 UnderBlue",
        "cta_h": "免費試用",
        "support": "支援", "privacy": "隱私權政策", "lang": "語言",
        "shots": "螢幕截圖",
        "sister_h": "Enheart 的其他 App", "sister_p": "為水肺潛水員與自由潛水員打造的潛水日誌。",
        "divephone_p": "為裝在潛水防水殼中的 iPhone 打造的水下相機 App。",
    },
    "es": {
        "badge_note": "Prueba gratis · Sin cuenta · Procesado en tu dispositivo",
        "h1": 'Corrige el color de tus fotos y vídeos submarinos', "desc": 'Arregla fotos y vídeos submarinos azules o verdes en iPhone y Mac. UnderBlue devuelve el color natural en tu dispositivo, sin cuenta. Pruébala gratis.',
        "title": "UnderBlue — Corrige el color de fotos y vídeos submarinos",
        "mac_name": "UnderBlue para Mac", "soon": "muy pronto",
        "mac_p": "Corrige toda una inmersión en un solo lote. Fotos y vídeos juntos, en tu Mac.",
        "mac_alt": "UnderBlue para Mac corrigiendo un lote de fotos y vídeos de buceo",
        "cta_h": "Pruébala gratis",
        "support": "Soporte", "privacy": "Política de privacidad", "lang": "Idioma",
        "shots": "Capturas de pantalla",
        "sister_h": "Más apps de Enheart", "sister_p": "un diario de inmersiones para buceadores y apneístas.",
        "divephone_p": "una app de cámara submarina para el iPhone dentro de una carcasa de buceo.",
    },
}


MAC = {
 "en": {
  "mac_feats": [
   "Batch queue: photos and videos together, in one run",
   "Drop whole folders from Finder. Each result goes to the folder you choose.",
   "Up to 4 photos at the same time",
   "Before and after preview for each item",
   "Natural Dive, Tropical and Deep Dive looks, plus a Custom look with five sliders",
   "Original-resolution export, with 4K and HDR",
   "Fully on-device. No account, no cloud upload."
  ],
  "mac_pro": "Free to try. UnderBlue Pro is a one-time purchase. It unlocks batch processing, full-length video and 4K and HDR export.",
  "mac_req": "Requires macOS 26 or later and a Mac with Apple silicon (M1 or later).",
  "mac_shots": [
   "Before and after preview on Mac",
   "Drop in a folder from Finder",
   "Video correction on Mac",
   "Looks and strength on Mac"
  ]
 },
 "ko": {
  "mac_feats": [
   "배치 대기열: 사진과 영상을 한 번에 함께 보정",
   "Finder에서 폴더째로 끌어다 놓기. 결과는 지정한 폴더에 저장",
   "사진 최대 4장 동시 처리",
   "항목마다 보정 전후 미리보기",
   "Natural Dive, Tropical, Deep Dive 룩과 슬라이더 5개의 Custom 룩",
   "원본 해상도로 내보내기 (4K, HDR 지원)",
   "모든 처리는 Mac 안에서. 계정도, 클라우드 업로드도 없습니다."
  ],
  "mac_pro": "무료로 써 볼 수 있습니다. UnderBlue Pro는 한 번만 구입하면 되고, 배치 처리·전체 길이 영상·4K/HDR 내보내기가 열립니다.",
  "mac_req": "macOS 26 이상, Apple silicon(M1 이상) Mac이 필요합니다.",
  "mac_shots": [
   "Mac에서 보정 전후 비교",
   "Finder에서 폴더 끌어다 놓기",
   "Mac에서 영상 보정",
   "Mac에서 룩과 강도 선택"
  ]
 },
 "ja": {
  "mac_feats": [
   "バッチキュー：写真とビデオを1回でまとめて補正",
   "Finderからフォルダごとドロップ。結果は指定したフォルダに保存",
   "写真を最大4枚同時に処理",
   "項目ごとに補正前後をプレビュー",
   "Natural Dive、Tropical、Deep Diveのルックと、5つのスライダーのCustomルック",
   "元の解像度で書き出し（4K・HDR対応）",
   "処理はすべてMac内で完結。アカウント不要、クラウドへのアップロードもありません。"
  ],
  "mac_pro": "無料でお試しいただけます。UnderBlue Proは買い切りです。バッチ処理、フルレングスのビデオ、4K・HDR書き出しが使えるようになります。",
  "mac_req": "macOS 26以降と、Appleシリコン（M1以降）搭載のMacが必要です。",
  "mac_shots": [
   "Macでの補正前後の比較",
   "Finderからフォルダをドロップ",
   "Macでのビデオ補正",
   "Macでのルックと強さの選択"
  ]
 },
 "zh-hans": {
  "mac_feats": [
   "批量队列：照片和视频一次一起校正",
   "从访达直接拖入整个文件夹，结果保存到你选择的文件夹",
   "最多同时处理 4 张照片",
   "每个项目都可预览校正前后",
   "Natural Dive、Tropical、Deep Dive 风格，以及带 5 个滑块的 Custom 风格",
   "以原始分辨率导出，支持 4K 和 HDR",
   "全部在 Mac 本机处理。无需账户，不上传云端。"
  ],
  "mac_pro": "可免费试用。UnderBlue Pro 为一次性购买，解锁批量处理、完整长度视频以及 4K 和 HDR 导出。",
  "mac_req": "需要 macOS 26 或更高版本，以及搭载 Apple 芯片（M1 或更新）的 Mac。",
  "mac_shots": [
   "在 Mac 上对比校正前后",
   "从访达拖入文件夹",
   "在 Mac 上校正视频",
   "在 Mac 上选择风格和强度"
  ]
 },
 "zh-hant": {
  "mac_feats": [
   "批次佇列：照片與影片一次一起校正",
   "從 Finder 直接拖入整個資料夾，結果儲存到你選擇的資料夾",
   "最多同時處理 4 張照片",
   "每個項目都能預覽校正前後",
   "Natural Dive、Tropical、Deep Dive 風格，以及有 5 個滑桿的 Custom 風格",
   "以原始解析度輸出，支援 4K 與 HDR",
   "全部在 Mac 本機處理。不需帳號，也不上傳雲端。"
  ],
  "mac_pro": "可免費試用。UnderBlue Pro 為一次性購買，解鎖批次處理、完整長度影片以及 4K 與 HDR 輸出。",
  "mac_req": "需要 macOS 26 或以上版本，以及搭載 Apple 晶片（M1 或更新）的 Mac。",
  "mac_shots": [
   "在 Mac 上比較校正前後",
   "從 Finder 拖入資料夾",
   "在 Mac 上校正影片",
   "在 Mac 上選擇風格與強度"
  ]
 },
 "es": {
  "mac_feats": [
   "Cola por lotes: fotos y vídeos juntos, en una sola pasada",
   "Arrastra carpetas enteras desde el Finder. Cada resultado se guarda en la carpeta que elijas.",
   "Hasta 4 fotos a la vez",
   "Vista previa de antes y después para cada archivo",
   "Estilos Natural Dive, Tropical y Deep Dive, más un estilo Custom con cinco controles",
   "Exportación a resolución original, con 4K y HDR",
   "Todo se procesa en tu Mac. Sin cuenta y sin subir nada a la nube."
  ],
  "mac_pro": "Pruébala gratis. UnderBlue Pro es un pago único. Desbloquea el procesamiento por lotes, el vídeo completo y la exportación en 4K y HDR.",
  "mac_req": "Requiere macOS 26 o posterior y un Mac con chip de Apple (M1 o posterior). La app de Mac está en inglés.",
  "mac_shots": [
   "Antes y después en Mac",
   "Arrastra una carpeta desde el Finder",
   "Corrección de vídeo en Mac",
   "Estilos e intensidad en Mac"
  ]
 }
}
for _k, _v in MAC.items():
    UI[_k].update(_v)
    UI[_k]["mac_link"] = {"en": "Also on Mac: fix a whole dive in one batch →", "ko": "Mac 버전도 있어요: 다이빙 한 번 분량을 한꺼번에 →", "ja": "Mac版も：1回のダイビングをまとめて補正 →", "zh-hans": "也有 Mac 版：一次批量校正整次潜水 →", "zh-hant": "也有 Mac 版：一次批次校正整趟潛水 →", "es": "También en Mac: corrige toda una inmersión en un lote →"}[_k]

MAC_SHOTS = ["02-before-after", "03-folders", "04-video", "05-looks"]


def section(md, heading):
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    assert m, f"missing section: {heading}"
    return m.group(1).strip()


def field(md, label):
    m = re.search(rf"^\*\*{re.escape(label)}:\*\* (.+)$", md, re.M)
    assert m, f"missing field: {label}"
    return m.group(1).strip()


def parse_description(text):
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    i = next(n for n, b in enumerate(blocks) if b.endswith((":", "：")))
    bullets = [line[2:].strip() for b in blocks for line in b.splitlines() if line.startswith("• ")]
    rest = [b for b in blocks[i + 1:] if not b.startswith("• ")]
    assert len(rest) == 2 and bullets, "description shape changed"
    return blocks[:i], blocks[i].rstrip(":："), bullets, rest[0], rest[1]


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s.replace("<br>", " ")).strip()


def guide_dates(data, g):
    """(published, modified) of one guide, as in its Article JSON-LD."""
    published = g.get("published", data["published"])
    return published, g.get("modified", data.get("modified", published))


def load_guides():
    out = {}
    for loc in LOCALES:
        f = GUIDES_DIR / f"{loc[0]}.json"
        if f.exists():
            data = json.loads(f.read_text())
            unknown = set(data["guides"]) - set(GUIDE_ORDER)
            assert not unknown, f"{f.name}: unknown guide slugs {unknown}"
            out[loc[0]] = data
    return out


def art(slug):
    """A guide's picture: a real photo (.jpg) where there is one, else the drawing (.svg)."""
    ext = "jpg" if (ROOT / "assets" / "guides" / f"{slug}.jpg").exists() else "svg"
    return f"assets/guides/{slug}.{ext}"


def guide_list(key, guides, up, skip=None):
    g = guides[key]["guides"]
    return "\n".join(
        f'      <li><img src="{up}{art(s)}" width="640" height="320" loading="lazy" alt="{html.escape(g[s]["h1"])}">'
        f'<a href="{up}{dict((l[0], l[1]) for l in LOCALES)[key]}guides/{s}/">{html.escape(g[s]["h1"])}</a>'
        f'<span class="muted small">{html.escape(g[s]["description"])}</span></li>'
        for s in GUIDE_ORDER if s in g and s != skip
    )


def page(loc, md, captions, guides):
    key, rel, lang, meta_name, cap_key, og_locale = loc
    ui = UI[key]
    e = html.escape
    subtitle = field(md, f"{meta_name} subtitle")
    promo = field(md, f"{meta_name} promotional text")
    h1 = ui.get("h1", subtitle)
    desc = ui.get("desc", promo)
    intro, feat_h, bullets, pricing, note = parse_description(section(md, f"{meta_name} description"))
    keywords = field(section(md, "Keywords"), meta_name).split(" (")[0]
    if cap_key:
        c = captions[cap_key]
        alts = [f"{strip_tags(c[f's{n}.title'])} {c[f's{n}.sub']}" for n in range(1, 6)]
    else:
        alts = EN_CAPTIONS
    url = f"{SITE}/{rel}"
    up = "../" if rel else ""
    # Naver Search Advisor checks ownership on the site's home page only.
    naver = "" if rel else f'\n  <meta name="naver-site-verification" content="{NAVER_SITE_VERIFICATION}">'
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}">' for l in LOCALES
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}/">'
    langs = "\n".join(
        f'      <li><a href="{(up + l[1]) or "./"}" hreflang="{l[2]}" lang="{l[2]}"'
        + (' aria-current="page"' if l[0] == key else "") + f">{NATIVE[l[0]]}</a></li>"
        for l in LOCALES
    )
    ld = {
        "@context": "https://schema.org", "@type": "SoftwareApplication",
        "name": "UnderBlue", "operatingSystem": "iOS, macOS", "applicationCategory": "MultimediaApplication",
        "description": desc, "url": url, "image": f"{SITE}/assets/og.jpg", "inLanguage": lang,
        "installUrl": APP_STORE, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }
    shots = "\n".join(
        f'      <li><img src="{up}assets/shots/{key}/0{n}.jpg" width="600" height="1304" '
        f'loading="lazy" alt="{e(alts[n - 1])}"></li>' for n in range(1, 6)
    )
    feats = "\n".join(f"      <li>{e(b)}</li>" for b in bullets)
    intro_html = "\n".join(f"    <p>{e(p)}</p>" for p in intro)
    if MAC_APP_STORE:
        mac_h = ui["mac_name"]
        mac_badge = (f'\n    <a class="badge" href="{store_link(MAC_APP_STORE, f"home-{key}-mac")}"><img src="{up}assets/badges/mac-{key}.svg" '
                     'width="220" height="55" alt="Download on the Mac App Store"></a>')
    else:
        mac_h, mac_badge = f'{ui["mac_name"]} — {ui["soon"]}', ""
    mac_feats = "\n".join(f"      <li>{e(t)}</li>" for t in ui["mac_feats"])
    mac_shots = "\n".join(
        f'      <li><img src="{up}assets/mac/{f}.jpg" width="1200" height="750" loading="lazy" alt="{e(a)}"></li>'
        for f, a in zip(MAC_SHOTS, ui["mac_shots"])
    )
    guides_html = ""
    if key in guides:
        gui = guides[key]["ui"]
        guides_html = f"""  <section>
    <h2><a href="{up}{rel}guides/">{e(gui["guides_h"])}</a></h2>
    <ul class="guides">
{guide_list(key, guides, up)}
    </ul>
  </section>

"""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(ui["title"])}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="keywords" content="{e(keywords)}">{naver}
  <link rel="canonical" href="{url}">
{alternates}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="UnderBlue">
  <meta property="og:title" content="{e(ui["title"])}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/assets/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="628">
  <meta property="og:locale" content="{og_locale}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="apple-itunes-app" content="app-id=6815881625">
  <link rel="icon" type="image/png" href="{up}assets/favicon.png">
  <link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{up}landing.css">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
  <header class="top">
    <a class="brand" href="{up or './'}"><img src="{up}assets/apple-touch-icon.png" width="36" height="36" alt="">UnderBlue</a>
    <nav aria-label="{e(ui["lang"])}">
      <ul class="langs">
{langs}
      </ul>
    </nav>
  </header>

  <main>
  <section class="hero">
    <h1>{e(h1)}</h1>
    <p class="lead">{e(promo)}</p>
    <a class="badge" href="{store_link(APP_STORE, f"home-{key}-top")}"><img src="{up}assets/badges/{key}.svg" width="180" height="60" alt="Download on the App Store"></a>
    <p class="muted small badge-note">{e(ui["badge_note"])}</p>
    <p class="mac-link"><a href="#mac">{e(ui["mac_link"])}</a></p>
    <img class="hero-img" src="{up}assets/hero.jpg" width="1600" height="960" alt="{e(alts[0])}">
  </section>

  <section class="intro">
{intro_html}
  </section>

  <section aria-label="{e(ui["shots"])}">
    <ul class="shots">
{shots}
    </ul>
  </section>

  <section>
    <h2>{e(feat_h)}</h2>
    <ul class="features">
{feats}
    </ul>
  </section>

{guides_html}  <section class="card cta">
    <h2>{e(ui["cta_h"])}</h2>
    <p>{e(pricing)}</p>
    <a class="badge" href="{store_link(APP_STORE, f"home-{key}-bottom")}"><img src="{up}assets/badges/{key}.svg" width="180" height="60" alt="Download on the App Store"></a>
    <p class="muted small">{e(note)}</p>
  </section>

  <section class="card mac" id="mac">
    <h2>{e(mac_h)}</h2>
    <p class="lead">{e(ui["mac_p"])}</p>
    <img src="{up}assets/mac-batch.jpg" width="1200" height="750" loading="lazy" alt="{e(ui["mac_alt"])}">
    <ul class="mac-feats">
{mac_feats}
    </ul>
    <ul class="mac-shots">
{mac_shots}
    </ul>
    <p>{e(ui["mac_pro"])}</p>{mac_badge}
    <p class="muted small">{e(ui["mac_req"])}</p>
  </section>

  <section class="card sister">
    <h2>{e(ui["sister_h"])}</h2>
    <p><a href="{store_link(DIVE_PHONE_APP, f'divephone-{key}-home')}">Dive Phone</a> — {e(ui["divephone_p"])}</p>
    <p><a href="{store_link(SISTER_APP, 'underblue-site')}">Bubbly Dive Logbook</a> — {e(ui["sister_p"])}</p>
  </section>
  </main>

  <footer>
    <p><a href="{up}support/">{e(ui["support"])}</a> · <a href="{up}privacy/">{e(ui["privacy"])}</a></p>
    <p class="muted small">© 2026 Enheart</p>
  </footer>
</body>
</html>
"""


def guide_page(loc, slug, guides):
    key, rel, lang, _, _, og_locale = loc
    e = html.escape
    data = guides[key]
    ui, g = data["ui"], data["guides"][slug]
    path = f"{rel}guides/{slug}/"
    url = f"{SITE}/{path}"
    up = "../" * path.count("/")
    # A guide with "app": "mac" sends its call to action to the Mac App Store.
    if g.get("app") == "mac":
        cta_badge = (f'<a class="badge" href="{store_link(MAC_APP_STORE, f"{key}-{slug}")}"><img src="{up}assets/badges/mac-{key}.svg" '
                     'width="220" height="55" alt="Download on the Mac App Store"></a>')
    else:
        cta_badge = (f'<a class="badge" href="{store_link(APP_STORE, f"{key}-{slug}")}"><img src="{up}assets/badges/{key}.svg" '
                     'width="180" height="60" alt="Download on the App Store"></a>')
    have = [l for l in LOCALES if l[0] in guides and slug in guides[l[0]]["guides"]]
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}guides/{slug}/">' for l in have
    )
    if any(l[0] == "en" for l in have):
        alternates += f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}/guides/{slug}/">'
    langs = "\n".join(
        f'      <li><a href="{up}{l[1]}guides/{slug}/" hreflang="{l[2]}" lang="{l[2]}"'
        + (' aria-current="page"' if l[0] == key else "") + f">{NATIVE[l[0]]}</a></li>"
        for l in have
    )
    ld = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": g["h1"], "description": g["description"], "inLanguage": lang,
        "image": f"{SITE}/assets/og.jpg", "mainEntityOfPage": url,
        # A guide can carry its own dates; otherwise the file's dates apply.
        "datePublished": guide_dates(data, g)[0],
        "dateModified": guide_dates(data, g)[1],
        "author": {"@type": "Organization", "name": "Enheart"},
        "publisher": {"@type": "Organization", "name": "Enheart"},
        "about": {"@type": "SoftwareApplication", "name": "UnderBlue", "operatingSystem": "iOS, macOS",
                  "applicationCategory": "MultimediaApplication", "installUrl": APP_STORE},
    }

    def block(sec):
        out = [f'    <h2>{e(sec["h"])}</h2>']
        out += [f"    <p>{e(t)}</p>" for t in sec.get("p", [])]
        if sec.get("ul"):
            out.append('    <ul>\n' + "\n".join(f"      <li>{e(t)}</li>" for t in sec["ul"]) + "\n    </ul>")
        if sec.get("table"):
            # table: {"head": [...], "rows": [[...], ...]}; the first cell of a row is its header.
            t = sec["table"]
            head = "".join(f'<th scope="col">{e(c)}</th>' for c in t["head"])
            rows = "\n".join(
                f'        <tr><th scope="row">{e(r[0])}</th>' + "".join(f"<td>{e(c)}</td>" for c in r[1:]) + "</tr>"
                for r in t["rows"]
            )
            assert all(len(r) == len(t["head"]) for r in t["rows"]), f'{sec["h"]}: row width'
            out.append(f'    <div class="table-wrap"><table>\n      <thead><tr>{head}</tr></thead>\n'
                       f'      <tbody>\n{rows}\n      </tbody>\n    </table></div>')
        # qa: [{"q": ..., "a": ...}, ...], a question and answer list.
        for qa in sec.get("qa", []):
            out += [f'    <h3>{e(qa["q"])}</h3>', f'    <p>{e(qa["a"])}</p>']
        out += [f"    <p>{e(t)}</p>" for t in sec.get("p_after", [])]
        if sec.get("src"):
            srcs = sec["src"] if isinstance(sec["src"], list) else [sec["src"]]
            links = ", ".join(f'<a href="{e(x["href"])}">{e(x["label"])}</a>' for x in srcs)
            out.append(f'    <p class="muted small">{e(ui["source"])}: {links}</p>')
        return "  <section>\n" + "\n".join(out) + "\n  </section>"

    body = "\n\n".join(block(sec) for sec in g["sections"])
    rel_items = "\n".join(
        f'      <li><a href="{up}{rel}guides/{s}/">{e(data["guides"][s]["h1"])}</a></li>'
        for s in RELATED.get(slug, []) if s in data["guides"]
    )
    if rel_items:
        body += (f'\n\n  <section class="related">\n    <h2>{e(ui["related"])}</h2>\n'
                 f'    <ul>\n{rel_items}\n    </ul>\n  </section>')
    intro = "\n".join(f'    <p class="lead">{e(t)}</p>' for t in g["intro"])
    more = guide_list(key, guides, up, skip=slug)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(g["title"])}</title>
  <meta name="description" content="{e(g["description"])}">
  <link rel="canonical" href="{url}">
{alternates}
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="UnderBlue">
  <meta property="og:title" content="{e(g["title"])}">
  <meta property="og:description" content="{e(g["description"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/assets/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="628">
  <meta property="og:locale" content="{og_locale}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="apple-itunes-app" content="app-id=6815881625">
  <link rel="icon" type="image/png" href="{up}assets/favicon.png">
  <link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{up}landing.css">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(crumbs(rel, ui["guides_h"], g["h1"], url), ensure_ascii=False)}</script>
</head>
<body>
  <header class="top">
    <a class="brand" href="{up}{rel}"><img src="{up}assets/apple-touch-icon.png" width="36" height="36" alt="">UnderBlue</a>
    <nav aria-label="{e(UI[key]["lang"])}">
      <ul class="langs">
{langs}
      </ul>
    </nav>
  </header>

  <main class="article">
  <article>
  <header class="article-head">
    <p class="muted small"><a href="{up}{rel}">UnderBlue</a> › <a href="{up}{rel}guides/">{e(ui["guides_h"])}</a></p>
    <h1>{e(g["h1"])}</h1>
    <img class="art" src="{up}{art(slug)}" width="640" height="320" alt="{e(g["h1"])}">
{intro}
  </header>

  <aside class="quick-cta" aria-label="UnderBlue">
    <img class="quick-icon" src="{up}assets/apple-touch-icon.png" width="56" height="56" alt="">
    <p><strong>{e(ui["cta_h"])}</strong><br><span class="muted small">{e(UI[key]["badge_note"])}</span></p>
    {cta_badge}
  </aside>

{body}

  <section class="card cta">
    <h2>{e(ui["cta_h"])}</h2>
    <p>{e(g["cta"])}</p>
    <p>{e(g.get("cta_p", ui["cta_p"]))}</p>
    {cta_badge}
    <img class="cta-img" src="{up}assets/hero.jpg" width="1600" height="960" loading="lazy" alt="{e(ui["hero_alt"])}">
  </section>

  <section class="card sister">
    <h2>{e(UI[key]["sister_h"])}</h2>
    <p><a href="{store_link(DIVE_PHONE_APP, f"divephone-{key}-{slug}")}">Dive Phone</a> — {e(UI[key]["divephone_p"])}</p>
    <p><a href="{store_link(SISTER_APP, f"bubbly-{key}-{slug}")}">Bubbly Dive Logbook</a> — {e(UI[key]["sister_p"])}</p>
  </section>
  </article>

  <nav class="more" aria-label="{e(ui["more"])}">
    <h2>{e(ui["more"])}</h2>
    <ul class="guides">
{more}
    </ul>
  </nav>
  </main>

  <footer>
    <p><a href="{up}{rel}">UnderBlue</a> · <a href="{up}support/">{e(UI[key]["support"])}</a> · <a href="{up}privacy/">{e(UI[key]["privacy"])}</a></p>
    <p class="muted small">© 2026 Enheart</p>
  </footer>
</body>
</html>
"""


def crumbs(rel, hub_name, page_name=None, page_url=None):
    """BreadcrumbList JSON-LD: UnderBlue > guides hub [> guide]."""
    items = [("UnderBlue", f"{SITE}/{rel}"), (hub_name, f"{SITE}/{rel}guides/")]
    if page_name:
        items.append((page_name, page_url))
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(items, 1)
    ]}


def hub_page(loc, guides):
    """The guides hub of one language: <locale dir>/guides/index.html."""
    key, rel, lang, _, _, og_locale = loc
    e = html.escape
    ui = guides[key]["ui"]
    path = f"{rel}guides/"
    url = f"{SITE}/{path}"
    up = "../" * path.count("/")
    title = f'{ui["guides_h"]} | UnderBlue'
    desc = ui["hub_desc"]
    have = [l for l in LOCALES if l[0] in guides]
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}guides/">' for l in have
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}/guides/">'
    langs = "\n".join(
        f'      <li><a href="{up}{l[1]}guides/" hreflang="{l[2]}" lang="{l[2]}"'
        + (' aria-current="page"' if l[0] == key else "") + f">{NATIVE[l[0]]}</a></li>"
        for l in have
    )
    g = guides[key]["guides"]
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": ui["guides_h"], "description": desc, "url": url, "inLanguage": lang,
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i, "url": f"{SITE}/{rel}guides/{s}/", "name": g[s]["h1"]}
            for i, s in enumerate([s for s in GUIDE_ORDER if s in g], 1)
        ]},
    }
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{url}">
{alternates}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="UnderBlue">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/assets/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="628">
  <meta property="og:locale" content="{og_locale}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="apple-itunes-app" content="app-id=6815881625">
  <link rel="icon" type="image/png" href="{up}assets/favicon.png">
  <link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{up}landing.css">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(crumbs(rel, ui["guides_h"]), ensure_ascii=False)}</script>
</head>
<body>
  <header class="top">
    <a class="brand" href="{up}{rel}"><img src="{up}assets/apple-touch-icon.png" width="36" height="36" alt="">UnderBlue</a>
    <nav aria-label="{e(UI[key]["lang"])}">
      <ul class="langs">
{langs}
      </ul>
    </nav>
  </header>

  <main class="article">
  <header class="article-head">
    <p class="muted small"><a href="{up}{rel}">UnderBlue</a> › {e(ui["guides_h"])}</p>
    <h1>{e(ui["guides_h"])}</h1>
    <p class="lead">{e(desc)}</p>
  </header>

  <section>
    <ul class="guides">
{guide_list(key, guides, up)}
    </ul>
  </section>

  <section class="card cta">
    <h2>{e(ui["cta_h"])}</h2>
    <p>{e(ui["cta_p"])}</p>
    <a class="badge" href="{store_link(APP_STORE, f"hub-{key}")}"><img src="{up}assets/badges/{key}.svg" width="180" height="60" alt="Download on the App Store"></a>
  </section>
  </main>

  <footer>
    <p><a href="{up}{rel}">UnderBlue</a> · <a href="{up}support/">{e(UI[key]["support"])}</a> · <a href="{up}privacy/">{e(UI[key]["privacy"])}</a></p>
    <p class="muted small">© 2026 Enheart</p>
  </footer>
</body>
</html>
"""


def sitemap(guides):
    urls = [f"{SITE}/{l[1]}" for l in LOCALES] + [f"{SITE}/support/", f"{SITE}/privacy/"]
    alt = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}"/>' for l in LOCALES
    )
    def lastmod(d):
        return f"\n    <lastmod>{d}</lastmod>"

    rows = []
    for u in urls:
        landing = u in urls[:len(LOCALES)]
        extra = alt if landing else ""
        rows.append(f"  <url>\n    <loc>{u}</loc>{lastmod(LANDING_MODIFIED if landing else PAGES_MODIFIED)}{extra}\n  </url>")
    hubs = [l for l in LOCALES if l[0] in guides]
    halt = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}guides/"/>' for l in hubs
    )
    for l in hubs:
        data = guides[l[0]]
        newest = max(guide_dates(data, g)[1] for g in data["guides"].values())
        rows.append(f"  <url>\n    <loc>{SITE}/{l[1]}guides/</loc>{lastmod(newest)}{halt}\n  </url>")
    for slug in GUIDE_ORDER:
        have = [l for l in LOCALES if l[0] in guides and slug in guides[l[0]]["guides"]]
        galt = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{l[2]}" href="{SITE}/{l[1]}guides/{slug}/"/>'
            for l in have
        )
        for l in have:
            data = guides[l[0]]
            mod = guide_dates(data, data["guides"][slug])[1]
            rows.append(f"  <url>\n    <loc>{SITE}/{l[1]}guides/{slug}/</loc>{lastmod(mod)}{galt}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def main():
    app = Path(sys.argv[1])
    md = (app / "docs/AppStoreMetadata.md").read_text()
    captions = json.loads((app / "scripts/app_store_screenshots/captions.json").read_text())
    guides = load_guides()
    for loc in LOCALES:
        out = ROOT / loc[1] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(loc, md, captions, guides))
        print("wrote", out.relative_to(ROOT))
        if loc[0] in guides:
            out = ROOT / loc[1] / "guides" / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(hub_page(loc, guides))
            print("wrote", out.relative_to(ROOT))
        for slug in GUIDE_ORDER:
            if loc[0] in guides and slug in guides[loc[0]]["guides"]:
                out = ROOT / loc[1] / "guides" / slug / "index.html"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(guide_page(loc, slug, guides))
                print("wrote", out.relative_to(ROOT))
    (ROOT / "sitemap.xml").write_text(sitemap(guides))
    print("wrote sitemap.xml")


if __name__ == "__main__":
    main()
