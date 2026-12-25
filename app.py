from __future__ import annotations

import json
import io
import re
import hashlib
import html as html_lib
import mimetypes
import sqlite3
import uuid
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
DB_PATH = DATA_DIR / "portfolio_demo.db"
BACKUP_DIR = DATA_DIR / "backups"
USER_AGENT = "AIProductIntelligencePortfolioDemo/1.6"
APP_VERSION = "1.6"
SCHEMA_VERSION = 5
DICTIONARY_VERSION = "DICT-1.1"

st.set_page_config(page_title="AI Product Intelligence Platform", page_icon="🪥", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
/* Apple-inspired: compact navigation, soft surfaces, gentle curves */
body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",Arial,sans-serif;}
.block-container {padding-top:1.05rem !important; padding-bottom:1.35rem !important; max-width:100% !important; padding-left:1.45rem !important; padding-right:1.45rem !important;}
[data-testid="stAppViewBlockContainer"] {max-width:100% !important;}
[data-testid="stSidebar"] {background:#F7F9FC; border-right:1px solid #E7ECF2; min-width:16.25rem !important; max-width:16.25rem !important; width:16.25rem !important;}
[data-testid="stSidebar"] > div:first-child {padding-top:.75rem;}
[data-testid="stSidebar"] [data-testid="stRadio"] > label {display:none;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {gap:5px !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {
    box-sizing:border-box; width:100%; min-height:37px; padding:.48rem .72rem !important;
    margin:0 !important; border:1px solid transparent; border-radius:12px;
    background:transparent; transition:background .16s ease,border-color .16s ease,transform .16s ease;
}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {background:#EEF3F8; border-color:#E2E8F0;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {background:#E8F2FB; border:1px solid #D3E4F5; color:#174A73; font-weight:650;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {display:none !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label p {font-size:.86rem; margin:0;}
[data-testid="stSidebar"] hr {margin:.6rem 0 !important; border-color:#E8EDF3;}
.sidebar-brand {padding:.2rem .15rem .35rem;}
.sidebar-brand-kicker {font-size:.68rem; letter-spacing:.14em; font-weight:750; color:#7A8BA0; margin:0 0 .18rem 0;}
.sidebar-brand-title {font-size:1.16rem; line-height:1.16; letter-spacing:-.025em; font-weight:760; color:#1D3553; margin:0;}
.sidebar-brand-subtitle {font-size:.74rem; line-height:1.35; color:#7A8798; margin:.34rem 0 0 0;}
/* Keep Streamlit's sidebar collapse/expand affordances visible in both states. */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarExpandButton"], [data-testid="collapsedControl"] {
    display:flex !important; visibility:visible !important; opacity:1 !important; pointer-events:auto !important; z-index:100001 !important;
}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarExpandButton"] button, [data-testid="collapsedControl"] button {display:flex !important; visibility:visible !important; opacity:1 !important;}
.overview-banner {
    display:flex; flex-direction:column; gap:.82rem; box-sizing:border-box; width:100%;
    padding:1.05rem 1.25rem .95rem; margin:.15rem 0 1rem 0; border-radius:22px;
    background:linear-gradient(118deg,#173653 0%,#20566D 58%,#287E82 100%); color:#fff;
    box-shadow:0 10px 28px rgba(26,58,82,.10); overflow:hidden;
}
.overview-banner-top {display:grid; grid-template-columns:minmax(230px,.88fr) minmax(0,1.62fr); gap:1.15rem; align-items:center;}
.overview-banner-copy {min-width:0; display:flex; flex-direction:column; justify-content:center;}
.overview-banner .eyebrow {font-size:.68rem; letter-spacing:.15em; text-transform:uppercase; font-weight:750; color:rgba(224,244,250,.82); margin:0 0 6px 0;}
.overview-banner h1 {font-size:clamp(1.45rem,2vw,1.9rem); line-height:1.08 !important; letter-spacing:-.035em; font-weight:740; margin:0 0 7px 0 !important; padding:0 !important; color:#fff; overflow-wrap:anywhere;}
.overview-banner .banner-subtitle {color:rgba(244,250,252,.88); font-size:.88rem; line-height:1.35; margin:0; overflow-wrap:anywhere;}
.overview-kpi-group {display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); min-width:0; margin-top:.42rem; border:1px solid rgba(255,255,255,.22); border-radius:17px; background:rgba(255,255,255,.10); overflow:hidden;}
.overview-kpi {box-sizing:border-box; min-width:0; min-height:83px; display:flex; flex-direction:column; justify-content:center; padding:.72rem .78rem;}
.overview-kpi + .overview-kpi {border-left:1px solid rgba(255,255,255,.18);}
.overview-kpi-label {font-size:.68rem; line-height:1.25; font-weight:650; color:rgba(239,249,250,.88); overflow-wrap:anywhere;}
.overview-kpi-value {font-size:1.48rem; line-height:1.12; font-weight:740; color:#fff; margin-top:.32rem; font-variant-numeric:tabular-nums;}
.overview-stage-rail {display:flex; flex-wrap:wrap; align-items:center; gap:.42rem; padding-top:.72rem; border-top:1px solid rgba(255,255,255,.17);}
.overview-stage {font-size:.72rem; line-height:1.2; font-weight:650; color:#F1FAFC; padding:.38rem .68rem; border-radius:999px; border:1px solid rgba(231,249,250,.24); background:rgba(255,255,255,.09); white-space:nowrap;}
.overview-stage-arrow {font-size:.8rem; color:rgba(225,246,248,.75);}
@media (max-width:1100px) {.overview-banner-top {grid-template-columns:1fr; gap:.8rem;} .overview-kpi-group {margin-top:0;} }
@media (max-width:720px) {
    .block-container {padding-left:.8rem !important; padding-right:.8rem !important;}
    [data-testid="stSidebar"] {min-width:15rem !important; max-width:15rem !important; width:15rem !important;}
    .overview-banner {padding:1rem; border-radius:18px;}
    .overview-kpi-group {grid-template-columns:repeat(2,minmax(0,1fr));}
    .overview-kpi:nth-child(3) {border-left:0; border-top:1px solid rgba(255,255,255,.18);}
    .overview-kpi:nth-child(4) {border-top:1px solid rgba(255,255,255,.18);}
}
.hero {padding:.78rem 1.15rem; border-radius:18px; background:linear-gradient(118deg,#173653,#20566D 58%,#287E82); color:white; margin:0 0 1rem 0;}
.hero .eyebrow {font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;font-weight:750;opacity:.82;margin-bottom:.25rem;}
.hero h1 {font-size:1.55rem;line-height:1.1;margin:.15rem 0 .35rem;color:white;letter-spacing:-.025em;}
.hero p {color:rgba(255,255,255,.88);margin:0;font-size:.93rem;line-height:1.35;}
.soft-card {border:1px solid #E6EBF1;border-radius:16px;padding:.85rem .95rem;background:#FAFBFD;min-height:92px;}
.soft-card .num {font-size:.72rem;letter-spacing:.1em;color:#43818d;font-weight:700;}
.soft-card h3 {font-size:1rem;margin:.35rem 0;}
.soft-card p {font-size:.85rem;color:#718096;margin:0;}
div[data-testid="stMetric"] {background:#F8FAFC;border:1px solid #E7ECF2;padding:.62rem .78rem;border-radius:14px;}
.stButton>button,.stFormSubmitButton>button {border-radius:12px;font-weight:600;min-height:2.45rem;}
.section-label {font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;color:#43818d;font-weight:750;margin-bottom:.25rem;}
.data-panel {border:1px solid #E6EBF1;border-radius:16px;padding:1rem 1.1rem;background:#FBFCFE;}
.kpi-note {font-size:.78rem;color:#718096;}
</style>
""", unsafe_allow_html=True)

# ----------------------------- Database & migration -------------------------
def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def norm(v) -> str:
    return re.sub(r"\s+", " ", str(v or "").strip()).casefold()


def build_source_fingerprint(record: dict) -> str:
    """Create an idempotency key for the same retailer source observation."""
    retailer = norm(record.get("retailer") or record.get("source_name"))
    source_url = norm(record.get("source_url")).rstrip("/")
    if source_url:
        identity = f"{retailer}|{source_url}"
    else:
        identity = "|".join([
            retailer,
            norm(record.get("original_product_name") or record.get("product_name")),
            norm(record.get("original_brand") or record.get("brand")),
            norm(record.get("original_model_number") or record.get("model_number")),
            norm(record.get("original_colour") or record.get("colour")),
        ])
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


SAMPLE_MASTERS_V13 = [
    ("MDM-V13-001", "Sonicare Electric Toothbrush", "Sonicare", "HX6511/50", "White", "Electric Toothbrush", "Sonic", "Yes", "Lithium-ion", "Daily Clean; Sensitive", "USB-C", "Not Disclosed", "https://s.taobao.com/search?q=HX6511%2F50", "Seeded portfolio example", "Approved"),
    ("MDM-V13-002", "Panasonic Electric Toothbrush", "Panasonic", "EW-DC31", "Black", "Electric Toothbrush", "Not Disclosed", "Not Disclosed", "Not Disclosed", "Not Disclosed", "Not Disclosed", "Not Disclosed", "https://www.lazada.com.my/catalog/?q=EW-DC31", "Seeded portfolio example", "Approved"),
]

SAMPLE_RAW_V13 = [
    {
        "record_id": "RAW-V13-001", "retailer": "Taobao", "source_url": "https://s.taobao.com/search?q=HX6511%2F50",
        "original_product_name": "飞利浦 Sonicare 充电式声波震动牙刷", "original_brand": "飞利浦",
        "original_model_number": "HX6511/50", "original_colour": "白色", "original_technology": "声波震动",
        "original_rechargeable": "充电式", "original_battery_type": "锂离子电池",
        "original_cleaning_modes": "日常清洁;敏感模式", "original_charging_interface": "USB-C",
        "original_description": "演示用原始中文资料；产品资料须以实际来源为准。", "product_type": "Electric Toothbrush",
    },
    {
        "record_id": "RAW-V13-002", "retailer": "Lazada", "source_url": "https://www.lazada.com.my/catalog/?q=EW-DC31",
        "original_product_name": "松下电动牙刷 EW-DC31 黑色", "original_brand": "松下",
        "original_model_number": "EW-DC31", "original_colour": "黑色", "original_technology": "",
        "original_rechargeable": "", "original_battery_type": "", "original_cleaning_modes": "",
        "original_charging_interface": "", "original_description": "演示用原始中文资料；产品资料须以实际来源为准。", "product_type": "Electric Toothbrush",
    },
    {
        "record_id": "RAW-V13-003", "retailer": "Taobao", "source_url": "https://s.taobao.com/search?q=HX6511%2F50+black",
        "original_product_name": "飞利浦 Sonicare 声波震动牙刷 黑色", "original_brand": "飞利浦 Sonicare",
        "original_model_number": "HX6511/50", "original_colour": "黑色", "original_technology": "声波震动",
        "original_rechargeable": "充电式", "original_battery_type": "", "original_cleaning_modes": "日常清洁",
        "original_charging_interface": "USB-C", "original_description": "演示用颜色冲突案例，不代表真实型号颜色组合。", "product_type": "Electric Toothbrush",
    },
    {
        "record_id": "RAW-V13-004", "retailer": "Taobao", "source_url": "https://s.taobao.com/search?q=NewWave+NW-500",
        "original_product_name": "NewWave 清洁型电动牙刷 NW-500 蓝色", "original_brand": "NewWave",
        "original_model_number": "NW-500", "original_colour": "蓝色", "original_technology": "声波",
        "original_rechargeable": "可充电", "original_battery_type": "", "original_cleaning_modes": "日常清洁",
        "original_charging_interface": "USB-C", "original_description": "演示用未登记品牌案例；品牌身份需人工核实。", "product_type": "Electric Toothbrush",
    },
    {
        "record_id": "RAW-V13-005", "retailer": "Lazada", "source_url": "https://www.lazada.com.my/catalog/?q=YouSmile+YS-01",
        "original_product_name": "YouSmile 智能电动牙刷 YS-01 奶白色", "original_brand": "YouSmile",
        "original_model_number": "YS-01", "original_colour": "奶白色", "original_technology": "声波",
        "original_rechargeable": "可充电", "original_battery_type": "锂电池", "original_cleaning_modes": "美白;敏感模式",
        "original_charging_interface": "USB-C", "original_description": "演示用未登记品牌及未登记颜色词条案例。", "product_type": "Electric Toothbrush",
    },
    {
        "record_id": "RAW-V13-006", "retailer": "Taobao", "source_url": "https://s.taobao.com/search?q=Panasonic+electric+toothbrush",
        "original_product_name": "松下电动牙刷 黑色", "original_brand": "松下",
        "original_model_number": "", "original_colour": "黑色", "original_technology": "", "original_rechargeable": "",
        "original_battery_type": "", "original_cleaning_modes": "", "original_charging_interface": "",
        "original_description": "演示用缺失型号案例；需要补充来源证据。", "product_type": "Electric Toothbrush",
    },
]

DICTIONARY_SEEDS = [
    # Brand aliases. Philips is mapped to the project's approved brand label "Sonicare" as explicitly specified by the project owner.
    ("brand", "飞利浦", "Sonicare"), ("brand", "飞利浦 Sonicare", "Sonicare"),
    ("brand", "Philips", "Sonicare"), ("brand", "Philips Sonicare", "Sonicare"), ("brand", "Sonicare", "Sonicare"),
    ("brand", "松下", "Panasonic"), ("brand", "Panasonic", "Panasonic"),
    ("brand", "YouSmile", "YouSmile"), ("brand", "NewWave", "NewWave"),
    ("brand", "欧乐B", "Oral-B"), ("brand", "Oral-B", "Oral-B"),
    # Colour aliases
    ("colour", "白", "White"), ("colour", "白色", "White"), ("colour", "White", "White"),
    ("colour", "黑", "Black"), ("colour", "黑色", "Black"), ("colour", "Black", "Black"),
    ("colour", "粉色", "Pink"), ("colour", "Pink", "Pink"),
    ("colour", "蓝色", "Blue"), ("colour", "Blue", "Blue"),
    ("colour", "银色", "Silver"), ("colour", "Silver", "Silver"),
    ("colour", "绿色", "Green"), ("colour", "Green", "Green"),
    # Technology aliases
    ("technology", "声波震动", "Sonic"), ("technology", "声波振动", "Sonic"), ("technology", "声波", "Sonic"), ("technology", "Sonic", "Sonic"),
    ("technology", "旋转震动", "Oscillating-Rotating"), ("technology", "旋转式", "Oscillating-Rotating"),
    ("technology", "Oscillating-Rotating", "Oscillating-Rotating"),
    # Rechargeable aliases
    ("rechargeable", "充电式", "Yes"), ("rechargeable", "可充电", "Yes"), ("rechargeable", "Yes", "Yes"),
    ("rechargeable", "不可充电", "No"), ("rechargeable", "No", "No"),
    # Battery type aliases
    ("battery_type", "锂离子电池", "Lithium-ion"), ("battery_type", "锂电池", "Lithium-ion"),
    ("battery_type", "Lithium-ion", "Lithium-ion"),
    # Cleaning mode aliases
    ("cleaning_modes", "日常清洁", "Daily Clean"), ("cleaning_modes", "Daily Clean", "Daily Clean"),
    ("cleaning_modes", "敏感模式", "Sensitive"), ("cleaning_modes", "敏感", "Sensitive"), ("cleaning_modes", "Sensitive", "Sensitive"),
    ("cleaning_modes", "美白", "Whitening"), ("cleaning_modes", "美白模式", "Whitening"), ("cleaning_modes", "Whitening", "Whitening"),
    ("cleaning_modes", "牙龈护理", "Gum Care"), ("cleaning_modes", "Gum Care", "Gum Care"),
    ("technology", "Not Disclosed", "Not Disclosed"), ("rechargeable", "Not Disclosed", "Not Disclosed"),
    ("battery_type", "Not Disclosed", "Not Disclosed"), ("cleaning_modes", "Not Disclosed", "Not Disclosed"),
    ("charging_interface", "Not Disclosed", "Not Disclosed"), ("movement_rate", "Not Disclosed", "Not Disclosed"),
    # Charging interface aliases
    ("charging_interface", "USB-C", "USB-C"), ("charging_interface", "Type-C", "USB-C"),
    ("charging_interface", "USB-A", "USB-A"), ("charging_interface", "Charging Base", "Charging Base/Stand"),
    # Product name mappings for bundled demonstration observations only; arbitrary titles require human translation review.
    ("product_name", "飞利浦 Sonicare 充电式声波震动牙刷", "Sonicare Rechargeable Sonic Electric Toothbrush"),
    ("product_name", "松下电动牙刷 EW-DC31 黑色", "Panasonic Electric Toothbrush EW-DC31 - Black"),
    ("product_name", "飞利浦 Sonicare 声波震动牙刷 黑色", "Sonicare Sonic Electric Toothbrush - Black"),
]

RAW_ORIGINAL_FIELDS = {
    "original_product_name": "product_name", "original_brand": "brand", "original_model_number": "model_number",
    "original_mpn": "mpn", "original_sku": "sku", "original_gtin": "gtin", "original_colour": "colour",
    "original_description": "description", "original_technology": "technology", "original_rechargeable": "rechargeable",
    "original_battery_type": "battery_type", "original_cleaning_modes": "cleaning_modes",
    "original_charging_interface": "charging_interface", "original_movement_rate": "movement_rate",
}


def build_demo_112_dataset():
    """Return 10 extra MDM products and 106 extra raw observations (6 legacy seeds + 106 = 112)."""
    products = [
        {"brand":"Sonicare","model":"HX6530/10","colour":"Pink","cn_brand":"飞利浦","cn_colour":"粉色","title":"飞利浦 Sonicare 声波电动牙刷"},
        {"brand":"Sonicare","model":"HX6803/63","colour":"Black","cn_brand":"飞利浦","cn_colour":"黑色","title":"飞利浦 Sonicare 护龈电动牙刷"},
        {"brand":"Sonicare","model":"HX9911/88","colour":"White","cn_brand":"Philips Sonicare","cn_colour":"白色","title":"Philips Sonicare 智能声波牙刷"},
        {"brand":"Sonicare","model":"HX3651/12","colour":"Blue","cn_brand":"飞利浦","cn_colour":"蓝色","title":"飞利浦 Sonicare 充电牙刷"},
        {"brand":"Panasonic","model":"EW-DP52","colour":"Silver","cn_brand":"松下","cn_colour":"银色","title":"松下声波电动牙刷"},
        {"brand":"Panasonic","model":"EW-DL82","colour":"White","cn_brand":"松下","cn_colour":"白色","title":"松下电动牙刷"},
        {"brand":"Panasonic","model":"EW-DM81","colour":"Blue","cn_brand":"松下","cn_colour":"蓝色","title":"松下便携式电动牙刷"},
        {"brand":"Oral-B","model":"D100.413.2K","colour":"White","cn_brand":"欧乐B","cn_colour":"白色","title":"欧乐B 旋转式电动牙刷"},
        {"brand":"Oral-B","model":"PRO2-2000","colour":"Black","cn_brand":"Oral-B","cn_colour":"黑色","title":"Oral-B 电动牙刷"},
        {"brand":"YouSmile","model":"YS-02","colour":"Pink","cn_brand":"YouSmile","cn_colour":"粉色","title":"YouSmile 智能电动牙刷"},
    ]
    extra_masters = []
    for i, p in enumerate(products, start=1):
        extra_masters.append((
            f"MDM-DEMO-{i:03d}", f"{p['brand']} Electric Toothbrush {p['model']}", p["brand"], p["model"], p["colour"],
            "Electric Toothbrush", "Sonic" if p["brand"] != "Oral-B" else "Oscillating-Rotating", "Yes", "Lithium-ion",
            "Daily Clean; Sensitive", "USB-C", "Not Disclosed",
            f"https://example.com/demo-mdm/{p['model']}", "Synthetic portfolio catalogue example", "Approved", now_utc(), now_utc()
        ))

    rows = []
    # 80 records that can pass the Python exact Brand + Model + Colour identity gate.
    for n in range(7, 87):
        p = products[(n - 7) % len(products)]
        retailer = "Taobao" if n % 2 else "Lazada"
        brand = p["cn_brand"]
        model = p["model"]
        colour = p["cn_colour"]
        features = ["声波震动", "充电式", "锂离子电池", "日常清洁;敏感模式", "USB-C"]
        if p["brand"] == "Oral-B": features[0] = "旋转震动"
        rows.append({
            "record_id": f"RAW-DEMO-{n:03d}", "retailer": retailer,
            "source_url": f"https://{('s.taobao.com/search' if retailer=='Taobao' else 'www.lazada.com.my/catalog/')}?q={model.replace('/', '%2F')}&sample={n}",
            "original_product_name": f"{p['title']} {model} {colour}", "original_brand": brand,
            "original_model_number": model, "original_colour": colour,
            "original_technology": features[0], "original_rechargeable": features[1],
            "original_battery_type": features[2], "original_cleaning_modes": features[3],
            "original_charging_interface": features[4], "original_description": "Synthetic demonstration observation; not collected from a live retailer page.",
            "product_type": "Electric Toothbrush"
        })

    # 12 identity exceptions: mismatched colour/model or missing primary identity data.
    for n in range(87, 99):
        p = products[(n - 87) % len(products)]
        retailer = "Taobao" if n % 2 else "Lazada"
        model = p["model"]
        colour = p["cn_colour"]
        original_model = model
        original_colour = colour
        if n in (87, 90, 93):
            original_colour = "黑色" if colour != "Black" else "白色"
        elif n in (88, 91, 94):
            original_model = model + "-B"
        elif n in (89, 92):
            original_model = ""
        elif n in (95, 96, 97, 98):
            original_colour = ""
        rows.append({
            "record_id": f"RAW-DEMO-{n:03d}", "retailer": retailer,
            "source_url": f"https://{('s.taobao.com/search' if retailer=='Taobao' else 'www.lazada.com.my/catalog/')}?q={model}&exception={n}",
            "original_product_name": f"{p['title']} {original_model or '型号待确认'} {original_colour}",
            "original_brand": p["cn_brand"], "original_model_number": original_model, "original_colour": original_colour,
            "original_technology": "声波震动", "original_rechargeable": "充电式", "original_battery_type": "锂电池",
            "original_cleaning_modes": "日常清洁", "original_charging_interface": "Type-C",
            "original_description": "Synthetic exception case for identity-field human review.", "product_type": "Electric Toothbrush"
        })

    # 6 complete identities absent from the MDM catalogue: matching must route these to Product Creation review.
    for n in range(99, 105):
        model = f"NW-{500 + (n-99)*10}"
        colour = ["蓝色", "白色", "黑色"][n % 3]
        rows.append({
            "record_id": f"RAW-DEMO-{n:03d}", "retailer": "Taobao" if n % 2 else "Lazada",
            "source_url": f"https://s.taobao.com/search?q={model}&new_product={n}",
            "original_product_name": f"NewWave 智能声波电动牙刷 {model} {colour}", "original_brand": "NewWave",
            "original_model_number": model, "original_colour": colour, "original_technology": "声波",
            "original_rechargeable": "可充电", "original_battery_type": "锂电池", "original_cleaning_modes": "日常清洁",
            "original_charging_interface": "USB-C", "original_description": "Synthetic new-product candidate; MDM absence still requires human confirmation.",
            "product_type": "Electric Toothbrush"
        })

    # 8 unknown dictionary terms: they must stop in Translation Human Review.
    unknown_cases = [
        ("舒齿宝", "舒齿宝电动牙刷 SC-100 黑色", "SC-100", "黑色"),
        ("净齿家", "净齿家声波电动牙刷 JH-20 白色", "JH-20", "白色"),
        ("YouSmile", "YouSmile 智能牙刷 YS-03 奶白色", "YS-03", "奶白色"),
        ("飞利浦", "飞利浦声波牙刷 HX9999/01 薄荷绿", "HX9999/01", "薄荷绿"),
        ("舒齿宝", "舒齿宝便携电动牙刷 SC-200 粉色", "SC-200", "粉色"),
        ("Panasonic", "Panasonic 电动牙刷 EW-Z99 奶白色", "EW-Z99", "奶白色"),
        ("净齿家", "净齿家电动牙刷 JH-30 蓝色", "JH-30", "蓝色"),
        ("飞利浦", "飞利浦声波牙刷 HX8888/77 薄荷绿", "HX8888/77", "薄荷绿"),
    ]
    for n, (brand, title, model, colour) in enumerate(unknown_cases, start=105):
        retailer = "Taobao" if n % 2 else "Lazada"
        rows.append({
            "record_id": f"RAW-DEMO-{n:03d}", "retailer": retailer,
            "source_url": f"https://s.taobao.com/search?q={model}&translation_review={n}",
            "original_product_name": title, "original_brand": brand, "original_model_number": model,
            "original_colour": colour, "original_technology": "声波震动", "original_rechargeable": "可充电",
            "original_battery_type": "锂电池", "original_cleaning_modes": "日常清洁",
            "original_charging_interface": "USB-C", "original_description": "Synthetic unknown dictionary term for translation review.",
            "product_type": "Electric Toothbrush"
        })
    assert len(rows) == 106
    return extra_masters, rows


def backup_before_migration():
    if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
        return None
    try:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_meta'").fetchone()
        version = 0
        if row:
            v = conn.execute("SELECT version FROM schema_meta WHERE id=1").fetchone()
            version = int(v[0]) if v else 0
        conn.close()
        if version >= SCHEMA_VERSION:
            return None
    except Exception:
        version = 0
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = BACKUP_DIR / f"portfolio_demo_pre_v{APP_VERSION.replace('.', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    shutil.copy2(DB_PATH, backup_path)
    return backup_path


def init_db():
    backup_path = backup_before_migration()
    conn = db()
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS schema_meta (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL)")
    cur.execute("INSERT OR IGNORE INTO schema_meta (id,version) VALUES (1,0)")

    cur.execute("""CREATE TABLE IF NOT EXISTS masters (
        mdm_id TEXT PRIMARY KEY, product_name TEXT, brand TEXT, model_number TEXT, colour TEXT,
        product_type TEXT, technology TEXT, rechargeable TEXT, battery_type TEXT,
        cleaning_modes TEXT, charging_interface TEXT, movement_rate TEXT, source_url TEXT,
        creation_notes TEXT, status TEXT, created_at TEXT, approved_at TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS raw_records (
        record_id TEXT PRIMARY KEY, source_name TEXT, source_url TEXT, captured_at TEXT,
        product_name TEXT, brand TEXT, model_number TEXT, mpn TEXT, sku TEXT, gtin TEXT,
        colour TEXT, description TEXT, image_urls TEXT, product_type TEXT, crawl_status TEXT, is_demo INTEGER,
        technology TEXT DEFAULT '', rechargeable TEXT DEFAULT '', battery_type TEXT DEFAULT '',
        cleaning_modes TEXT DEFAULT '', charging_interface TEXT DEFAULT '', movement_rate TEXT DEFAULT '')""")
    cur.execute("""CREATE TABLE IF NOT EXISTS raw_images (
        image_id TEXT PRIMARY KEY, record_id TEXT, source_url TEXT, local_path TEXT,
        content_type TEXT, file_size INTEGER, sha256 TEXT, image_role TEXT, download_status TEXT, error_message TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS match_events (
        event_id TEXT PRIMARY KEY, record_id TEXT, decision TEXT, mdm_id TEXT, evidence TEXT, created_at TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS reviews (
        review_id TEXT PRIMARY KEY, record_id TEXT, decision TEXT, mdm_id TEXT,
        issue_field TEXT, root_cause TEXT, notes TEXT, created_at TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS feedback (
        feedback_id TEXT PRIMARY KEY, related_id TEXT, issue_field TEXT, root_cause TEXT,
        corrective_action TEXT, regression_test TEXT, created_at TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS qc_runs (
        qc_id TEXT PRIMARY KEY, result_json TEXT, created_at TEXT)""")

    # v1.3 additive migration: keep all existing rows and their original tables.
    raw_cols = {r[1] for r in cur.execute("PRAGMA table_info(raw_records)").fetchall()}
    new_raw_cols = {
        "technology": "TEXT DEFAULT ''", "rechargeable": "TEXT DEFAULT ''", "battery_type": "TEXT DEFAULT ''",
        "cleaning_modes": "TEXT DEFAULT ''", "charging_interface": "TEXT DEFAULT ''", "movement_rate": "TEXT DEFAULT ''",
        "retailer": "TEXT DEFAULT ''", "original_product_name": "TEXT DEFAULT ''", "original_brand": "TEXT DEFAULT ''",
        "original_model_number": "TEXT DEFAULT ''", "original_mpn": "TEXT DEFAULT ''", "original_sku": "TEXT DEFAULT ''",
        "original_gtin": "TEXT DEFAULT ''", "original_colour": "TEXT DEFAULT ''", "original_description": "TEXT DEFAULT ''",
        "original_technology": "TEXT DEFAULT ''", "original_rechargeable": "TEXT DEFAULT ''", "original_battery_type": "TEXT DEFAULT ''",
        "original_cleaning_modes": "TEXT DEFAULT ''", "original_charging_interface": "TEXT DEFAULT ''", "original_movement_rate": "TEXT DEFAULT ''",
        "translation_status": "TEXT DEFAULT ''", "translation_version": "TEXT DEFAULT ''", "translation_notes": "TEXT DEFAULT ''",
        "batch_id": "TEXT DEFAULT ''", "source_fingerprint": "TEXT DEFAULT ''", "original_extra_fields": "TEXT DEFAULT '{}'",
    }
    for col, decl in new_raw_cols.items():
        if col not in raw_cols:
            cur.execute(f"ALTER TABLE raw_records ADD COLUMN {col} {decl}")

    # v1.4: lightweight Python batch ingestion and row-level retry tracking.
    cur.execute("""CREATE TABLE IF NOT EXISTS ingestion_batches (
        batch_id TEXT PRIMARY KEY, source_type TEXT NOT NULL, source_file TEXT NOT NULL,
        default_retailer TEXT DEFAULT '', total_records INTEGER NOT NULL DEFAULT 0,
        imported_records INTEGER NOT NULL DEFAULT 0, duplicate_records INTEGER NOT NULL DEFAULT 0,
        failed_records INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'Pending',
        created_at TEXT NOT NULL, completed_at TEXT DEFAULT ''
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS ingestion_batch_items (
        item_id TEXT PRIMARY KEY, batch_id TEXT NOT NULL, row_number INTEGER NOT NULL,
        row_payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
        record_id TEXT DEFAULT '', message TEXT DEFAULT '', created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, UNIQUE(batch_id,row_number),
        FOREIGN KEY(batch_id) REFERENCES ingestion_batches(batch_id)
    )""")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ingestion_batch_items_status ON ingestion_batch_items(batch_id,status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_raw_source_fingerprint ON raw_records(source_fingerprint)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_raw_batch_id ON raw_records(batch_id)")

    # Backfill source fingerprints for existing records so re-uploading an old source row is idempotent.
    existing_raw = cur.execute("SELECT * FROM raw_records").fetchall()
    for raw_row in existing_raw:
        raw_dict_for_hash = dict(raw_row)
        if not raw_dict_for_hash.get("source_fingerprint"):
            fingerprint = build_source_fingerprint(raw_dict_for_hash)
            cur.execute("UPDATE raw_records SET source_fingerprint=? WHERE record_id=?", (fingerprint, raw_dict_for_hash["record_id"]))

    cur.execute("""CREATE TABLE IF NOT EXISTS term_dictionary (
        mapping_id TEXT PRIMARY KEY, field_key TEXT NOT NULL, source_term TEXT NOT NULL,
        standard_value TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Approved',
        approved_by TEXT DEFAULT '', notes TEXT DEFAULT '', version TEXT DEFAULT '',
        created_at TEXT, updated_at TEXT, UNIQUE(field_key,source_term))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS translation_reviews (
        review_id TEXT PRIMARY KEY, record_id TEXT NOT NULL, field_key TEXT NOT NULL,
        source_term TEXT NOT NULL, proposed_value TEXT DEFAULT '', reason TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'Pending', reviewer_notes TEXT DEFAULT '', created_at TEXT, reviewed_at TEXT)""")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_translation_review_status ON translation_reviews(status)")
    cur.execute("UPDATE translation_reviews SET status='Superseded',reviewer_notes='Product Name is preserved as descriptive source text in v1.5; controlled identity fields are validated separately.',reviewed_at=? WHERE field_key='product_name' AND status='Pending'", (now_utc(),))
    cur.execute("""CREATE TABLE IF NOT EXISTS qc_subject_results (
        result_id TEXT PRIMARY KEY, qc_id TEXT NOT NULL, subject_type TEXT NOT NULL,
        subject_id TEXT NOT NULL, mdm_id TEXT DEFAULT '', status TEXT NOT NULL,
        result_json TEXT NOT NULL, created_at TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS product_relationships (
        relationship_id TEXT PRIMARY KEY, source_mdm_id TEXT NOT NULL, target_mdm_id TEXT NOT NULL,
        relationship_type TEXT NOT NULL, evidence_url TEXT DEFAULT '', status TEXT DEFAULT 'Active')""")

    # Backfill old v1/v1.2 source values into immutable original_* columns.
    for original_col, current_col in RAW_ORIGINAL_FIELDS.items():
        cur.execute(f"UPDATE raw_records SET {original_col}=COALESCE(NULLIF({original_col},''), {current_col}, '')")
    cur.execute("UPDATE raw_records SET retailer=COALESCE(NULLIF(retailer,''),source_name,'')")
    cur.execute("UPDATE raw_records SET translation_status='Legacy - needs review' WHERE COALESCE(translation_status,'')=''")

    # Approved dictionary seed values. Existing approved user mappings are never overwritten.
    for field_key, source_term, standard_value in DICTIONARY_SEEDS:
        cur.execute("""INSERT OR IGNORE INTO term_dictionary
            (mapping_id,field_key,source_term,standard_value,status,approved_by,notes,version,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("DCT-" + uuid.uuid5(uuid.NAMESPACE_URL, f"{field_key}|{source_term}").hex[:10].upper(), field_key,
             source_term, standard_value, "Approved", "Project Dictionary", "Seeded project-approved mapping", DICTIONARY_VERSION, now_utc(), now_utc()))

    # Seed the v1.3 examples without deleting or overwriting v1/v1.2 local records.
    for r in SAMPLE_MASTERS_V13:
        cur.execute("""INSERT OR IGNORE INTO masters
            (mdm_id,product_name,brand,model_number,colour,product_type,technology,rechargeable,battery_type,
             cleaning_modes,charging_interface,movement_rate,source_url,creation_notes,status,created_at,approved_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (*r, now_utc(), now_utc()))
    for r in SAMPLE_RAW_V13:
        cur.execute("""INSERT OR IGNORE INTO raw_records
            (record_id,source_name,source_url,captured_at,product_name,brand,model_number,mpn,sku,gtin,colour,description,
             image_urls,product_type,crawl_status,is_demo,technology,rechargeable,battery_type,cleaning_modes,charging_interface,movement_rate,
             retailer,original_product_name,original_brand,original_model_number,original_colour,original_technology,original_rechargeable,
             original_battery_type,original_cleaning_modes,original_charging_interface,original_description,translation_status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (r["record_id"], r["retailer"], r["source_url"], now_utc(), "", "", r["original_model_number"], "", "", "", "", "", "[]",
             r["product_type"], "Demo Snapshot", 1, "", "", "", "", "", "", r["retailer"], r["original_product_name"], r["original_brand"],
             r["original_model_number"], r["original_colour"], r["original_technology"], r["original_rechargeable"], r["original_battery_type"],
             r["original_cleaning_modes"], r["original_charging_interface"], r["original_description"], "Pending Translation"))

    # Seed the extended 112-observation portfolio dataset once. Existing user records are untouched.
    if not cur.execute("SELECT 1 FROM raw_records WHERE record_id='RAW-DEMO-112'").fetchone():
        demo_masters, demo_rows = build_demo_112_dataset()
        for m in demo_masters:
            cur.execute("""INSERT OR IGNORE INTO masters
                (mdm_id,product_name,brand,model_number,colour,product_type,technology,rechargeable,battery_type,
                 cleaning_modes,charging_interface,movement_rate,source_url,creation_notes,status,created_at,approved_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", m)
        for r in demo_rows:
            retailer = r["retailer"]
            cur.execute("""INSERT OR IGNORE INTO raw_records
                (record_id,source_name,source_url,captured_at,product_name,brand,model_number,mpn,sku,gtin,colour,description,
                 image_urls,product_type,crawl_status,is_demo,technology,rechargeable,battery_type,cleaning_modes,charging_interface,movement_rate,
                 retailer,original_product_name,original_brand,original_model_number,original_colour,original_technology,original_rechargeable,
                 original_battery_type,original_cleaning_modes,original_charging_interface,original_description,translation_status,original_extra_fields)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (r["record_id"], retailer, r["source_url"], now_utc(), "", "", r["original_model_number"], "", "", "", "", "",
                 "[]", r["product_type"], "Bundled Demo Dataset", 1, "", "", "", "", "", "", retailer,
                 r["original_product_name"], r["original_brand"], r["original_model_number"], r["original_colour"],
                 r.get("original_technology", ""), r.get("original_rechargeable", ""), r.get("original_battery_type", ""),
                 r.get("original_cleaning_modes", ""), r.get("original_charging_interface", ""), r.get("original_description", ""),
                 "Pending Translation", "{}"))

    # Include the bundled v1.3 examples in duplicate-import protection as well.
    for raw_row in cur.execute("SELECT * FROM raw_records WHERE COALESCE(source_fingerprint,'')=''").fetchall():
        raw_values = dict(raw_row)
        cur.execute("UPDATE raw_records SET source_fingerprint=? WHERE record_id=?",
                    (build_source_fingerprint(raw_values), raw_values["record_id"]))

    # Hide only the known synthetic seed rows from the previous v1 bundle.
    # They remain in SQLite for traceability; user-added / live-crawled records are not touched.
    cur.execute("""UPDATE raw_records
        SET translation_status='Archived', crawl_status='Archived - previous version demo seed'
        WHERE record_id IN ('RAW-0001','RAW-0002','RAW-0003','RAW-0004') AND is_demo=1""")
    cur.execute("""UPDATE masters SET status='Archived - previous version demo seed'
        WHERE mdm_id IN ('MDM-0001','MDM-0002','MDM-0003','MDM-0004')
        AND creation_notes LIKE '%Seeded synthetic master record%'""")

    cur.execute("UPDATE schema_meta SET version=? WHERE id=1", (SCHEMA_VERSION,))
    conn.commit()
    conn.close()
    if backup_path:
        st.sidebar.info(f"v1.4 migration backup created: {backup_path.name}")


def read_df(sql, params=()):
    conn = db(); df = pd.read_sql_query(sql, conn, params=params); conn.close(); return df


def write(sql, params=()):
    conn = db(); conn.execute(sql, params); conn.commit(); conn.close()


def one(sql, params=()):
    conn = db(); row = conn.execute(sql, params).fetchone(); conn.close(); return dict(row) if row else None


def raw_dict(row):
    if not row: return None
    row = dict(row)
    row["image_urls"] = json.loads(row.get("image_urls") or "[]")
    return row


IMPORT_ALIASES = {
    "retailer": {"retailer", "source_name", "来源平台", "零售商", "平台"},
    "source_url": {"source_url", "source_link", "product_url", "url", "link", "来源链接", "商品链接", "产品链接"},
    "original_product_name": {"product_name", "original_product_name", "product_name_original", "name", "产品名称", "商品名称", "品名"},
    "original_brand": {"brand", "original_brand", "brand_original", "品牌", "品牌名称"},
    "original_model_number": {"model_number", "original_model_number", "model", "型号", "产品型号"},
    "original_mpn": {"mpn", "manufacturer_part_number"},
    "original_sku": {"sku", "seller_sku"},
    "original_gtin": {"gtin", "gtin13", "gtin14", "barcode", "条码"},
    "original_colour": {"colour", "color", "original_colour", "original_color", "colour_original", "color_original", "颜色", "产品颜色"},
    "original_technology": {"technology", "brushing_technology", "cleaning_technology", "刷牙技术", "清洁技术"},
    "original_rechargeable": {"rechargeable", "可充电", "是否可充电"},
    "original_battery_type": {"battery_type", "电池类型"},
    "original_cleaning_modes": {"cleaning_modes", "清洁模式", "模式"},
    "original_charging_interface": {"charging_interface", "charging_port", "充电接口", "充电端口"},
    "original_movement_rate": {"movement_rate", "振动频率", "转速"},
    "original_description": {"description", "product_description", "描述", "商品描述", "产品描述"},
}


def normalize_header(value) -> str:
    value = str(value or "").strip().casefold()
    value = re.sub(r"[\s\-/()（）]+", "_", value)
    return value.strip("_")


def canonicalize_import_row(row: dict, default_retailer: str, product_type: str) -> dict:
    normalized = {normalize_header(k): ("" if pd.isna(v) else str(v).strip()) for k, v in row.items()}
    aliases = {target: {normalize_header(a) for a in names} for target, names in IMPORT_ALIASES.items()}
    result = {}
    consumed = set()
    for target, names in aliases.items():
        value = ""
        for key in names:
            if key in normalized and normalized[key]:
                value = normalized[key]
                consumed.add(key)
                break
        result[target] = value
    result["retailer"] = result.get("retailer") or default_retailer or "CSV/Excel Upload"
    result["product_type"] = product_type
    result["original_extra_fields"] = {
        str(k): v for k, v in normalized.items()
        if k not in consumed and v and k not in {"product_type", "类别", "产品类别"}
    }
    return result


def create_ingestion_batch(source_type: str, source_file: str, default_retailer: str, rows: list[dict]) -> str:
    batch_id = "BATCH-" + datetime.now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()
    conn = db()
    conn.execute("""INSERT INTO ingestion_batches
        (batch_id,source_type,source_file,default_retailer,total_records,status,created_at)
        VALUES (?,?,?,?,?,'Pending',?)""",
        (batch_id, source_type, source_file, default_retailer, len(rows), now_utc()))
    for row_number, payload in enumerate(rows, start=1):
        conn.execute("""INSERT INTO ingestion_batch_items
            (item_id,batch_id,row_number,row_payload,status,record_id,message,created_at,updated_at)
            VALUES (?,?,?,?,'Pending','','',?,?)""",
            ("BITEM-" + uuid.uuid4().hex[:10].upper(), batch_id, row_number,
             json.dumps(payload, ensure_ascii=False), now_utc(), now_utc()))
    conn.commit()
    conn.close()
    return batch_id


def refresh_ingestion_batch(batch_id: str) -> dict:
    counts = read_df("SELECT status,COUNT(*) AS n FROM ingestion_batch_items WHERE batch_id=? GROUP BY status", (batch_id,))
    status_counts = dict(zip(counts.status, counts.n)) if not counts.empty else {}
    total = sum(int(v) for v in status_counts.values())
    pending = int(status_counts.get("Pending", 0)) + int(status_counts.get("Processing", 0))
    imported = int(status_counts.get("Imported", 0))
    duplicates = int(status_counts.get("Skipped Duplicate", 0))
    failed = int(status_counts.get("Failed", 0))
    if pending:
        status = "Processing" if status_counts.get("Processing", 0) else "Pending"
        completed_at = ""
    elif failed:
        status = "Failed"
        completed_at = now_utc()
    else:
        status = "Completed"
        completed_at = now_utc()
    write("""UPDATE ingestion_batches SET total_records=?,imported_records=?,duplicate_records=?,
        failed_records=?,status=?,completed_at=? WHERE batch_id=?""",
        (total, imported, duplicates, failed, status, completed_at, batch_id))
    return {"total": total, "imported": imported, "duplicates": duplicates, "failed": failed, "pending": pending, "status": status}


def process_ingestion_batch(batch_id: str, retry_failed: bool = False, chunk_size: int = 100) -> dict:
    # Recover rows left mid-processing by an interrupted app session.
    write("UPDATE ingestion_batch_items SET status='Pending',updated_at=? WHERE batch_id=? AND status='Processing'", (now_utc(), batch_id))
    if retry_failed:
        write("UPDATE ingestion_batch_items SET status='Pending',message='',updated_at=? WHERE batch_id=? AND status='Failed'", (now_utc(), batch_id))
    items = read_df("SELECT * FROM ingestion_batch_items WHERE batch_id=? AND status='Pending' ORDER BY row_number", (batch_id,))
    if items.empty:
        return refresh_ingestion_batch(batch_id)
    write("UPDATE ingestion_batches SET status='Processing',completed_at='' WHERE batch_id=?", (batch_id,))
    progress = st.progress(0, text="Processing batch records...")
    processed = 0
    total = len(items)
    for offset in range(0, total, max(1, chunk_size)):
        chunk = items.iloc[offset:offset + chunk_size]
        for _, item in chunk.iterrows():
            write("UPDATE ingestion_batch_items SET status='Processing',updated_at=? WHERE item_id=?",
                  (now_utc(), item["item_id"]))
            try:
                payload = json.loads(item["row_payload"])
                meaningful = any(str(payload.get(k) or "").strip() for k in (
                    "original_product_name", "original_brand", "original_model_number", "source_url"))
                if not meaningful:
                    raise ValueError("No usable Product Name, Brand, Model Number or Source Link was provided.")
                fingerprint = build_source_fingerprint(payload)
                existing = one("SELECT record_id FROM raw_records WHERE source_fingerprint=? LIMIT 1", (fingerprint,))
                if existing:
                    write("""UPDATE ingestion_batch_items SET status='Skipped Duplicate',record_id=?,
                        message='Same retailer/source link or source identity already exists; no new raw record was created.',updated_at=?
                        WHERE item_id=?""", (existing["record_id"], now_utc(), item["item_id"]))
                else:
                    rid = "RAW-IMP-" + uuid.uuid4().hex[:8].upper()
                    retailer = payload.get("retailer") or "CSV/Excel Upload"
                    originals = {key: payload.get(key, "") for key in (
                        "original_product_name", "original_brand", "original_model_number", "original_mpn",
                        "original_sku", "original_gtin", "original_colour", "original_description",
                        "original_technology", "original_rechargeable", "original_battery_type",
                        "original_cleaning_modes", "original_charging_interface", "original_movement_rate")}
                    conn = db()
                    columns = [
                        "record_id", "source_name", "source_url", "captured_at", "product_name", "brand", "model_number",
                        "mpn", "sku", "gtin", "colour", "description", "image_urls", "product_type", "crawl_status", "is_demo",
                        "technology", "rechargeable", "battery_type", "cleaning_modes", "charging_interface", "movement_rate",
                        "retailer", *originals.keys(), "translation_status", "batch_id", "source_fingerprint", "original_extra_fields"
                    ]
                    values = [
                        rid, retailer, payload.get("source_url", ""), now_utc(), "", "", originals["original_model_number"],
                        "", "", "", "", "", "[]", payload.get("product_type", "Electric Toothbrush"),
                        "CSV/Excel Import", 0, "", "", "", "", "", "", retailer,
                        *originals.values(), "Pending Translation", batch_id, fingerprint,
                        json.dumps(payload.get("original_extra_fields", {}), ensure_ascii=False)
                    ]
                    placeholders = ",".join(["?"] * len(columns))
                    conn.execute(f"INSERT INTO raw_records ({','.join(columns)}) VALUES ({placeholders})", values)
                    conn.commit()
                    conn.close()
                    write("""UPDATE ingestion_batch_items SET status='Imported',record_id=?,
                        message='Saved to Raw Staging; ready for Translation.',updated_at=? WHERE item_id=?""",
                        (rid, now_utc(), item["item_id"]))
            except Exception as exc:
                write("""UPDATE ingestion_batch_items SET status='Failed',message=?,updated_at=?
                    WHERE item_id=?""", (str(exc)[:500], now_utc(), item["item_id"]))
            processed += 1
        progress.progress(min(processed / total, 1.0), text=f"Processed {processed} of {total} records")
    progress.empty()
    return refresh_ingestion_batch(batch_id)


def save_raw(data):
    rid = "RAW-LIVE-" + uuid.uuid4().hex[:8].upper()
    originals = {
        "original_product_name": data.get("product_name", ""), "original_brand": data.get("brand", ""),
        "original_model_number": data.get("model_number", ""), "original_mpn": data.get("mpn", ""),
        "original_sku": data.get("sku", ""), "original_gtin": data.get("gtin", ""), "original_colour": data.get("colour", ""),
        "original_description": data.get("description", ""), "original_technology": data.get("technology", ""),
        "original_rechargeable": data.get("rechargeable", ""), "original_battery_type": data.get("battery_type", ""),
        "original_cleaning_modes": data.get("cleaning_modes", ""), "original_charging_interface": data.get("charging_interface", ""),
        "original_movement_rate": data.get("movement_rate", ""),
    }
    cols = ["record_id","source_name","source_url","captured_at","product_name","brand","model_number","mpn","sku","gtin","colour","description","image_urls","product_type","crawl_status","is_demo","technology","rechargeable","battery_type","cleaning_modes","charging_interface","movement_rate","retailer"] + list(originals.keys()) + ["translation_status"]
    values = [rid, data.get("source_name", ""), data["source_url"], data.get("captured_at", now_utc()), "", "", originals["original_model_number"], "", "", "", "", "", json.dumps(data.get("image_urls", [])), data.get("product_type", "Electric Toothbrush"), data.get("crawl_status", "Live Crawl"), 0, "", "", "", "", "", "", data.get("source_name", "")]
    values += list(originals.values()) + ["Pending Translation"]
    placeholders = ",".join(["?"] * len(cols))
    write(f"INSERT INTO raw_records ({','.join(cols)}) VALUES ({placeholders})", tuple(values))
    return rid

# ----------------------------- Dictionary engine -----------------------------
FIELD_LABELS = {
    "product_name": "Product Name", "brand": "Brand", "colour": "Colour", "technology": "Brushing Technology",
    "rechargeable": "Rechargeable", "battery_type": "Battery Type", "cleaning_modes": "Cleaning Modes",
    "charging_interface": "Charging Interface", "movement_rate": "Movement Rate",
}
FIELD_SOURCE_COLUMNS = {
    "product_name": "original_product_name", "brand": "original_brand", "colour": "original_colour",
    "technology": "original_technology", "rechargeable": "original_rechargeable", "battery_type": "original_battery_type",
    "cleaning_modes": "original_cleaning_modes", "charging_interface": "original_charging_interface", "movement_rate": "original_movement_rate",
}
FIELD_TARGET_COLUMNS = {
    "product_name": "product_name", "brand": "brand", "colour": "colour", "technology": "technology",
    "rechargeable": "rechargeable", "battery_type": "battery_type", "cleaning_modes": "cleaning_modes",
    "charging_interface": "charging_interface", "movement_rate": "movement_rate",
}
IDENTITY_FIELDS = [("brand", "Brand"), ("model_number", "Model Number"), ("colour", "Colour")]
FEATURE_FIELDS = [("technology", "Brushing Technology"), ("rechargeable", "Rechargeable"), ("battery_type", "Battery Type"),
                  ("cleaning_modes", "Cleaning Modes"), ("charging_interface", "Charging Interface"), ("movement_rate", "Movement Rate")]
MISSING_VALUES = {"", "not disclosed", "unknown", "n/a", "na", "not available"}


def is_captured(value):
    return norm(value) not in MISSING_VALUES


def dictionary_map(field_key, source_term):
    if not str(source_term or "").strip(): return None
    mappings = read_df("SELECT source_term,standard_value FROM term_dictionary WHERE field_key=? AND status='Approved'", (field_key,))
    match = mappings[mappings.source_term.map(norm) == norm(source_term)]
    return str(match.iloc[0].standard_value) if not match.empty else None


def split_feature_terms(value):
    return [x.strip() for x in re.split(r"[;；、,，|]+", str(value or "")) if x.strip()]


def add_translation_review(record_id, field_key, source_term, reason):
    exists = one("SELECT review_id FROM translation_reviews WHERE record_id=? AND field_key=? AND source_term=? AND status='Pending'", (record_id, field_key, source_term))
    if not exists:
        write("INSERT INTO translation_reviews VALUES (?,?,?,?,?,?,?,?,?,?)", (
            "TR-" + uuid.uuid4().hex[:10].upper(), record_id, field_key, source_term, "", reason, "Pending", "", now_utc(), ""))


def standardize_record(record_id):
    record = one("SELECT * FROM raw_records WHERE record_id=?", (record_id,))
    if not record: return {"status": "Not Found", "unmapped": []}
    updates = {}
    unmapped = []
    for field_key, source_col in FIELD_SOURCE_COLUMNS.items():
        raw_value = str(record.get(source_col) or "").strip()
        target_col = FIELD_TARGET_COLUMNS[field_key]
        if not raw_value:
            updates[target_col] = ""
            continue
        # Product titles are descriptive text, not a controlled identity dictionary.
        # Keep the original title when an exact approved title mapping is unavailable.
        if field_key == "product_name":
            mapped_title = dictionary_map(field_key, raw_value)
            updates[target_col] = mapped_title if mapped_title is not None else raw_value
            continue
        if field_key == "movement_rate" and not re.search(r"[\u4e00-\u9fff]", raw_value):
            updates[target_col] = raw_value
            continue
        terms = split_feature_terms(raw_value) if field_key == "cleaning_modes" else [raw_value]
        mapped_terms = []
        field_unmapped = []
        for term in terms:
            mapped = dictionary_map(field_key, term)
            if mapped is None:
                reason = "No exact approved Dictionary mapping exists. Human review is required; the system will not guess."
                add_translation_review(record_id, field_key, term, reason)
                unmapped.append({"field": field_key, "term": term})
                field_unmapped.append(term)
            else:
                mapped_terms.append(mapped)
        updates[target_col] = "; ".join(mapped_terms) if not field_unmapped else ""

    # Model Number is copied verbatim. It is never translated, normalized by AI, or stripped of suffixes.
    updates["model_number"] = str(record.get("original_model_number") or "")
    updates["mpn"] = str(record.get("original_mpn") or record.get("mpn") or "")
    updates["sku"] = str(record.get("original_sku") or record.get("sku") or "")
    updates["gtin"] = str(record.get("original_gtin") or record.get("gtin") or "")

    all_pending = read_df("SELECT field_key,source_term FROM translation_reviews WHERE record_id=? AND status='Pending'", (record_id,))
    has_pending = not all_pending.empty or bool(unmapped)
    set_parts = [f"{col}=?" for col in updates]
    vals = list(updates.values())
    set_parts += ["translation_status=?", "translation_version=?", "translation_notes=?"]
    vals += ["Pending Human Review" if has_pending else "Verified", DICTIONARY_VERSION,
             f"{len(unmapped)} unmapped controlled term(s)" if has_pending else "Approved controlled terms verified by Python Dictionary lookup."]
    vals.append(record_id)
    write(f"UPDATE raw_records SET {','.join(set_parts)} WHERE record_id=?", tuple(vals))
    return {"status": "Pending Human Review" if has_pending else "Verified", "unmapped": unmapped}


def standardize_all_pending():
    records = read_df("SELECT record_id FROM raw_records WHERE translation_status IN ('Pending Translation','Legacy - needs review','Pending Human Review') ORDER BY captured_at")
    results = []
    for rid in records.record_id.tolist():
        results.append((rid, standardize_record(rid)))
    return results


def approve_translation_mapping(review_id, standard_value, reviewer_notes, reviewer_name="Portfolio Reviewer"):
    item = one("SELECT * FROM translation_reviews WHERE review_id=?", (review_id,))
    if not item: return False, "Review item not found."
    if not standard_value.strip(): return False, "Enter an approved English standard value."
    write("""INSERT INTO term_dictionary
        (mapping_id,field_key,source_term,standard_value,status,approved_by,notes,version,created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(field_key,source_term) DO UPDATE SET standard_value=excluded.standard_value,status='Approved',approved_by=excluded.approved_by,notes=excluded.notes,version=excluded.version,updated_at=excluded.updated_at""",
        ("DCT-" + uuid.uuid4().hex[:10].upper(), item["field_key"], item["source_term"], standard_value.strip(), "Approved",
         reviewer_name, reviewer_notes.strip(), DICTIONARY_VERSION, now_utc(), now_utc()))
    write("UPDATE translation_reviews SET status='Approved',proposed_value=?,reviewer_notes=?,reviewed_at=? WHERE field_key=? AND source_term=? AND status='Pending'",
          (standard_value.strip(), reviewer_notes.strip(), now_utc(), item["field_key"], item["source_term"]))
    # Re-run standardization for all records that use this newly approved term.
    affected = read_df("SELECT record_id FROM raw_records WHERE translation_status!='Verified'")
    for rid in affected.record_id.tolist():
        standardize_record(rid)
    return True, "Mapping approved and dictionary updated."

# ----------------------------- Matching engine -------------------------------
def compare(incoming, master, field):
    a, b = norm(incoming.get(field)), norm(master.get(field))
    if not a or not b: return "Missing"
    return "Match" if a == b else "Conflict"


def evaluate(incoming, masters):
    candidates = []
    for master in masters:
        brand_same = bool(norm(incoming.get("brand"))) and norm(incoming.get("brand")) == norm(master.get("brand"))
        model_same = bool(norm(incoming.get("model_number"))) and norm(incoming.get("model_number")) == norm(master.get("model_number"))
        if brand_same or model_same:
            c = {"MDM ID": master["mdm_id"], "Product Name": master["product_name"], "Brand": master["brand"],
                 "Model Number": master["model_number"], "Colour": master["colour"],
                 "Brand Check": compare(incoming, master, "brand"), "Model Check": compare(incoming, master, "model_number"),
                 "Colour Check": compare(incoming, master, "colour")}
            c["Exact 3-field Match"] = all(c[k] == "Match" for k in ("Brand Check", "Model Check", "Colour Check"))
            candidates.append(c)
    exact = [x for x in candidates if x["Exact 3-field Match"]]
    complete = all(is_captured(incoming.get(k)) for k in ("brand", "model_number", "colour"))
    if len(exact) == 1:
        return {"decision": "AUTO_MATCH", "reason": "Brand, Model Number and Colour all exactly match one unique MDM record.", "candidates": candidates, "selected": exact[0]}
    if len(exact) > 1:
        return {"decision": "HUMAN_REVIEW", "reason": "More than one MDM record has the same exact identity. A human must resolve the duplicate candidates.", "candidates": candidates, "selected": None}
    if candidates:
        return {"decision": "HUMAN_REVIEW", "reason": "A potential candidate exists, but at least one identity field is missing or conflicts.", "candidates": candidates, "selected": None}
    if complete:
        return {"decision": "PRODUCT_CREATION_CANDIDATE", "reason": "No candidate was found and the three identity fields are available. Confirm search coverage before creating a new product.", "candidates": [], "selected": None}
    return {"decision": "HUMAN_REVIEW", "reason": "One or more primary identity fields are missing. Obtain more evidence; do not assume this is a new product.", "candidates": [], "selected": None}


def latest_events():
    events = read_df("SELECT * FROM match_events ORDER BY created_at DESC")
    if events.empty: return events
    return events.drop_duplicates(subset=["record_id"], keep="first")


def run_auto_matching(reprocess=False):
    masters = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings') ORDER BY mdm_id")
    raws = read_df("SELECT * FROM raw_records WHERE translation_status='Verified' ORDER BY captured_at")
    latest = latest_events()
    latest_map = dict(zip(latest.record_id, latest.decision)) if not latest.empty else {}
    results = []
    for _, raw in raws.iterrows():
        rid = raw["record_id"]
        if not reprocess and rid in latest_map and latest_map[rid] in {"AUTO_MATCH", "HUMAN_REVIEW", "PRODUCT_CREATION_CANDIDATE", "HUMAN_MATCH", "SEND_TO_CREATION", "HOLD"}:
            continue
        result = evaluate(raw.to_dict(), masters.to_dict("records"))
        mdm_id = result["selected"]["MDM ID"] if result.get("selected") else ""
        write("INSERT INTO match_events VALUES (?,?,?,?,?,?)", ("MATCH-" + uuid.uuid4().hex[:10].upper(), rid, result["decision"], mdm_id, json.dumps(result, ensure_ascii=False), now_utc()))
        results.append((rid, result["decision"], mdm_id))
    return results

def run_automatic_pipeline():
    """Run dictionary translation and strict Python matching on eligible records."""
    standardize_all_pending()
    run_auto_matching()


# ----------------------------- Completeness / UI helpers ---------------------
FIELD_LABELS_FULL = [
    ("brand", "Brand", "Identity"), ("model_number", "Model Number", "Identity"), ("colour", "Colour", "Identity"),
    ("technology", "Brushing Technology", "Feature"), ("rechargeable", "Rechargeable", "Feature"),
    ("battery_type", "Battery Type", "Feature"), ("cleaning_modes", "Cleaning Modes", "Feature"),
    ("charging_interface", "Charging Interface", "Feature"), ("movement_rate", "Movement Rate", "Feature"),
]


def hero(phase, title, subtitle):
    st.markdown(f'<div class="hero"><div class="eyebrow">{phase}</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def metrics(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items): col.metric(label, value, help=help_text)


def overview_banner(phase, title, subtitle, items):
    """Render the Overview title and four KPIs inside one responsive gradient banner."""
    cards = []
    for label, value, help_text in items:
        safe_label = html_lib.escape(str(label))
        safe_value = html_lib.escape(f"{value:,}" if isinstance(value, (int, float)) else str(value))
        safe_help = html_lib.escape(str(help_text), quote=True)
        cards.append(
            f'<div class="overview-kpi" title="{safe_help}">'
            f'<div class="overview-kpi-label">{safe_label}</div>'
            f'<div class="overview-kpi-value">{safe_value}</div>'
            '</div>'
        )
    st.markdown(
        '<section class="overview-banner">'
        '<div class="overview-banner-top">'
        '<div class="overview-banner-copy">'
        f'<div class="eyebrow">{html_lib.escape(str(phase))}</div>'
        f'<h1>{html_lib.escape(str(title))}</h1>'
        f'<p class="banner-subtitle">{html_lib.escape(str(subtitle))}</p>'
        '</div>'
        f'<div class="overview-kpi-group">{"".join(cards)}</div>'
        '</div>'
        '<div class="overview-stage-rail">'
        '<span class="overview-stage">Data Intake</span><span class="overview-stage-arrow">→</span>'
        '<span class="overview-stage">Translation</span><span class="overview-stage-arrow">→</span>'
        '<span class="overview-stage">Data Matching</span><span class="overview-stage-arrow">↔</span>'
        '<span class="overview-stage">MDM Catalogue</span>'
        '</div>'
        '</section>',
        unsafe_allow_html=True,
    )


def link_table(df, source_col="Source Link"):
    if df.empty:
        st.info("No records to display.")
        return
    config = {source_col: st.column_config.LinkColumn(source_col, display_text="Open source", help="Open the original retailer/source page")}
    st.dataframe(df, use_container_width=True, hide_index=True, column_config=config)


def make_original_record_view(raw):
    rows = []
    for _, r in raw.iterrows():
        feature_bits = [x for x in [r.get("original_technology", ""), r.get("original_rechargeable", ""), r.get("original_battery_type", ""), r.get("original_cleaning_modes", "")] if str(x or "").strip()]
        rows.append({
            "Product Name (Original)": r.get("original_product_name") or r.get("product_name", ""),
            "Brand (Original)": r.get("original_brand") or r.get("brand", ""),
            "Model Number": r.get("original_model_number") or r.get("model_number", ""),
            "Colour (Original)": r.get("original_colour") or r.get("colour", ""),
            "Features (Original)": " · ".join(feature_bits),
            "Translation Status": r.get("translation_status", ""),
            "Retailer": r.get("retailer") or r.get("source_name", ""),
            "Source Link": r.get("source_url", ""),
            "Record ID": r.get("record_id", ""),
        })
    return pd.DataFrame(rows)


init_db()
# Incoming observations are automatically checked against approved dictionaries; verified rows flow into Matching.
run_automatic_pipeline()
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">'
        '<div class="sidebar-brand-kicker">AI PLATFORM</div>'
        '<div class="sidebar-brand-title">Product Intelligence</div>'
        '<p class="sidebar-brand-subtitle">AI-Assisted Product Data Operations</p>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.caption(f"PORTFOLIO DEMONSTRATION · V{APP_VERSION}")
    page = st.radio("NAVIGATION", ["Overview", "Data Intake", "Translation", "Matching", "MDM Catalogue", "Product Creation", "QC & Insights", "Ready for Use"])
    st.divider()
    st.markdown("**Workspace**")
    st.success("DEMO MODE")
    st.caption("Python Dictionary validation · Strict identity checks")
    if st.button("Reset demo data", use_container_width=True, help="Back up and recreate the bundled demo dataset; removes local user changes."):
        if DB_PATH.exists():
            backup_path = BACKUP_DIR / f"portfolio_demo_before_reset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DB_PATH, backup_path)
            DB_PATH.unlink()
        for k in list(st.session_state.keys()):
            if k.startswith(("match_", "translation_", "qc_", "live_", "intake_", "selected_")):
                del st.session_state[k]
        init_db(); run_automatic_pipeline(); st.rerun()
    st.caption("Reset creates a backup first. Do not use it if you want to retain your own imported records.")

# ================================= OVERVIEW ===================================
if page == "Overview":
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%'")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    events = latest_events()
    verified = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    pending_terms = int(read_df("SELECT COUNT(*) AS n FROM translation_reviews WHERE status='Pending'").iloc[0]["n"])
    overview_banner(
        "AI PLATFORM",
        "Product Intelligence",
        "AI-Assisted Product Data Operations",
        [
            ("Raw Observations", len(raw), "Incoming retailer source observations retained in Raw Staging."),
            ("Translation Verified", verified, "All populated controlled fields have exact approved Dictionary mappings."),
            ("Unmapped Terms", pending_terms, "Terms waiting for human translation review."),
            ("MDM Records", len(masters), "Current Master Product Catalogue records."),
        ],
    )
    st.subheader("End-to-end workflow")
    st.graphviz_chart(r"""digraph workflow {
  graph [rankdir=TB, bgcolor="transparent", pad="0.28", nodesep="0.38", ranksep="0.50", splines=spline, outputorder=edgesfirst];
  node [shape=box, style="rounded,filled", fontname="Arial", fontsize=12, penwidth=1.35, margin="0.22,0.14", color="#D3DDE8", fillcolor="#F8FAFC", fontcolor="#20344D"];
  edge [fontname="Arial", fontsize=10, color="#8A9AAF", fontcolor="#52657D", penwidth=1.35, arrowsize=0.78];

  intake [label="1 · DATA INTAKE\nRaw Chinese product observations", fillcolor="#EFF6FF", color="#9CC5F0"];
  translate [label="2 · TRANSLATION\nPython + Approved Dictionary", fillcolor="#ECFDF5", color="#9ADBC2"];
  tcheck [label="All populated controlled terms\nfound in the approved Dictionary?", fillcolor="#FFF8E8", color="#E7C77D", penwidth=1.7];
  treview [label="HUMAN TRANSLATION REVIEW\nApprove unknown term and add Dictionary mapping", fillcolor="#FFF8E8", color="#E7C77D"];

  matching [label="3 · MATCHING\nML-based / LLM-based decision support\nPython independently checks identity rules", fillcolor="#EEF2FF", color="#B4BFF4"];
  mdm [shape=cylinder, label="MDM CATALOGUE\nExisting Master Products", fillcolor="#F1F5F9", color="#9AAABD", penwidth=1.6];
  mcheck [label="Matching decision\nverified?", fillcolor="#FFF7ED", color="#F0BD84", penwidth=1.7];
  mreview [label="HUMAN MATCHING REVIEW\nResolve missing / conflicting / ambiguous cases", fillcolor="#FFF8E8", color="#E7C77D"];
  hdecision [label="Reviewer confirms\nwhich outcome?", fillcolor="#FFF7ED", color="#F0BD84", penwidth=1.7];
  pycheck [label="PYTHON RE-VERIFICATION\nExact Brand + Model Number + Colour check", fillcolor="#F1F5F9", color="#B7C3D1"];
  creation [label="4 · PRODUCT CREATION\nOnly after confirming no existing MDM product", fillcolor="#F5F3FF", color="#C7B9F1"];
  hold [label="HOLD / EVIDENCE NEEDED\nKeep the case in the review queue", fillcolor="#FFF7ED", color="#F0BD84"];
  qc [label="5 · QC & INSIGHTS\nValidate Master attributes, source link, duplicates and completeness", fillcolor="#F1F5F9", color="#B7C3D1"];
  ready [label="6 · READY FOR USE\nQuality-checked Master Data", fillcolor="#ECFDF3", color="#9AD8AC", penwidth=1.6];

  intake -> translate -> tcheck;
  tcheck -> matching [label="YES"];
  tcheck -> treview [label="NO"];
  treview -> translate [label="Approved mapping; re-check"];

  matching -> mdm [dir=both, label="Search / compare candidates"];
  matching -> mcheck;
  mcheck -> qc [label="AUTO MATCH"];
  mcheck -> mreview [label="UNCERTAIN / CONFLICT"];
  mreview -> hdecision;
  hdecision -> pycheck [label="Link to existing MDM"];
  pycheck -> qc [label="Python check passes"];
  hdecision -> creation [label="Confirmed no existing MDM"];
  hdecision -> hold [label="Insufficient evidence"];
  hold -> mreview [label="Re-open when evidence arrives"];
  creation -> qc [label="Draft approved"];
  qc -> ready;
}""", use_container_width=True)
    st.caption("Auto-translated records move into Matching. Unmapped terms and uncertain identity cases pause for human review; they are not silently passed.")
    with st.expander("What each stage does"):
        st.markdown("""
        - **Data Intake:** collect CSV / Excel / permitted live-crawl observations and keep original source text.
        - **Translation:** Python looks up exact approved Brand / Colour / Feature mappings. Unknown terms wait for human approval; Product Name is preserved when no title mapping exists.
        - **Matching:** ML-based or LLM-based decision support is the planned model layer. Python independently enforces Brand + Model Number + Colour rules.
        - **MDM Catalogue:** the current set of approved Master Products used as matching candidates.
        - **Product Creation:** only for records confirmed not to exist in MDM.
        - **QC:** validate Master attributes, source-to-MDM links, duplicates, completeness and traceability.
        """)

# ================================= DATA INTAKE ================================
elif page == "Data Intake":
    hero("PHASE 1", "Data Intake", "Bring retailer observations into Raw Staging. The original Chinese source values remain unchanged.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    subview = st.segmented_control("DATA INTAKE", ["Incoming Records", "Intake Dashboard", "CSV / Excel Import", "Live Crawl"], default="Incoming Records", key="data_intake_view", label_visibility="collapsed")
    if subview == "Intake Dashboard":
        metrics([
            ("Total Observations", len(raw), "One row per retailer source observation."),
            ("Taobao", int((raw.retailer.map(norm) == "taobao").sum()) if not raw.empty else 0, "Source observations from Taobao."),
            ("Lazada", int((raw.retailer.map(norm) == "lazada").sum()) if not raw.empty else 0, "Source observations from Lazada."),
            ("Other / Upload", int((~raw.retailer.map(norm).isin(["taobao", "lazada"])).sum()) if not raw.empty else 0, "Other retailers or uploaded datasets."),
        ])
        left, right = st.columns(2)
        with left:
            st.markdown("**Records by retailer**")
            if not raw.empty:
                retailer_counts = raw.groupby(raw.retailer.fillna("Not specified")).size().rename("Records").sort_values(ascending=False)
                st.bar_chart(retailer_counts)
        with right:
            st.markdown("**Records by pipeline status**")
            if not raw.empty:
                status_counts = raw.groupby(raw.translation_status.fillna("Not processed")).size().rename("Records").sort_values(ascending=False)
                st.bar_chart(status_counts)
        st.markdown("**Recent ingestion batches**")
        batches = read_df("SELECT batch_id,source_file,total_records,imported_records,duplicate_records,failed_records,status,created_at FROM ingestion_batches ORDER BY created_at DESC LIMIT 10")
        if batches.empty: st.caption("No file-import batches yet. The bundled demo observations are seeded sample data.")
        else: st.dataframe(batches, use_container_width=True, hide_index=True)
    elif subview == "CSV / Excel Import":
        st.caption("Upload a CSV or Excel file. Python stages the rows, processes them in chunks, then automatically starts Translation and Matching for successfully imported records.")
        template_rows = [
            {"retailer": "Taobao", "product_name": "飞利浦 Sonicare 充电式声波震动牙刷", "brand": "飞利浦", "model_number": "HX6511/50", "colour": "白色", "technology": "声波震动", "rechargeable": "充电式", "battery_type": "锂离子电池", "cleaning_modes": "日常清洁;敏感模式", "charging_interface": "USB-C", "description": "示例中文原始资料", "source_url": "https://example.com/source/HX6511-50"},
            {"retailer": "Lazada", "product_name": "松下电动牙刷 EW-DC31 黑色", "brand": "松下", "model_number": "EW-DC31", "colour": "黑色", "technology": "声波震动", "rechargeable": "充电式", "battery_type": "锂电池", "cleaning_modes": "日常清洁", "charging_interface": "Type-C", "description": "示例中文原始资料", "source_url": "https://example.com/source/EW-DC31"},
        ]
        template_csv = pd.DataFrame(template_rows).to_csv(index=False).encode("utf-8-sig")
        with st.container(border=True):
            st.download_button("Download CSV template", data=template_csv, file_name="product_data_ingestion_template.csv", mime="text/csv")
            uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx"], key="ingestion_file_upload")
            c1, c2 = st.columns(2)
            with c1:
                fallback_retailer = st.selectbox("Default retailer", ["Not specified", "Taobao", "Lazada", "Other retailer"], key="ingestion_default_retailer")
                custom_fallback = st.text_input("Custom retailer name", disabled=fallback_retailer != "Other retailer", key="ingestion_custom_retailer")
            with c2:
                import_product_type = st.selectbox("Product type", ["Electric Toothbrush", "Replacement Brush Head", "Accessory", "Promotional Gift"], key="ingestion_product_type")
            if uploaded_file is not None:
                try:
                    file_bytes = uploaded_file.getvalue()
                    if uploaded_file.name.lower().endswith(".csv"):
                        try: preview_df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, encoding="utf-8-sig")
                        except UnicodeDecodeError: preview_df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, encoding="gb18030")
                        source_type = "CSV"
                    else:
                        preview_df = pd.read_excel(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, engine="openpyxl")
                        source_type = "Excel"
                    nonempty_df = preview_df[preview_df.apply(lambda row: any(str(v).strip() for v in row.values), axis=1)]
                    st.caption(f"File preview · {len(nonempty_df)} non-empty rows · first 5 shown")
                    st.dataframe(preview_df.head(5), use_container_width=True, hide_index=True)
                    if len(nonempty_df) > 1000:
                        st.error("This portfolio demo accepts up to 1,000 rows per batch.")
                    elif len(nonempty_df) == 0:
                        st.warning("The uploaded file has no non-empty data rows.")
                    elif st.button("Create & Process Batch", type="primary", key="create_ingestion_batch"):
                        default_retailer = custom_fallback.strip() if fallback_retailer == "Other retailer" else ("" if fallback_retailer == "Not specified" else fallback_retailer)
                        payloads = [canonicalize_import_row(row, default_retailer, import_product_type) for row in nonempty_df.to_dict(orient="records")]
                        batch_id = create_ingestion_batch(source_type, uploaded_file.name, default_retailer, payloads)
                        result = process_ingestion_batch(batch_id)
                        st.success(f"{batch_id}: {result['imported']} imported · {result['duplicates']} duplicates skipped · {result['failed']} failed. Translation and Matching will run automatically.")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Could not read this file: {exc}")
        batches = read_df("SELECT * FROM ingestion_batches ORDER BY created_at DESC")
        if not batches.empty:
            st.markdown("**Batch history**")
            view = batches[["batch_id","source_file","total_records","imported_records","duplicate_records","failed_records","status","created_at"]].rename(columns={"batch_id":"Batch ID","source_file":"Source File","total_records":"Total","imported_records":"Imported","duplicate_records":"Duplicates","failed_records":"Failed","status":"Status","created_at":"Created At"})
            st.dataframe(view, use_container_width=True, hide_index=True)
            selected_batch_id = st.selectbox("Inspect batch", batches.batch_id.tolist(), key="selected_ingestion_batch")
            selected_batch = one("SELECT * FROM ingestion_batches WHERE batch_id=?", (selected_batch_id,))
            counts = read_df("SELECT status,COUNT(*) AS n FROM ingestion_batch_items WHERE batch_id=? GROUP BY status", (selected_batch_id,))
            count_map = dict(zip(counts.status, counts.n)) if not counts.empty else {}
            metrics([("Rows", selected_batch["total_records"], "Rows in this batch."),("Imported", count_map.get("Imported",0), "Saved to Raw Staging."),("Duplicates", count_map.get("Skipped Duplicate",0), "Skipped by idempotency check."),("Failed", count_map.get("Failed",0), "Rows needing correction and retry.")])
            f1, f2 = st.columns(2)
            with f1:
                if st.button("Retry Failed Records", disabled=count_map.get("Failed",0)==0, key=f"retry_{selected_batch_id}"):
                    res = process_ingestion_batch(selected_batch_id, retry_failed=True)
                    st.success(f"Retry finished: {res['imported']} imported, {res['duplicates']} duplicates, {res['failed']} still failed."); st.rerun()
            with f2:
                with st.expander("View row-level results"):
                    item_df = read_df("SELECT row_number AS Row,record_id AS Record_ID,status AS Status,message AS Message FROM ingestion_batch_items WHERE batch_id=? ORDER BY row_number", (selected_batch_id,))
                    st.dataframe(item_df, use_container_width=True, hide_index=True)
    elif subview == "Live Crawl":
        st.caption("Capture one permitted public product page. This does not bypass login, CAPTCHA, anti-bot controls or rate limits.")
        with st.form("live_crawl"):
            retailer_col, custom_col = st.columns(2)
            with retailer_col:
                retailer = st.selectbox("Retailer", ["Taobao", "Lazada", "Other retailer"])
            with custom_col:
                custom_retailer = st.text_input("Retailer name", disabled=retailer != "Other retailer")
            url = st.text_input("Product detail URL", placeholder="https://...")
            ptype = st.selectbox("Expected product type", ["Electric Toothbrush", "Replacement Brush Head", "Accessory", "Promotional Gift"])
            allowed = st.checkbox("I reviewed the website's terms and have permission to collect this page.")
            run = st.form_submit_button("Crawl and save", type="primary")
        if run:
            try:
                retailer_name = custom_retailer.strip() if retailer == "Other retailer" else retailer
                result = live_crawl(url.strip(), retailer_name, allowed, ptype)
                rid = save_raw(result)
                result["record_id"] = rid
                result["images_downloaded"] = download_page_images(rid, result["image_urls"])
                st.success(f"Captured {rid}. Dictionary Translation and Matching will run automatically."); st.rerun()
            except Exception as exc: st.error(f"Crawl stopped: {exc}")
    else:  # Incoming Records
        metrics([("Incoming Records", len(raw), "Original observations retained before translation."),("Taobao", int((raw.retailer.map(norm)=="taobao").sum()) if not raw.empty else 0, "Taobao observations."),("Lazada", int((raw.retailer.map(norm)=="lazada").sum()) if not raw.empty else 0, "Lazada observations."),("Translation Pending", int((raw.translation_status!="Verified").sum()) if not raw.empty else 0, "Includes unknown terms requiring review.")])
        if not raw.empty:
            table = make_original_record_view(raw)
            search = st.text_input("Search product / brand / model", key="intake_search")
            if search:
                mask = table.astype(str).apply(lambda col: col.str.contains(re.escape(search), case=False, na=False)).any(axis=1)
                table = table[mask]
            retailer_filter = st.multiselect("Retailer", sorted(x for x in raw.retailer.dropna().unique().tolist() if x), default=[])
            if retailer_filter:
                table = table[raw.set_index("record_id").loc[table["Record ID"], "retailer"].isin(retailer_filter).values]
            link_table(table)
            options = table["Record ID"].tolist()
            if options:
                selected = st.selectbox("Inspect record", options, format_func=lambda rid: f"{table.loc[table['Record ID']==rid, 'Product Name (Original)'].iloc[0]} · {rid}", key="intake_source_select")
                item = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selected,)))
                with st.expander("Record details", expanded=False):
                    left, right = st.columns(2)
                    with left:
                        st.markdown("**Original source fields**")
                        st.json({"Product Name":item.get("original_product_name"),"Brand":item.get("original_brand"),"Model Number":item.get("original_model_number"),"Colour":item.get("original_colour"),"Features":{label:item.get("original_"+key) for key,label in FEATURE_FIELDS}})
                    with right:
                        st.markdown("**Source traceability**")
                        st.write(f"Retailer: {item.get('retailer')}")
                        st.write(f"Captured: {item.get('captured_at')}")
                        if item.get("batch_id"): st.write(f"Batch ID: {item.get('batch_id')}")
                        st.link_button("Open source", item.get("source_url") or "https://example.com", disabled=not bool(item.get("source_url")))
        else: st.info("No incoming records yet. Upload a CSV / Excel file or use Live Crawl.")

# ================================= TRANSLATION ================================
elif page == "Translation":
    hero("PHASE 2", "Translation", "Python looks up exact approved Dictionary values. Unknown controlled terms stay in Human Translation Review.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    pending = read_df("SELECT * FROM translation_reviews WHERE status='Pending' ORDER BY created_at")
    verified_n = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    review_records = int(raw.translation_status.eq("Pending Human Review").sum()) if not raw.empty else 0
    subview = st.segmented_control("TRANSLATION", ["Translation Overview", "Human Translation Review"], default="Translation Overview", key="translation_view")
    if subview == "Translation Overview":
        metrics([("Total Incoming",len(raw),"Records received from Data Intake."),("Verified",verified_n,"Automatically passed exact approved Dictionary checks."),("Records Waiting",review_records,"Records paused because of unknown controlled terms."),("Unmapped Terms",len(pending),"Distinct record/field terms waiting for a human decision.")])
        st.markdown("**Translation rule**")
        st.markdown("`Incoming Chinese term → Python exact Dictionary lookup → verified standard value`  ")
        st.caption("Product Name remains traceable in its original form if no exact approved title mapping exists. Model Number is copied unchanged. Only populated controlled fields need approved mappings.")
        d1, d2 = st.columns(2)
        with d1:
            st.markdown("**Brand Dictionary**")
            brand_dict = read_df("SELECT source_term AS 'Original term',standard_value AS 'Approved Brand',version AS 'Version' FROM term_dictionary WHERE field_key='brand' AND status='Approved' ORDER BY source_term")
            st.dataframe(brand_dict, use_container_width=True, hide_index=True, height=250)
        with d2:
            st.markdown("**Feature Dictionary**")
            feature_dict = read_df("SELECT field_key AS 'Feature',source_term AS 'Original term',standard_value AS 'Standard value',version AS 'Version' FROM term_dictionary WHERE field_key!='brand' AND field_key!='product_name' AND status='Approved' ORDER BY field_key,source_term")
            st.dataframe(feature_dict, use_container_width=True, hide_index=True, height=250)
        with st.expander("View translated record outcomes"):
            summary = raw[["record_id","original_brand","brand","original_model_number","model_number","original_colour","colour","translation_status","translation_notes"]].copy()
            summary.columns = ["Record ID","Original Brand","Standard Brand","Original Model","Model (preserved)","Original Colour","Standard Colour","Status","Notes"]
            st.dataframe(summary, use_container_width=True, hide_index=True)
    else:
        metrics([("Pending Review Items",len(pending),"Unknown terms that need approval."),("Affected Records",review_records,"Records held until all controlled values are approved.")])
        if pending.empty:
            st.success("No translation terms are waiting for review. Newly approved mappings will be applied automatically to affected records.")
        else:
            queue = pending[["review_id","field_key","source_term","record_id","reason"]].copy()
            queue.columns = ["Review ID","Field","Original Term","Example Record","Why flagged"]
            st.dataframe(queue, use_container_width=True, hide_index=True)
            selected_review = st.selectbox("Select term to review", pending.review_id.tolist(), format_func=lambda rid: f"{pending.loc[pending.review_id==rid,'field_key'].iloc[0]} · {pending.loc[pending.review_id==rid,'source_term'].iloc[0]} · {rid}")
            item = one("SELECT * FROM translation_reviews WHERE review_id=?", (selected_review,))
            record = one("SELECT * FROM raw_records WHERE record_id=?", (item["record_id"],))
            with st.container(border=True):
                st.markdown(f"**Field:** {FIELD_LABELS.get(item['field_key'],item['field_key'])}")
                st.markdown(f"**Original term:** {item['source_term']}")
                if record:
                    st.caption(f"Example product: {record.get('original_product_name','')} · Brand: {record.get('original_brand','')} · Model: {record.get('original_model_number','')}")
                with st.form("approve_dictionary_mapping"):
                    standard_value = st.text_input("Approved English standard value", value=item.get("proposed_value", ""), placeholder="e.g. White / Sonicare / Lithium-ion")
                    reviewer_name = st.text_input("Reviewer", value="Portfolio Reviewer")
                    reviewer_notes = st.text_area("Approval rationale", placeholder="Why is this source term equivalent to this standard value?")
                    approve = st.form_submit_button("Approve & Add to Dictionary", type="primary")
                if approve:
                    ok, msg = approve_translation_mapping(selected_review, standard_value, reviewer_notes, reviewer_name)
                    if ok: st.success(msg + " Affected records will be rechecked and flow into Matching when verified."); st.rerun()
                    else: st.error(msg)

# ================================= MATCHING ===================================
elif page == "Matching":
    hero("PHASE 3", "Matching", "Verified translations enter this stage automatically. Exact identity rules are checked by Python before any record can pass.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    masters = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings') ORDER BY mdm_id")
    events = latest_events()
    auto_n = int(events.decision.eq("AUTO_MATCH").sum()) if not events.empty else 0
    human_n = int(events.decision.eq("HUMAN_REVIEW").sum()) if not events.empty else 0
    creation_n = int(events.decision.isin(["PRODUCT_CREATION_CANDIDATE","SEND_TO_CREATION"]).sum()) if not events.empty else 0
    verified_n = int(raw.translation_status.eq("Verified").sum()) if not raw.empty else 0
    subview = st.segmented_control("MATCHING", ["Matching Overview", "Human Review"], default="Matching Overview", key="matching_view")
    if subview == "Matching Overview":
        metrics([("Ready for Matching",verified_n,"Translation-Verified records."),("Auto Matched",auto_n,"Unique exact Brand + Model + Colour matches."),("Human Review",human_n,"Missing, conflicting or ambiguous identities."),("Creation Candidates",creation_n,"Potential new products; human confirmation required.")])
        st.markdown("**Matching engine selection**")
        method = st.segmented_control("Choose matching approach", ["ML-based Matching", "LLM-based Matching"], default="ML-based Matching", key="matching_method_choice")
        if method == "ML-based Matching":
            st.info("ML interface · Planned model: Logistic Regression trained on reviewed Same / Different product pairs. A properly labelled training and test set is required before ML predictions can be enabled. Current decisions still use the strict Python baseline.")
        else:
            st.info("LLM interface · Planned model: a connected LLM endpoint with MDM candidate context and a constrained prompt. An API / model connection is required before LLM predictions can be enabled. Current decisions still use the strict Python baseline.")
        st.caption("Python Validation (active): Brand, Model Number and Colour must all be present and exactly match one unique MDM record. Missing fields, conflicts or ambiguous candidates are never auto-approved.")
        latest_view = events[events.decision.isin(["AUTO_MATCH","HUMAN_REVIEW","PRODUCT_CREATION_CANDIDATE","HUMAN_MATCH","SEND_TO_CREATION","HOLD"])].copy() if not events.empty else pd.DataFrame()
        if not latest_view.empty:
            display_rows=[]
            for _, ev in latest_view.iterrows():
                rr=one("SELECT * FROM raw_records WHERE record_id=?",(ev.record_id,)) or {}
                display_rows.append({"Product Name":rr.get("product_name") or rr.get("original_product_name"),"Brand":rr.get("brand") or rr.get("original_brand"),"Model Number":rr.get("model_number") or rr.get("original_model_number"),"Colour":rr.get("colour") or rr.get("original_colour"),"Decision":ev.decision.replace("_"," "),"MDM ID":ev.mdm_id,"Retailer":rr.get("retailer"),"Record ID":ev.record_id})
            with st.expander(f"View latest matching outcomes ({len(display_rows)})"):
                st.dataframe(pd.DataFrame(display_rows), use_container_width=True, hide_index=True)
        with st.expander("Strict Python identity validation"):
            st.markdown("- Brand must match exactly.\n- Model Number must match exactly, including every suffix and separator.\n- Colour must match exactly.\n- Exactly one MDM candidate must satisfy all three fields.\n- Optional feature gaps do not independently block identity matching.")
    else:
        queue_events = events[events.decision.isin(["HUMAN_REVIEW","PRODUCT_CREATION_CANDIDATE","HOLD"])].copy() if not events.empty else pd.DataFrame()
        decided = read_df("SELECT record_id,decision FROM reviews WHERE decision IN ('LINK_EXISTING','SEND_TO_CREATION') ORDER BY created_at DESC")
        if not queue_events.empty and not decided.empty:
            queue_events = queue_events[~queue_events.record_id.isin(set(decided.record_id.tolist()))]
        if queue_events.empty:
            st.success("No pending matching reviews. Auto-Matched records bypass this queue and go directly to QC.")
            selected_rid = None
        else:
            qrows=[]
            for _, ev in queue_events.iterrows():
                r=one("SELECT * FROM raw_records WHERE record_id=?",(ev.record_id,)) or {}
                qrows.append({"Product Name":r.get("product_name") or r.get("original_product_name"),"Brand":r.get("brand") or r.get("original_brand"),"Model Number":r.get("model_number") or r.get("original_model_number"),"Colour":r.get("colour") or r.get("original_colour"),"Issue":ev.decision.replace("_"," "),"Retailer":r.get("retailer"),"Record ID":ev.record_id})
            metrics([("Cases to Review",len(qrows),"Records remain here until a reviewer makes a decision.")])
            st.dataframe(pd.DataFrame(qrows), use_container_width=True, hide_index=True)
            options=queue_events.record_id.tolist()
            selected_rid=st.selectbox("Select a record",options,format_func=lambda rid: f"{(one('SELECT original_product_name FROM raw_records WHERE record_id=?',(rid,)) or {}).get('original_product_name','')} · {rid}",key="manual_match_record")
        if selected_rid:
            incoming=raw_dict(one("SELECT * FROM raw_records WHERE record_id=?",(selected_rid,)))
            latest_event=one("SELECT * FROM match_events WHERE record_id=? ORDER BY created_at DESC LIMIT 1",(selected_rid,))
            evidence=json.loads(latest_event.get("evidence") or "{}") if latest_event else {}
            with st.container(border=True):
                st.markdown(f"**{incoming.get('product_name') or incoming.get('original_product_name') or 'Product name unavailable'}**")
                st.caption(f"{incoming.get('retailer')} · {selected_rid} · Translation: {incoming.get('translation_status')}")
                c1,c2,c3=st.columns(3)
                c1.metric("Brand",incoming.get("brand") or "Missing")
                c2.metric("Model Number",incoming.get("model_number") or "Missing")
                c3.metric("Colour",incoming.get("colour") or "Missing")
                with st.expander("Original vs standardized source fields"):
                    st.json({"Original": {"Brand":incoming.get("original_brand"),"Model":incoming.get("original_model_number"),"Colour":incoming.get("original_colour")},"Standardized": {"Brand":incoming.get("brand"),"Model":incoming.get("model_number"),"Colour":incoming.get("colour")}})
            if evidence.get("candidates"):
                st.markdown("**MDM candidate comparison**")
                st.dataframe(pd.DataFrame(evidence["candidates"]),use_container_width=True,hide_index=True)
            else:
                st.warning("No candidate was found. Search the MDM Catalogue before confirming this as a new product.")
            st.markdown("**Human decision**")
            with st.form("manual_match_review"):
                action=st.radio("Decision",["Link to an existing MDM product","Confirm no existing product — send to Product Creation","Hold / request more evidence"])
                candidate_ids=masters.mdm_id.tolist()
                chosen_mdm=st.selectbox("Select MDM product",[""]+candidate_ids,disabled=action!="Link to an existing MDM product")
                issue=st.selectbox("Issue field",["Brand","Model Number","Colour","Multiple identity fields","Insufficient source information","Candidate ambiguity","Other"])
                root_cause=st.text_input("Why did automatic matching need review?")
                notes=st.text_area("Evidence and reviewer rationale *",placeholder="Explain why this decision is correct.")
                save=st.form_submit_button("Save human decision",type="primary")
            if save:
                if not notes.strip():
                    st.error("Reviewer rationale is required.")
                elif action=="Link to an existing MDM product" and not chosen_mdm:
                    st.error("Select an MDM product before linking.")
                else:
                    decision={"Link to an existing MDM product":"LINK_EXISTING","Confirm no existing product — send to Product Creation":"SEND_TO_CREATION","Hold / request more evidence":"HOLD"}[action]
                    # Python re-checks all three identity attributes after the human decision.
                    if decision=="LINK_EXISTING":
                        chosen=one("SELECT * FROM masters WHERE mdm_id=?",(chosen_mdm,))
                        checks={k:(is_captured(incoming.get(k)) and is_captured(chosen.get(k)) and norm(incoming.get(k))==norm(chosen.get(k))) for k in ("brand","model_number","colour")}
                        if not all(checks.values()):
                            failed_fields=[k.replace("_"," ").title() for k,v in checks.items() if not v]
                            st.error("Python validation failed: " + ", ".join(failed_fields) + " do not exactly match. The record remains in Human Review.")
                        else:
                            write("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)",("REV-"+uuid.uuid4().hex[:10],selected_rid,decision,chosen_mdm,issue,root_cause,notes,now_utc()))
                            write("INSERT INTO match_events VALUES (?,?,?,?,?,?)",("MATCH-"+uuid.uuid4().hex[:10],selected_rid,"HUMAN_MATCH",chosen_mdm,json.dumps({"reviewed_by_human":True,"python_validation":"PASS","identity_checks":checks,"reviewer_notes":notes}),now_utc()))
                            write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)",("FDB-"+uuid.uuid4().hex[:10],selected_rid,issue,root_cause or "Human reviewer resolved a matching exception.","Review the extraction / dictionary / decision rule and test before release.",f"Add {selected_rid} to the regression set.",now_utc()))
                            st.success("Human decision passed the independent Python identity check and has moved to QC."); st.rerun()
                    else:
                        write("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)",("REV-"+uuid.uuid4().hex[:10],selected_rid,decision,"",issue,root_cause,notes,now_utc()))
                        event_decision="SEND_TO_CREATION" if decision=="SEND_TO_CREATION" else "HOLD"
                        write("INSERT INTO match_events VALUES (?,?,?,?,?,?)",("MATCH-"+uuid.uuid4().hex[:10],selected_rid,event_decision,"",json.dumps({"reviewed_by_human":True,"reviewer_notes":notes,"python_validation":"N/A"}),now_utc()))
                        if decision=="SEND_TO_CREATION": st.success("MDM absence confirmed by the reviewer. Record sent to Product Creation.")
                        else: st.success("Record placed on hold for more evidence.")
                        st.rerun()

# ================================= MDM CATALOGUE ==============================
elif page == "MDM Catalogue":
    hero("MASTER DATA", "MDM Catalogue", "Browse the existing Master Product records used as the matching reference catalogue.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%' ORDER BY brand,model_number,colour")
    metrics([("MDM Records",len(masters),"Master products currently in the catalogue."),("Brands",masters.brand.nunique() if not masters.empty else 0,"Distinct master brands."),("Approved / Ready",int(masters.status.isin(["Approved","Ready for Use","Ready for Use with Warnings"]).sum()) if not masters.empty else 0,"Products available as matching candidates."),("Pending Approval",int((masters.status=="Pending Approval").sum()) if not masters.empty else 0,"Draft products not yet approved.")])
    if not masters.empty:
        c1,c2=st.columns([1.2,1])
        with c1: search=st.text_input("Search Product / Brand / Model",key="mdm_search")
        with c2: brand_filter=st.multiselect("Brand",sorted(masters.brand.dropna().unique().tolist()),key="mdm_brand_filter")
        filtered=masters.copy()
        if search:
            filtered=filtered[filtered[["product_name","brand","model_number","colour","mdm_id"]].astype(str).apply(lambda col:col.str.contains(re.escape(search),case=False,na=False)).any(axis=1)]
        if brand_filter: filtered=filtered[filtered.brand.isin(brand_filter)]
        view=filtered[["mdm_id","product_name","brand","model_number","colour","product_type","status"]].copy()
        view.columns=["MDM ID","Product Name","Brand","Model Number","Colour","Product Type","Status"]
        st.dataframe(view,use_container_width=True,hide_index=True)
        if not filtered.empty:
            selected_mdm=st.selectbox("Inspect Master Product",filtered.mdm_id.tolist(),format_func=lambda mid:f"{filtered.loc[filtered.mdm_id==mid,'product_name'].iloc[0]} · {mid}")
            item=one("SELECT * FROM masters WHERE mdm_id=?",(selected_mdm,))
            with st.expander("Master product details"):
                st.json(item)
    else: st.info("The MDM Catalogue is empty. Approved or existing master products will appear here.")

# ============================== PRODUCT CREATION =============================
elif page == "Product Creation":
    hero("PHASE 4", "Product Creation", "Create a new MDM Master only after Matching confirms no existing product is present.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    pending = masters[masters.status == "Pending Approval"]
    approved = masters[masters.status.isin(["Approved", "Ready for Use", "Ready for Use with Warnings"]) ]
    creation_events=read_df("SELECT * FROM match_events WHERE decision IN ('PRODUCT_CREATION_CANDIDATE','SEND_TO_CREATION') ORDER BY created_at DESC")
    metrics([("Approved Products",len(approved),"Existing approved MDM master records."),("Pending Approval",len(pending),"New product drafts awaiting approval."),("Creation Queue",len(creation_events),"Human-confirmed new product candidates."),("Required Identity Fields","3","Brand · Model Number · Colour.")])
    raw = read_df("SELECT * FROM raw_records WHERE translation_status='Verified' ORDER BY captured_at DESC")
    choices = ["Manual entry"] + raw.record_id.tolist()
    selection = st.selectbox("Start from a Translation-Verified incoming record", choices, format_func=lambda v: "Manual entry" if v == "Manual entry" else f"{raw.loc[raw.record_id == v, 'product_name'].iloc[0] or v} · {v}")
    src = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selection,))) if selection != "Manual entry" else None
    creation_route = one("SELECT decision FROM match_events WHERE record_id=? ORDER BY created_at DESC LIMIT 1", (selection,)) if src else None
    creation_route_ok = bool(creation_route and creation_route["decision"] in {"PRODUCT_CREATION_CANDIDATE", "SEND_TO_CREATION"}) if src else True
    if src and not creation_route_ok:
        st.warning("This record has not been confirmed for Product Creation. Complete Matching review first.")
    with st.expander("＋ Create new MDM product", expanded=True):
        if src:
            st.caption("The verified source values are prefilled. Confirm identity and supporting evidence before submitting a draft.")
        with st.form("create_product"):
            c1,c2=st.columns(2)
            with c1:
                pname=st.text_input("Product Name *",value=src["product_name"] if src else "")
                brand=st.text_input("Brand *",value=src["brand"] if src else "")
                model=st.text_input("Model Number *",value=src["model_number"] if src else "")
            with c2:
                colour=st.text_input("Colour *",value=src["colour"] if src else "")
                ptype=st.selectbox("Product Type",["Electric Toothbrush","Replacement Brush Head","Accessory","Promotional Gift"])
                source_url=st.text_input("Primary Source URL *",value=src["source_url"] if src else "")
            st.markdown("**Product features**")
            a,b,c=st.columns(3)
            with a:
                tech=st.selectbox("Brushing Technology",["Not Disclosed","Sonic","Oscillating-Rotating","Other"])
                rechargeable=st.selectbox("Rechargeable",["Not Disclosed","Yes","No"])
            with b:
                battery=st.selectbox("Battery Type",["Not Disclosed","Lithium-ion","Other"])
                charging=st.selectbox("Charging Interface",["Not Disclosed","USB-C","USB-A","Charging Base/Stand","Other"])
            with c:
                modes=st.text_input("Cleaning Modes",value=src.get("cleaning_modes","") if src else "",placeholder="Daily Clean; Sensitive")
                rate=st.text_input("Movement Rate",value=src.get("movement_rate","Not Disclosed") if src else "Not Disclosed")
            evidence=st.text_area("Verification notes *",placeholder="Confirm where Brand, Model Number, Colour and features were verified.")
            submit=st.form_submit_button("Create MDM draft",type="primary")
        if submit:
            missing=[label for label,val in [("Product Name",pname),("Brand",brand),("Model Number",model),("Colour",colour),("Primary Source URL",source_url),("Verification notes",evidence)] if not str(val or "").strip()]
            duplicate=read_df("SELECT mdm_id FROM masters WHERE lower(trim(brand))=? AND lower(trim(model_number))=? AND lower(trim(colour))=?",(norm(brand),norm(model),norm(colour))) if not missing else pd.DataFrame()
            if missing: st.error("Missing mandatory fields: "+", ".join(missing))
            elif not source_url.startswith(("http://","https://")): st.error("Enter a valid http(s) source URL.")
            elif not duplicate.empty: st.error("A Master Record with the same Brand + Model Number + Colour already exists. Return to Matching.")
            elif src and not creation_route_ok: st.error("This record has not been routed to Product Creation by Matching.")
            else:
                mid="MDM-"+uuid.uuid4().hex[:8].upper()
                write("INSERT INTO masters VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(mid,pname.strip(),brand.strip(),model.strip(),colour.strip(),ptype,tech,rechargeable,battery,modes.strip() or "Not Disclosed",charging,rate.strip() or "Not Disclosed",source_url.strip(),evidence.strip(),"Pending Approval",now_utc(),""))
                write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)",("FDB-"+uuid.uuid4().hex[:10],selection if src else mid,"Product Creation","New MDM draft submitted for human approval.","Validate identity attributes, source evidence, standard values and possible duplicates before approval.","Run Product Data QC after approval.",now_utc()))
                st.success(f"Draft created: {mid}. It is Pending Approval and not yet Ready for Use."); st.rerun()
    st.markdown("**Approval queue**")
    pending=read_df("SELECT * FROM masters WHERE status='Pending Approval' ORDER BY created_at DESC")
    if pending.empty: st.caption("No new MDM drafts are waiting for approval.")
    else:
        st.dataframe(pending[["mdm_id","product_name","brand","model_number","colour","status","created_at"]],use_container_width=True,hide_index=True)
        mid=st.selectbox("Select draft",pending.mdm_id.tolist())
        confirm=st.checkbox("I have checked the identity fields and source evidence.")
        if st.button("Approve into MDM",type="primary",disabled=not confirm):
            write("UPDATE masters SET status='Approved',approved_at=? WHERE mdm_id=?",(now_utc(),mid)); st.success(f"{mid} approved. It will be included in post-matching QC."); st.rerun()

# ============================== QC & INSIGHTS ================================
elif page == "QC & Insights":
    hero("PHASE 5", "QC & Insights", "A component-based quality view for MDM completeness, matching validation, duplicate checks and audit history.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%' ORDER BY mdm_id")
    linked_events = read_df("SELECT * FROM match_events WHERE decision IN ('AUTO_MATCH','HUMAN_MATCH') ORDER BY created_at DESC")
    pending_approvals=int((masters.status=="Pending Approval").sum()) if not masters.empty else 0
    latest_qc=read_df("SELECT * FROM qc_subject_results ORDER BY created_at DESC")
    metrics([("MDM Products",len(masters),"Current master catalogue size."),("Linked Observations",len(linked_events),"Auto or human-confirmed source links."),("Pending Approval",pending_approvals,"New product drafts not yet approved."),("QC Results",len(latest_qc),"Stored QC checks and outcomes.")])
    # QC implementation is kept as three focused components.
    tab_dashboard, tab_run, tab_audit = st.tabs(["Data Quality Dashboard", "Run QC", "Audit & Feedback"])
    with tab_dashboard:
        eligible = masters[masters.status.isin(["Approved", "Ready for Use", "Ready for Use with Warnings", "QC Failed"])].copy()
        if eligible.empty:
            st.info("No approved MDM records are ready for post-matching QC yet.")
        else:
            issues=[]
            for _, r in eligible.iterrows():
                missing_identity=[lbl for key,lbl in [("brand","Brand"),("model_number","Model Number"),("colour","Colour")] if not is_captured(r.get(key))]
                missing_features=[lbl for key,lbl in FEATURE_FIELDS if not is_captured(r.get(key))]
                issues.append({"MDM ID":r.mdm_id,"Product":r.product_name,"Brand":r.brand,"Model Number":r.model_number,"Colour":r.colour,"Missing Identity Fields":", ".join(missing_identity) or "—","Missing Features":", ".join(missing_features) or "—","QC Status":r.status})
            issue_df=pd.DataFrame(issues)
            c1,c2=st.columns([1.4,1])
            with c1:
                st.markdown("**Identity / feature completeness by product**")
                st.dataframe(issue_df,use_container_width=True,hide_index=True)
            with c2:
                st.markdown("**Overall status**")
                status_counts=eligible.status.value_counts().rename("Products")
                st.bar_chart(status_counts)
            total_feature_slots=max(1,len(eligible)*len(FEATURE_FIELDS))
            filled=sum(is_captured(r.get(key)) for _,r in eligible.iterrows() for key,_ in FEATURE_FIELDS)
            st.metric("Optional feature completeness",f"{filled/total_feature_slots:.0%}",help="This measures populated optional feature fields; gaps are warnings, not identity failures.")
    with tab_run:
        st.markdown("**QC control components**")
        qc_rules=pd.DataFrame([
            ["QC-01","Match Result Validation","Incoming Brand + Model + Colour exactly agrees with the linked MDM ID","Fail on mismatch or missing identity field"],
            ["QC-02","Mandatory Attribute Validation","Product Name, Brand, Model, Colour, Product Type and Source URL are populated","Fail when a mandatory field is blank"],
            ["QC-03","Approved Value Standardization","Brand, Colour and populated controlled features use approved dictionary values","Flag non-standard values"],
            ["QC-04","Duplicate Master Detection","No duplicate Brand + Model Number + Colour identity","Flag potential duplicate Masters"],
            ["QC-05","Feature Completeness","Measure optional feature coverage","Warning for blank / Not Disclosed optional features"],
            ["QC-06","Source & Audit Traceability","Source URL and matching / creation evidence are retained","Fail when required provenance is missing"],
            ["QC-07","Product Relationship Integrity","Related accessory IDs exist and relationship types are valid","Check when relationships are configured"],
        ],columns=["Rule","QC Component","Expected Condition","Exception Handling"])
        st.dataframe(qc_rules,use_container_width=True,hide_index=True)
        st.caption("These are portfolio-designed QC controls, not a claim that they are an exact out-of-the-box Oracle checklist.")
        if st.button("Run Post-Matching QC",type="primary"):
            qc_id="QC-"+uuid.uuid4().hex[:10].upper()
            master_scope=read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings','QC Failed')")
            master_results=[]
            for _,r in master_scope.iterrows():
                failures=[]; warnings=[]
                for key,label in [("product_name","Product Name"),("brand","Brand"),("model_number","Model Number"),("colour","Colour"),("product_type","Product Type"),("source_url","Source URL")]:
                    if not is_captured(r.get(key)): failures.append(f"{label} is missing")
                duplicate=read_df("SELECT mdm_id FROM masters WHERE lower(trim(brand))=? AND lower(trim(model_number))=? AND lower(trim(colour))=? AND mdm_id<>?",(norm(r.brand),norm(r.model_number),norm(r.colour),r.mdm_id))
                if not duplicate.empty: failures.append("Duplicate Brand + Model + Colour identity")
                for key,label in FEATURE_FIELDS:
                    if not is_captured(r.get(key)): warnings.append(f"Optional feature not disclosed: {label}")
                status="Fail" if failures else ("Pass with Warnings" if warnings else "Pass")
                master_results.append({"Subject Type":"MDM Master","Subject ID":r.mdm_id,"MDM ID":r.mdm_id,"Product":r.product_name,"Status":status,"Failures":"; ".join(failures),"Warnings":"; ".join(warnings)})
                new_status="QC Failed" if failures else ("Ready for Use with Warnings" if warnings else "Ready for Use")
                write("UPDATE masters SET status=? WHERE mdm_id=?",(new_status,r.mdm_id))
                write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)",("QCR-"+uuid.uuid4().hex[:10],qc_id,"MDM Master",r.mdm_id,r.mdm_id,status,json.dumps({"failures":failures,"warnings":warnings},ensure_ascii=False),now_utc()))
            link_results=[]
            links=read_df("SELECT me.* FROM match_events me JOIN raw_records rr ON rr.record_id=me.record_id WHERE me.decision IN ('AUTO_MATCH','HUMAN_MATCH') AND COALESCE(rr.translation_status,'') NOT LIKE 'Archived%'")
            for _,ev in links.iterrows():
                src=one("SELECT * FROM raw_records WHERE record_id=?",(ev.record_id,)); master=one("SELECT * FROM masters WHERE mdm_id=?",(ev.mdm_id,)); failures=[]; warnings=[]
                if not src or not master: failures.append("Incoming record or MDM Master could not be found")
                else:
                    for key,label in [("brand","Brand"),("model_number","Model Number"),("colour","Colour")]:
                        if not is_captured(src.get(key)) or not is_captured(master.get(key)): failures.append(f"{label} missing")
                        elif norm(src.get(key))!=norm(master.get(key)): failures.append(f"{label} mismatch")
                    if src.get("translation_status")!="Verified": failures.append("Source record is not Translation Verified")
                    if not is_captured(src.get("source_url")) or not is_captured(src.get("retailer") or src.get("source_name")): failures.append("Source provenance is incomplete")
                status="Fail" if failures else "Pass"
                link_results.append({"Subject Type":"Matched Source Link","Subject ID":ev.record_id,"MDM ID":ev.mdm_id,"Product":master.get("product_name") if master else "","Status":status,"Failures":"; ".join(failures),"Warnings":"; ".join(warnings)})
                write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)",("QCR-"+uuid.uuid4().hex[:10],qc_id,"Matched Source Link",ev.record_id,ev.mdm_id,status,json.dumps({"failures":failures,"warnings":warnings},ensure_ascii=False),now_utc()))
            result_df=pd.DataFrame(master_results+link_results)
            write("INSERT INTO qc_runs VALUES (?,?,?)",(qc_id,result_df.to_json(orient="records"),now_utc()))
            st.session_state["last_qc_id"]=qc_id; st.session_state["last_qc_results"]=result_df
            st.success(f"QC completed: {len(master_results)} MDM products and {len(link_results)} matched source links checked.")
        result_df=st.session_state.get("last_qc_results")
        if result_df is not None:
            c1,c2,c3=st.columns(3); c1.metric("Subjects Checked",len(result_df)); c2.metric("Pass / Warnings",int(result_df.Status.isin(["Pass","Pass with Warnings"]).sum())); c3.metric("Failed",int((result_df.Status=="Fail").sum()))
            st.dataframe(result_df,use_container_width=True,hide_index=True)
        else: st.caption("Run QC to create record-level validation results.")
    with tab_audit:
        audit=pd.DataFrame([
            ["AUD-001","RAW-DEMO-004","Fail","Model Number","Suffix removed during normalization","Over-aggressive suffix normalization"],
            ["AUD-002","RAW-DEMO-009","Fail","Colour","Image treated as confirmed colour evidence","Image evidence given too much weight"],
            ["AUD-003","RAW-DEMO-015","Pass","","Identity fields verified","No issue"],
            ["AUD-004","RAW-DEMO-023","Pass","","Identity fields verified","No issue"],
        ],columns=["Audit ID","Incoming Record","Result","Incorrect Field","Finding","Root Cause"])
        metrics([("Illustrative Audit Sample",len(audit),"Synthetic test cases, not measured AI accuracy."),("Pass",int((audit.Result=="Pass").sum()),"Passed sample checks."),("Fail",int((audit.Result=="Fail").sum()),"Known sample errors to investigate.")])
        st.dataframe(audit,use_container_width=True,hide_index=True)
        failed=audit[audit.Result=="Fail"]
        selected_audit=st.selectbox("Investigate sample error",failed["Audit ID"].tolist())
        item=failed[failed["Audit ID"]==selected_audit].iloc[0]
        suggested="Preserve the complete Model Number including suffixes; never remove suffixes without approved policy." if item["Incorrect Field"]=="Model Number" else "Treat image colour only as supporting evidence; require explicit source-stated colour evidence."
        with st.form("audit_feedback"):
            cause=st.text_area("Confirmed root cause",value=item["Root Cause"])
            action=st.text_area("Proposed rule / prompt improvement",value=suggested)
            regression=st.text_area("Regression test to add",value="Add this scenario and a related edge case to the matching regression set.")
            save_audit=st.form_submit_button("Save audit finding")
        if save_audit and cause.strip() and action.strip() and regression.strip():
            write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)",("FDB-"+uuid.uuid4().hex[:10],item["Incoming Record"],item["Incorrect Field"],cause.strip(),action.strip(),regression.strip(),now_utc()))
            st.success("Audit finding saved to the controlled improvement backlog.")
        improvements=read_df("SELECT related_id,issue_field,root_cause,corrective_action,regression_test,created_at FROM feedback ORDER BY created_at DESC")
        if not improvements.empty:
            with st.expander(f"Improvement backlog ({len(improvements)} items)"):
                st.dataframe(improvements,use_container_width=True,hide_index=True)

# ============================== READY FOR USE ================================
elif page == "Ready for Use":
    hero("PHASE 6", "Ready for Use", "The final output layer: Master Products that passed mandatory QC checks.")
    ready=read_df("SELECT * FROM masters WHERE status IN ('Ready for Use','Ready for Use with Warnings') ORDER BY brand,model_number")
    failed=read_df("SELECT * FROM masters WHERE status='QC Failed' ORDER BY brand,model_number")
    metrics([("Ready for Use",len(ready),"No blocking quality failures."),("Ready with Warnings",int((ready.status=="Ready for Use with Warnings").sum()) if not ready.empty else 0,"Optional feature gaps accepted as warnings."),("QC Failed",len(failed),"Must be corrected and checked again.")])
    if ready.empty: st.info("No MDM records have passed QC yet. Run QC after matching / product approval.")
    else:
        view=ready[["mdm_id","product_name","brand","model_number","colour","product_type","status"]].copy()
        view.columns=["MDM ID","Product Name","Brand","Model Number","Colour","Product Type","Readiness"]
        st.dataframe(view,use_container_width=True,hide_index=True)
        st.download_button("Export Ready-for-Use Master Data (CSV)",data=ready.to_csv(index=False).encode("utf-8-sig"),file_name="ready_for_use_mdm_products.csv",mime="text/csv")
    if not failed.empty:
        with st.expander(f"QC Failed records ({len(failed)})"):
            st.dataframe(failed[["mdm_id","product_name","brand","model_number","colour","status"]],use_container_width=True,hide_index=True)
    st.info("This represents the quality-checked product data output layer. A future production implementation could connect it to Power BI, APIs and downstream business applications.")

st.divider()
st.caption(f"Portfolio prototype · v{APP_VERSION} · SQLite demo data · 112 bundled synthetic incoming observations on a fresh workspace · Not a production MDM or a live retailer dataset.")

def jsonld_products(obj):
    if isinstance(obj, list):
        for x in obj:
            yield from jsonld_products(x)
    elif isinstance(obj, dict):
        kinds = obj.get("@type", [])
        if isinstance(kinds, str): kinds = [kinds]
        if any(str(k).lower().endswith("product") for k in kinds): yield obj
        for v in obj.values():
            if isinstance(v, (dict, list)): yield from jsonld_products(v)


def value_text(v):
    if isinstance(v, dict): return str(v.get("name") or v.get("@id") or "").strip()
    if isinstance(v, list): return value_text(v[0]) if v else ""
    return str(v or "").strip()


def live_crawl(url, source_name, confirmed_permission, product_type):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Enter a complete http:// or https:// URL.")
    if not confirmed_permission:
        raise PermissionError("Please confirm that you reviewed the website's terms and have permission to collect the page.")
    origin = f"{parsed.scheme}://{parsed.netloc}"
    rp = RobotFileParser()
    robots_url = urljoin(origin, "/robots.txt")
    robots_resp = requests.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=12)
    if robots_resp.status_code not in (200, 404, 410):
        raise PermissionError(f"Could not verify robots.txt (HTTP {robots_resp.status_code}); crawl stopped.")
    rp.parse(robots_resp.text.splitlines() if robots_resp.status_code == 200 else [])
    if not rp.can_fetch(USER_AGENT, url):
        raise PermissionError("robots.txt disallows this URL for this crawler.")
    resp = requests.get(url, headers={"User-Agent": USER_AGENT, "Accept":"text/html,application/xhtml+xml"}, timeout=20)
    if resp.status_code == 429:
        raise RuntimeError("The website rate-limited the request (HTTP 429). Stop; do not retry repeatedly.")
    resp.raise_for_status()
    if "html" not in resp.headers.get("Content-Type", "").lower():
        raise ValueError("The URL did not return an HTML page.")
    soup = BeautifulSoup(resp.text, "html.parser")
    products, all_json = [], []
    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        try:
            obj = json.loads(script.string or script.get_text())
            all_json.append(obj)
            products.extend(jsonld_products(obj))
        except Exception:
            continue
    product = max(products, key=lambda x: sum(bool(x.get(k)) for k in ("name","brand","model","mpn","sku","color","image")), default={})
    brand = product.get("brand", "")
    if isinstance(brand, (dict,list)): brand = value_text(brand)
    def meta(*selectors):
        for sel in selectors:
            n = soup.select_one(sel)
            if n:
                v = n.get("content") or n.get("href") or ""
                if v: return str(v).strip()
        return ""
    name = value_text(product.get("name")) or meta('meta[property="og:title"]')
    if not name and soup.title: name = soup.title.get_text(" ", strip=True)
    images = []
    image_value = product.get("image", [])
    raw_images = image_value if isinstance(image_value, list) else [image_value]
    for item in raw_images:
        u = value_text(item) if isinstance(item, dict) else str(item or "")
        if u:
            u = urljoin(url,u)
            if u not in images: images.append(u)
    og = meta('meta[property="og:image"]','meta[name="twitter:image"]')
    if og and urljoin(url,og) not in images: images.append(urljoin(url,og))
    for img in soup.find_all("img"):
        u = img.get("data-src") or img.get("data-original") or img.get("src")
        if u and not str(u).startswith("data:"):
            full = urljoin(url,str(u))
            if full not in images: images.append(full)
        if len(images) >= 12: break
    return {
        "source_name":source_name or parsed.netloc,"source_url":url,"captured_at":now_utc(),
        "product_name":name,"brand":value_text(brand) or meta('meta[property="product:brand"]'),
        "model_number":value_text(product.get("model")),"mpn":value_text(product.get("mpn")),
        "sku":value_text(product.get("sku")),"gtin":value_text(product.get("gtin13") or product.get("gtin14") or product.get("gtin")),
        "colour":value_text(product.get("color") or product.get("colour")) or meta('meta[property="product:color"]'),
        "description":value_text(product.get("description")) or meta('meta[name="description"]'),
        "image_urls":images[:12],"product_type":product_type,"crawl_status":"Live Crawl","http_status":resp.status_code,
        # Optional features are left blank unless a future approved extractor explicitly identifies them.
        "technology":"", "rechargeable":"", "battery_type":"", "cleaning_modes":"", "charging_interface":"", "movement_rate":"",
    }


def download_page_images(record_id, image_urls, max_images=6, max_bytes=6 * 1024 * 1024):
    """Download a small number of image candidates for the local portfolio demo."""
    folder = DATA_DIR / "live_images"
    folder.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    for index, image_url in enumerate(image_urls[:max_images], start=1):
        image_id = "IMG-" + uuid.uuid4().hex[:8].upper()
        local_path = ""
        content_type = ""
        file_size = 0
        digest = ""
        status = "FAILED"
        error = ""
        try:
            response = requests.get(image_url, headers={"User-Agent": USER_AGENT}, timeout=15, stream=True)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
            if not content_type.startswith("image/"):
                raise ValueError("URL did not return an image content type")
            chunks=[]
            for chunk in response.iter_content(64 * 1024):
                if not chunk: continue
                file_size += len(chunk)
                if file_size > max_bytes: raise ValueError("Image exceeded the 6 MB download limit")
                chunks.append(chunk)
            content=b"".join(chunks)
            if not content: raise ValueError("Empty image response")
            digest=hashlib.sha256(content).hexdigest()
            ext=mimetypes.guess_extension(content_type) or Path(urlparse(image_url).path).suffix or ".img"
            if ext == ".jpe": ext = ".jpg"
            path=folder / f"{record_id}_{index:02d}_{digest[:10]}{ext}"
            path.write_bytes(content)
            local_path=str(path.relative_to(APP_DIR))
            status="SAVED"
            downloaded += 1
        except Exception as exc:
            error=str(exc)
        write("INSERT INTO raw_images VALUES (?,?,?,?,?,?,?,?,?,?)",(image_id,record_id,image_url,local_path,content_type,file_size,digest,"Page image candidate",status,error))
    return downloaded



def save_raw(data):
    rid = "RAW-LIVE-" + uuid.uuid4().hex[:8].upper()
    original_values = {
        "original_product_name": data.get("product_name", ""), "original_brand": data.get("brand", ""),
        "original_model_number": data.get("model_number", ""), "original_mpn": data.get("mpn", ""),
        "original_sku": data.get("sku", ""), "original_gtin": data.get("gtin", ""), "original_colour": data.get("colour", ""),
        "original_description": data.get("description", ""), "original_technology": data.get("technology", ""),
        "original_rechargeable": data.get("rechargeable", ""), "original_battery_type": data.get("battery_type", ""),
        "original_cleaning_modes": data.get("cleaning_modes", ""), "original_charging_interface": data.get("charging_interface", ""),
        "original_movement_rate": data.get("movement_rate", ""),
    }
    cols = ["record_id","source_name","source_url","captured_at","product_name","brand","model_number","mpn","sku","gtin","colour","description","image_urls","product_type","crawl_status","is_demo","technology","rechargeable","battery_type","cleaning_modes","charging_interface","movement_rate","retailer"] + list(original_values.keys()) + ["translation_status"]
    vals = [rid, data.get("source_name", ""), data["source_url"], data.get("captured_at", now_utc()), "", "", original_values["original_model_number"], "", "", "", "", "", json.dumps(data.get("image_urls", [])), data.get("product_type", "Electric Toothbrush"), data.get("crawl_status", "Live Crawl"), 0, "", "", "", "", "", "", data.get("source_name", "")]
    vals += list(original_values.values()) + ["Pending Translation"]
    write(f"INSERT INTO raw_records ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})", tuple(vals))
    return rid
