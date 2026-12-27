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
import math
from datetime import datetime, timezone, timedelta, date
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
USER_AGENT = "AIProductIntelligencePlatform/1.8"
APP_VERSION = "1.8"
SCHEMA_VERSION = 7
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
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {gap:3px !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {
    box-sizing:border-box; width:100%; min-height:34px; padding:.38rem .68rem !important;
    margin:0 !important; border:1px solid transparent; border-radius:12px;
    background:transparent; transition:background .16s ease,border-color .16s ease,transform .16s ease;
}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {background:#EEF3F8; border-color:#E2E8F0;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {background:#E8F2FB; border:1px solid #D3E4F5; color:#174A73; font-weight:650;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {display:none !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label p {font-size:.86rem; margin:0;}
[data-testid="stSidebar"] hr {margin:.6rem 0 !important; border-color:#E8EDF3;}
.sidebar-brand {padding:.2rem .15rem .55rem; margin-bottom:.25rem;}
.sidebar-brand-kicker {font-size:.66rem; letter-spacing:.13em; font-weight:750; color:#7A8BA0; margin:0 0 .38rem 0;}
.sidebar-brand-title {font-size:1.12rem; line-height:1.12; letter-spacing:-.025em; font-weight:760; color:#1D3553; margin:0;}
.sidebar-brand-subtitle {font-size:.72rem; line-height:1.3; color:#7A8798; margin:.42rem 0 0 0;}
/* Keep Streamlit's sidebar collapse/expand affordances visible in both states. */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarExpandButton"], [data-testid="collapsedControl"] {
    display:flex !important; visibility:visible !important; opacity:1 !important; pointer-events:auto !important; z-index:100001 !important;
}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarExpandButton"] button, [data-testid="collapsedControl"] button {display:flex !important; visibility:visible !important; opacity:1 !important;}
.overview-banner {
    display:flex; flex-direction:column; gap:.82rem; box-sizing:border-box; width:100%;
    padding:1.05rem 1.25rem .95rem; margin:.55rem 0 1.15rem 0; border-radius:22px;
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
.operation-card {border:1px solid #E5EAF0;border-radius:16px;padding:.88rem 1rem;background:#FFFFFF;min-height:92px;}
.operation-card-title {font-size:.78rem;color:#6B7A8C;font-weight:650;margin-bottom:.3rem;}
.operation-card-value {font-size:1.45rem;line-height:1.18;color:#1D3553;font-weight:760;font-variant-numeric:tabular-nums;}
.operation-card-note {font-size:.74rem;color:#8491A1;margin-top:.28rem;}
.progress-track {height:9px;background:#E9EEF3;border-radius:99px;overflow:hidden;}
.progress-fill {height:9px;background:linear-gradient(90deg,#52B8AE,#249A91);border-radius:99px;}
.issue-card {border:1px solid #E5EAF0;border-radius:15px;padding:.8rem .95rem;background:#FBFCFE;margin-bottom:.4rem;}

.small-muted {font-size:.76rem;color:#718096;}
/* v1.8: restrained operations-software visual language; reduce the generic AI/gradient look. */
body, [data-testid="stAppViewContainer"] {background:#FFFFFF; color:#243447;}
.block-container {padding-top:1.1rem !important;}
.hero, .overview-banner {background:#F7F9FB !important; color:#1F3448 !important; border:1px solid #E4EAF0 !important; border-left:3px solid #4D8D91 !important; border-radius:12px !important; box-shadow:none !important; padding:.82rem 1rem !important; margin:.35rem 0 1rem 0 !important;}
.hero .eyebrow, .overview-banner .eyebrow {color:#66818C !important; opacity:1 !important; letter-spacing:.09em !important; font-size:.64rem !important;}
.hero h1, .overview-banner h1 {color:#20364B !important; font-size:1.42rem !important; line-height:1.16 !important; margin:.18rem 0 .28rem !important; letter-spacing:-.02em !important;}
.hero p, .overview-banner .banner-subtitle {color:#657688 !important; font-size:.84rem !important;}
.soft-card,.operation-card,.issue-card,.data-panel {border-radius:10px !important; box-shadow:none !important;}
.operation-card {padding:.72rem .85rem !important; min-height:82px !important;}
.operation-card-value {font-size:1.32rem !important;}
[data-testid="stMetric"] {background:#FFFFFF !important; border:1px solid #E4EAF0 !important; border-radius:10px !important; box-shadow:none !important;}
.stButton>button,.stFormSubmitButton>button,[data-testid="stDownloadButton"] button {border-radius:8px !important; font-weight:600; box-shadow:none !important;}
[data-testid="stSidebar"] {background:#F8FAFB !important; border-right:1px solid #E5EAF0 !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {background:#EAF1F2 !important; border-color:#D5E2E3 !important; color:#315F64 !important;}
.reference-row {display:flex;align-items:flex-start;justify-content:space-between;gap:.8rem;padding:.35rem 0;border-bottom:1px solid #EDF1F4;font-size:.82rem;}
.reference-key {font-weight:650;color:#34495E;min-width:110px;}
.reference-aliases {color:#657688;text-align:right;}
.draft-status {font-size:.76rem;color:#587D72;background:#EFF7F3;border:1px solid #DDEDE4;border-radius:7px;padding:.35rem .55rem;display:inline-block;}
.pool-card {border:1px solid #E3E9EF;border-radius:10px;padding:.7rem .85rem;background:#FFFFFF;margin:.35rem 0;}
@media (max-width:720px) {.hero h1,.overview-banner h1 {font-size:1.25rem !important;}}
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

    # v1.7: product-group segmentation and persisted Operations planning.
    for table_name in ("raw_records", "masters"):
        cols = {r[1] for r in cur.execute(f"PRAGMA table_info({table_name})").fetchall()}
        if "product_group" not in cols:
            cur.execute(f"ALTER TABLE {table_name} ADD COLUMN product_group TEXT DEFAULT 'Dental Care'")
        cur.execute(f"UPDATE {table_name} SET product_group='Dental Care' WHERE COALESCE(product_group,'')=''")

    cur.execute("""CREATE TABLE IF NOT EXISTS staff_capacity (
        staff_name TEXT NOT NULL, work_date TEXT NOT NULL, product_group TEXT NOT NULL DEFAULT 'Dental Care',
        retailers_json TEXT NOT NULL DEFAULT '[]', work_hours REAL NOT NULL DEFAULT 8,
        matching_capacity INTEGER NOT NULL DEFAULT 0, translation_capacity INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL, PRIMARY KEY(staff_name,work_date,product_group))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS intake_targets (
        product_group TEXT NOT NULL, retailer_key TEXT NOT NULL, planned_volume INTEGER NOT NULL DEFAULT 0,
        collection_due_date TEXT NOT NULL DEFAULT '', ingestion_capacity_daily INTEGER NOT NULL DEFAULT 100,
        updated_at TEXT NOT NULL, PRIMARY KEY(product_group,retailer_key))""")
    # v1.8: durable autosaved work-in-progress and a hand-off pool between operations stages.
    cur.execute("""CREATE TABLE IF NOT EXISTS matching_review_drafts (
        record_id TEXT PRIMARY KEY, draft_json TEXT NOT NULL DEFAULT '{}', updated_at TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS product_creation_drafts (
        record_id TEXT PRIMARY KEY, draft_json TEXT NOT NULL DEFAULT '{}', updated_at TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS decision_pool (
        record_id TEXT PRIMARY KEY, decision TEXT NOT NULL, mdm_id TEXT DEFAULT '',
        payload_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    # Preserve pre-v1.8 human decisions as hand-offs in the new Operations Pool.
    for legacy_review in cur.execute("SELECT record_id,decision,mdm_id,issue_field,root_cause,notes,created_at FROM reviews WHERE decision='SEND_TO_CREATION'").fetchall():
        payload = {"issue_field": legacy_review["issue_field"], "review_reason": legacy_review["root_cause"],
                   "reviewer_comment": legacy_review["notes"], "reviewed_by": "Operations Staff"}
        cur.execute("INSERT OR IGNORE INTO decision_pool(record_id,decision,mdm_id,payload_json,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
                    (legacy_review["record_id"], "SEND_TO_CREATION", legacy_review["mdm_id"] or "",
                     json.dumps(payload, ensure_ascii=False), "Pending Product Creation",
                     legacy_review["created_at"] or now_utc(), now_utc()))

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


def load_json_draft(table_name, record_id):
    """Load an autosaved UI draft from one of the two fixed draft tables."""
    if table_name not in {"matching_review_drafts", "product_creation_drafts"}:
        raise ValueError("Unsupported draft table")
    row = one(f"SELECT draft_json FROM {table_name} WHERE record_id=?", (record_id,))
    try:
        return json.loads(row["draft_json"] or "{}") if row else {}
    except (TypeError, json.JSONDecodeError):
        return {}


def save_json_draft(table_name, record_id, payload):
    """Persist in-progress form values so page navigation and reruns cannot discard them."""
    if table_name not in {"matching_review_drafts", "product_creation_drafts"}:
        raise ValueError("Unsupported draft table")
    write(f"INSERT INTO {table_name}(record_id,draft_json,updated_at) VALUES (?,?,?) "
          f"ON CONFLICT(record_id) DO UPDATE SET draft_json=excluded.draft_json,updated_at=excluded.updated_at",
          (record_id, json.dumps(payload, ensure_ascii=False), now_utc()))


def remember_segmented_value(widget_key):
    st.session_state[f"_saved_{widget_key}"] = st.session_state.get(widget_key)


def persistent_segmented_control(label, options, key, default, **kwargs):
    """Keep a page's last subview even when its Streamlit widget is temporarily unrendered."""
    saved = st.session_state.get(f"_saved_{key}", default)
    if saved not in options:
        saved = default
    if key not in st.session_state:
        st.session_state[key] = saved
    return st.segmented_control(label, options, key=key,
                                on_change=remember_segmented_value, args=(key,), **kwargs)


def save_matching_draft_from_widgets(record_id, prefix):
    payload = {
        "action": st.session_state.get(prefix + "_action", "Hold / request more evidence"),
        "chosen_mdm": st.session_state.get(prefix + "_mdm", ""),
        "reviewer_comment": st.session_state.get(prefix + "_comment", ""),
    }
    save_json_draft("matching_review_drafts", record_id, payload)


def save_creation_draft_from_widgets(record_id, prefix):
    field_names = ["product_name", "brand", "model_number", "colour", "product_group", "product_type",
                   "source_url", "technology", "rechargeable", "battery_type", "charging_interface",
                   "cleaning_modes", "movement_rate", "verification_notes"]
    payload = {name: st.session_state.get(prefix + "_" + name, "") for name in field_names}
    save_json_draft("product_creation_drafts", record_id, payload)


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


def canonicalize_import_row(row: dict, default_retailer: str, product_type: str, product_group: str = "Dental Care") -> dict:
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
    result["product_group"] = product_group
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
                        "mpn", "sku", "gtin", "colour", "description", "image_urls", "product_type", "product_group", "crawl_status", "is_demo",
                        "technology", "rechargeable", "battery_type", "cleaning_modes", "charging_interface", "movement_rate",
                        "retailer", *originals.keys(), "translation_status", "batch_id", "source_fingerprint", "original_extra_fields"
                    ]
                    values = [
                        rid, retailer, payload.get("source_url", ""), now_utc(), "", "", originals["original_model_number"],
                        "", "", "", "", "", "[]", payload.get("product_type", "Electric Toothbrush"), payload.get("product_group", "Dental Care"),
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


def save_raw(data, product_group="Dental Care"):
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
    cols = ["record_id","source_name","source_url","captured_at","product_name","brand","model_number","mpn","sku","gtin","colour","description","image_urls","product_type","crawl_status","is_demo","technology","rechargeable","battery_type","cleaning_modes","charging_interface","movement_rate","retailer","product_group"] + list(originals.keys()) + ["translation_status"]
    values = [rid, data.get("source_name", ""), data["source_url"], data.get("captured_at", now_utc()), "", "", originals["original_model_number"], "", "", "", "", "", json.dumps(data.get("image_urls", [])), data.get("product_type", "Electric Toothbrush"), data.get("crawl_status", "Live Crawl"), 0, "", "", "", "", "", "", data.get("source_name", ""), product_group]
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
    affected_ids = affected.record_id.tolist()
    for rid in affected_ids:
        standardize_record(rid)
    new_matches = run_auto_matching(record_ids=affected_ids) if affected_ids else []
    run_qc_validation()
    return True, "Mapping approved, Dictionary updated and affected records rechecked."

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


def run_auto_matching(reprocess=False, record_ids=None, product_group=None):
    masters = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings') ORDER BY mdm_id")
    raws = read_df("SELECT * FROM raw_records WHERE translation_status='Verified' ORDER BY captured_at")
    if product_group and product_group != "All Product Groups":
        raws = raws[raws.product_group.fillna("Dental Care").eq(product_group)].copy()
    latest = latest_events()
    latest_map = dict(zip(latest.record_id, latest.decision)) if not latest.empty else {}
    results = []
    target_ids = set(record_ids or [])
    for _, raw in raws.iterrows():
        rid = raw["record_id"]
        targeted_recheck = bool(target_ids) and rid in target_ids
        if not reprocess and not targeted_recheck and rid in latest_map and latest_map[rid] in {"AUTO_MATCH", "HUMAN_REVIEW", "PRODUCT_CREATION_CANDIDATE", "HUMAN_MATCH", "SEND_TO_CREATION", "HOLD"}:
            continue
        raw_group = str(raw.get("product_group") or "Dental Care")
        same_group_masters = masters[masters.product_group.fillna("Dental Care").eq(raw_group)].copy() if not masters.empty else masters
        result = evaluate(raw.to_dict(), same_group_masters.to_dict("records"))
        mdm_id = result["selected"]["MDM ID"] if result.get("selected") else ""
        write("INSERT INTO match_events VALUES (?,?,?,?,?,?)", ("MATCH-" + uuid.uuid4().hex[:10].upper(), rid, result["decision"], mdm_id, json.dumps(result, ensure_ascii=False), now_utc()))
        results.append((rid, result["decision"], mdm_id))
    return results

def run_qc_validation():
    """Run deterministic QC and persist a complete audit snapshot."""
    qc_id = "QC-" + uuid.uuid4().hex[:10].upper()
    master_scope = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings','QC Failed')")
    master_results = []
    for _, r in master_scope.iterrows():
        failures, warnings = [], []
        for key, label in [("product_name","Product Name"),("brand","Brand"),("model_number","Model Number"),("colour","Colour"),("product_type","Product Type"),("source_url","Source URL")]:
            if not is_captured(r.get(key)): failures.append(f"{label} is missing")
        duplicate = read_df("SELECT mdm_id FROM masters WHERE COALESCE(product_group,'Dental Care')=? AND lower(trim(brand))=? AND lower(trim(model_number))=? AND lower(trim(colour))=? AND mdm_id<>?", (str(r.get("product_group") or "Dental Care"), norm(r.brand), norm(r.model_number), norm(r.colour), r.mdm_id))
        if not duplicate.empty: failures.append("Duplicate Brand + Model + Colour identity")
        for key, label in FEATURE_FIELDS:
            if not is_captured(r.get(key)): warnings.append(f"Optional feature not disclosed: {label}")
        status = "Fail" if failures else ("Pass with Warnings" if warnings else "Pass")
        master_results.append({"Subject Type":"MDM Master","Subject ID":r.mdm_id,"MDM ID":r.mdm_id,"Product":r.product_name,"Status":status,"Failures":failures,"Warnings":warnings})
        new_status = "QC Failed" if failures else ("Ready for Use with Warnings" if warnings else "Ready for Use")
        write("UPDATE masters SET status=? WHERE mdm_id=?", (new_status, r.mdm_id))
        write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)", ("QCR-"+uuid.uuid4().hex[:10], qc_id, "MDM Master", r.mdm_id, r.mdm_id, status, json.dumps({"failures":failures,"warnings":warnings}, ensure_ascii=False), now_utc()))
    link_results = []
    links = read_df("SELECT me.* FROM match_events me JOIN raw_records rr ON rr.record_id=me.record_id WHERE me.decision IN ('AUTO_MATCH','HUMAN_MATCH') AND COALESCE(rr.translation_status,'') NOT LIKE 'Archived%'")
    for _, ev in links.iterrows():
        src = one("SELECT * FROM raw_records WHERE record_id=?", (ev.record_id,))
        master = one("SELECT * FROM masters WHERE mdm_id=?", (ev.mdm_id,))
        failures, warnings = [], []
        if not src or not master:
            failures.append("Incoming record or MDM Master could not be found")
        else:
            for key, label in [("brand","Brand"),("model_number","Model Number"),("colour","Colour")]:
                if not is_captured(src.get(key)) or not is_captured(master.get(key)): failures.append(f"{label} missing")
                elif norm(src.get(key)) != norm(master.get(key)): failures.append(f"{label} mismatch")
            if src.get("translation_status") != "Verified": failures.append("Source record is not Translation Verified")
            if not is_captured(src.get("source_url")) or not is_captured(src.get("retailer") or src.get("source_name")): failures.append("Source provenance is incomplete")
        status = "Fail" if failures else "Pass"
        link_results.append({"Subject Type":"Matched Source Link","Subject ID":ev.record_id,"MDM ID":ev.mdm_id,"Product":master.get("product_name") if master else "","Status":status,"Failures":failures,"Warnings":warnings})
        write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)", ("QCR-"+uuid.uuid4().hex[:10], qc_id, "Matched Source Link", ev.record_id, ev.mdm_id, status, json.dumps({"failures":failures,"warnings":warnings}, ensure_ascii=False), now_utc()))
    combined = master_results + link_results
    result_json = json.dumps(combined, ensure_ascii=False)
    write("INSERT INTO qc_runs VALUES (?,?,?)", (qc_id, result_json, now_utc()))
    return {"qc_id":qc_id,"masters_checked":len(master_results),"links_checked":len(link_results),"failed":sum(1 for x in combined if x["Status"]=="Fail"),"warnings":sum(1 for x in combined if x["Status"]=="Pass with Warnings")}


def add_business_days(start_date, number_of_days):
    current = start_date
    remaining = max(0, int(number_of_days))
    while remaining:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current


def capacity_days(workload, daily_capacity):
    return 0 if workload <= 0 else (math.ceil(workload / daily_capacity) if daily_capacity > 0 else None)


def local_business_date():
    """Current calendar date in the app operator timezone (Malaysia, UTC+8)."""
    return (datetime.now(timezone.utc) + timedelta(hours=8)).date()


def run_automatic_pipeline():
    """Run dictionary translation, strict matching and QC for newly matched items."""
    standardize_all_pending()
    new_matches = run_auto_matching()
    run_qc_validation()
    return new_matches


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
    if not items:
        return
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        label, value = item[0], item[1]
        help_text = item[2] if len(item) > 2 else None
        col.metric(label, value, help=help_text)


def overview_banner(phase, title, subtitle, items=None):
    """Render a title banner only; Overview KPI cards stay independent below it."""
    st.markdown(
        '<section class="overview-banner">'
        '<div class="overview-banner-copy">'
        f'<div class="eyebrow">{html_lib.escape(str(phase))}</div>'
        f'<h1>{html_lib.escape(str(title))}</h1>'
        f'<p class="banner-subtitle">{html_lib.escape(str(subtitle))}</p>'
        '</div></section>',
        unsafe_allow_html=True,
    )


def link_table(df, source_col="Source Link"):
    """Legacy-compatible compact cards; never render spreadsheet-style record grids."""
    if df is None or df.empty:
        st.info("No records to display.")
        return
    for _, row in df.iterrows():
        with st.container(border=True):
            st.markdown(f"**{row.get('Product Name (Original)', 'Unnamed product')}**")
            st.caption(f"{row.get('Brand (Original','')} · {row.get('Model Number','')} · {row.get('Retailer','')}")
            if row.get(source_col): st.link_button("Open source", str(row.get(source_col)))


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


def render_dictionary_reference(field_key=None):
    """Show every approved source term compactly, grouped under its standard value."""
    if field_key:
        ref = read_df("SELECT source_term,standard_value FROM term_dictionary WHERE field_key=? AND status='Approved' ORDER BY standard_value,source_term", (field_key,))
    else:
        ref = read_df("SELECT field_key,source_term,standard_value FROM term_dictionary WHERE status='Approved' AND field_key NOT IN ('product_name','model_number') ORDER BY field_key,standard_value,source_term")
    if ref.empty:
        st.caption("No approved Dictionary references are available for this field yet.")
        return
    if field_key:
        grouped = ref.groupby("standard_value", dropna=False)
        for standard, group in grouped:
            aliases = " · ".join(str(v) for v in group.source_term.tolist())
            st.markdown(f'<div class="reference-row"><span class="reference-key">{html_lib.escape(str(standard))}</span><span class="reference-aliases">{html_lib.escape(aliases)}</span></div>', unsafe_allow_html=True)
    else:
        for key, field_group in ref.groupby("field_key", sort=True):
            st.markdown(f"**{html_lib.escape(FIELD_LABELS.get(key, key))}**")
            for standard, group in field_group.groupby("standard_value", dropna=False):
                aliases = " · ".join(str(v) for v in group.source_term.tolist())
                st.markdown(f'<div class="reference-row"><span class="reference-key">{html_lib.escape(str(standard))}</span><span class="reference-aliases">{html_lib.escape(aliases)}</span></div>', unsafe_allow_html=True)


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
    st.caption(f"OPERATIONS WORKSPACE · V{APP_VERSION}")
    page = st.radio("NAVIGATION", ["Overview", "Data Intake", "Translation", "MDM & Matching", "Product Creation", "QC & Insights", "Ready for Use"], key="main_navigation")
    st.divider()
    st.markdown("**Workspace**")
    st.caption("OPERATIONS WORKSPACE")
    st.caption("Python Dictionary validation · Strict identity checks")
    if st.button("Reset local workspace", use_container_width=True, help="Back up and recreate the starter dataset; removes local user changes."):
        if DB_PATH.exists():
            backup_path = BACKUP_DIR / f"portfolio_demo_before_reset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DB_PATH, backup_path)
            DB_PATH.unlink()
        for k in list(st.session_state.keys()):
            if k.startswith(("match_", "translation_", "qc_", "live_", "intake_", "selected_")):
                del st.session_state[k]
        init_db(); run_automatic_pipeline(); st.rerun()
    st.caption("A backup is created first. Use reset only when you want to remove local imports and saved work.")

# ================================= OVERVIEW ===================================
if page == "Overview":
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%'")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    events = latest_events()
    verified = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    pending_terms = int(read_df("SELECT COUNT(*) AS n FROM translation_reviews WHERE status='Pending'").iloc[0]["n"])
    overview_banner("AI PLATFORM", "Product Intelligence", "AI-Assisted Product Data Operations", [])
    st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    metrics([
        ("Raw Observations", len(raw), "Retailer source observations retained in Raw Staging."),
        ("Translation Verified", verified, "Records with approved controlled Dictionary values."),
        ("Pending Review Items", pending_terms, "Unknown controlled terms waiting for review."),
        ("MDM Catalogue", len(masters), "Master Products available in the catalogue."),
    ])
    st.markdown("### End-to-end workflow")
    st.graphviz_chart(r"""digraph workflow {
      graph [rankdir=TB, bgcolor="transparent", pad="0.20", nodesep="0.34", ranksep="0.44", splines=spline, outputorder=edgesfirst];
      node [shape=box, style="rounded,filled", fontname="Arial", fontsize=12, penwidth=1.35, margin="0.22,0.14", color="#D3DDE8", fillcolor="#F8FAFC", fontcolor="#20344D"];
      edge [fontname="Arial", fontsize=10, color="#8A9AAF", fontcolor="#52657D", penwidth=1.35, arrowsize=0.78];
      intake [label="1 · DATA INTAKE\nRaw product observations", fillcolor="#EFF6FF", color="#9CC5F0"];
      translate [label="2 · TRANSLATION\nApproved Dictionary lookup", fillcolor="#ECFDF5", color="#9ADBC2"];
      tcheck [label="All controlled terms approved?", fillcolor="#FFF8E8", color="#E7C77D", penwidth=1.7];
      treview [label="HUMAN TRANSLATION REVIEW\nReview unknown terms and approve mappings", fillcolor="#FFF8E8", color="#E7C77D"];
      matching [label="3 · MATCHING\nML-based / LLM-based decision support\nPython strict identity validation", fillcolor="#EEF2FF", color="#B4BFF4"];
      mdm [shape=cylinder, label="MDM CATALOGUE\nExisting Master Products", fillcolor="#F1F5F9", color="#9AAABD", penwidth=1.6];
      mcheck [label="Identity decision verified?", fillcolor="#FFF7ED", color="#F0BD84", penwidth=1.7];
      mreview [label="HUMAN MATCHING REVIEW\nResolve missing / conflicting / ambiguous cases", fillcolor="#FFF8E8", color="#E7C77D"];
      creation [label="4 · PRODUCT CREATION\nOnly after confirming no existing MDM product", fillcolor="#F5F3FF", color="#C7B9F1"];
      qc [label="5 · QC & INSIGHTS\nAttributes · duplicates · source traceability", fillcolor="#F1F5F9", color="#B7C3D1"];
      ready [label="6 · READY FOR USE\nQuality-checked Master Data", fillcolor="#ECFDF3", color="#9AD8AC", penwidth=1.6];
      intake -> translate -> tcheck;
      tcheck -> matching [label="YES"];
      tcheck -> treview [label="NO"];
      treview -> translate [label="Approved mapping; re-check"];
      matching -> mdm [dir=both, label="Search / compare"];
      matching -> mcheck;
      mcheck -> ready [label="YES"];
      mcheck -> mreview [label="NO"];
      mreview -> matching [label="Existing product"];
      mreview -> creation [label="New product confirmed"];
      mreview -> mreview [label="Insufficient evidence"];
      creation -> qc [label="Draft approved"];
      ready -> qc [dir=back, label="Re-validation after changes"];
      qc -> ready;
    }""", use_container_width=True)
    st.caption("The MDM Catalogue is the reference dataset used by Matching. Human Review is reserved for missing, conflicting or ambiguous evidence.")

elif page == "Data Intake":
    hero("PHASE 1", "Data Intake", "Bring retailer observations into Raw Staging while preserving the original source values.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    subview = persistent_segmented_control("DATA INTAKE", ["Incoming Records", "Intake Dashboard", "CSV / Excel Import", "Live Crawl"], default="Intake Dashboard", key="data_intake_view", label_visibility="collapsed")
    if subview == "Intake Dashboard":
        available_groups = sorted(x for x in raw.product_group.dropna().astype(str).unique().tolist() if x) if not raw.empty else ["Dental Care"]
        group_options = list(dict.fromkeys(available_groups + ["Beauty & Personal Care", "Home Appliances", "Consumer Electronics"]))
        selected_group = st.selectbox("Product Group", group_options, index=group_options.index("Dental Care") if "Dental Care" in group_options else 0, key="intake_product_group")
        group_raw = raw[raw.product_group.fillna("Dental Care").eq(selected_group)].copy() if not raw.empty else pd.DataFrame()
        found_retailers = sorted(x for x in group_raw.retailer.dropna().astype(str).unique().tolist() if x)
        retailer_options = list(dict.fromkeys(found_retailers + ["Taobao", "Tmall", "Lazada", "JD.com", "Pinduoduo", "Suning"]))
        selected_retailers = st.multiselect("Retailer · Select one or more platforms", retailer_options, default=found_retailers, key="intake_retailers")
        use_retailers = selected_retailers if selected_retailers else retailer_options
        if not selected_retailers:
            st.caption("No retailer selected means All Retailers.")
        filtered = group_raw[group_raw.retailer.fillna("Not specified").isin(use_retailers)].copy() if not group_raw.empty else pd.DataFrame()
        selected_all = set(use_retailers) >= set(found_retailers) if found_retailers else True
        retailer_key = "__ALL__" if selected_all else "|".join(sorted(use_retailers))
        loaded = len(filtered)
        batch_queue = read_df("""SELECT i.status, i.row_payload, b.default_retailer
            FROM ingestion_batch_items i JOIN ingestion_batches b ON b.batch_id=i.batch_id
            WHERE i.status IN ('Pending','Processing','Failed')""")
        pending_intake = 0
        if not batch_queue.empty:
            for _, queue_item in batch_queue.iterrows():
                try: queue_payload = json.loads(queue_item.row_payload or "{}")
                except Exception: queue_payload = {}
                queue_group = str(queue_payload.get("product_group") or "Dental Care")
                queue_retailer = str(queue_payload.get("retailer") or queue_item.default_retailer or "CSV/Excel Upload")
                if queue_group == selected_group and queue_retailer in use_retailers:
                    pending_intake += 1
        # Loaded records have already been saved to Raw Staging; queued/failed batch rows are not counted as loaded.
        completed = loaded
        saved_plan = one("SELECT * FROM intake_targets WHERE product_group=? AND retailer_key=?", (selected_group, retailer_key))
        default_target = int(saved_plan["planned_volume"]) if saved_plan else loaded
        default_due = date.fromisoformat(saved_plan["collection_due_date"]) if saved_plan and saved_plan.get("collection_due_date") else local_business_date() + timedelta(days=5)
        default_daily = int(saved_plan["ingestion_capacity_daily"]) if saved_plan else 100
        st.markdown("#### Intake volume")
        intake_metrics = [
            ("Expected Total Volume", default_target, "Editable planning target for the selected product group and retailer scope."),
            ("Crawled / Loaded", loaded, "Source records already stored in Raw Staging."),
            ("Pending", pending_intake, "Import rows waiting to be processed or retried; not yet loaded into Raw Staging."),
            ("Completed", completed, "Records successfully imported and saved in Raw Staging."),
        ]
        metrics([item for item in intake_metrics if int(item[1]) > 0 and (item[0] != "Expected Total Volume" or bool(saved_plan))])
        if not saved_plan:
            st.info("Set the expected volume and collection date in the operation plan below to activate collection and ingestion estimates.")
        planned_remaining = max(0, default_target - loaded)
        collection_progress = min(1.0, loaded / default_target) if saved_plan and default_target else 0.0
        process_total = completed + pending_intake
        process_progress = min(1.0, completed / process_total) if process_total else 1.0
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Collection progress**")
            if saved_plan:
                st.markdown(f'<div class="small-muted">{loaded:,} loaded · {planned_remaining:,} remaining · {collection_progress:.0%}</div><div class="progress-track"><div class="progress-fill" style="width:{collection_progress*100:.1f}%"></div></div>', unsafe_allow_html=True)
            else:
                st.caption(f"{loaded:,} records are currently loaded. Save an expected volume to track collection progress.")
        with c2:
            st.markdown("**Intake processing progress**")
            st.markdown(f'<div class="small-muted">{completed:,} completed · {pending_intake:,} pending · {process_progress:.0%}</div><div class="progress-track"><div class="progress-fill" style="width:{process_progress*100:.1f}%"></div></div>', unsafe_allow_html=True)
        with st.expander("Adjust collection plan and system-ingestion estimate", expanded=not bool(saved_plan)):
            with st.form("intake_plan_form"):
                pc1, pc2, pc3 = st.columns(3)
                plan_widget_key = re.sub(r"[^A-Za-z0-9_]+", "_", f"{selected_group}_{retailer_key}")
                with pc1: planned_input = st.number_input("Expected total volume", min_value=max(1, loaded), max_value=10000000, value=max(1, loaded, default_target), step=50, key=f"plan_volume_{plan_widget_key}")
                with pc2: collection_due_input = st.date_input("Estimated collection completion", value=default_due, key=f"collection_due_{plan_widget_key}")
                with pc3: ingestion_rate_input = st.number_input("Daily system-ingestion capacity", min_value=1, max_value=100000, value=max(1, default_daily), step=25, key=f"ingestion_rate_{plan_widget_key}")
                save_plan = st.form_submit_button("Save operation plan", type="primary")
            if save_plan:
                write("""INSERT INTO intake_targets(product_group,retailer_key,planned_volume,collection_due_date,ingestion_capacity_daily,updated_at)
                    VALUES (?,?,?,?,?,?) ON CONFLICT(product_group,retailer_key) DO UPDATE SET planned_volume=excluded.planned_volume,
                    collection_due_date=excluded.collection_due_date,ingestion_capacity_daily=excluded.ingestion_capacity_daily,updated_at=excluded.updated_at""",
                    (selected_group, retailer_key, int(planned_input), collection_due_input.isoformat(), int(ingestion_rate_input), now_utc()))
                st.success("Operation plan saved."); st.rerun()
        estimated_system_days = capacity_days(planned_remaining + pending_intake, default_daily)
        estimated_system_date = add_business_days(default_due, estimated_system_days or 0)
        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**Estimated Collection Completion**")
            st.markdown(f"### {default_due.strftime('%d %b %Y') if saved_plan else 'Not planned'}")
            st.caption("Editable Operations planning date.")
        with t2:
            st.markdown("**Estimated System Ingestion Completion**")
            st.markdown(f"### {estimated_system_date.strftime('%d %b %Y') if saved_plan else 'Not available'}")
            st.caption(f"Calculated using {default_daily:,} records/day and the remaining intake volume." if saved_plan else "Save an operation plan to calculate this date.")
        st.divider()
        today_key = local_business_date().isoformat()
        staff_rows = read_df("SELECT * FROM staff_capacity WHERE work_date=? AND product_group=? ORDER BY staff_name", (today_key, selected_group))
        st.markdown("#### Retailer workload")
        retailer_rows = []
        for retailer_name in sorted(x for x in filtered.retailer.dropna().astype(str).unique().tolist() if x) if not filtered.empty else []:
            sub = filtered[filtered.retailer == retailer_name]
            retailer_rows.append((retailer_name, len(sub), int((sub.translation_status != "Verified").sum())))
        if not filtered.empty:
            st.caption(f"Showing {len(filtered):,} incoming observations for {selected_group} across {len(use_retailers)} selected retailer(s).")
        elif not saved_plan:
            st.info(f"No incoming records are available for {selected_group} yet. Use CSV / Excel Import or Live Crawl to start this Product Group.")
        if retailer_rows:
            cols = st.columns(min(3, len(retailer_rows)))
            for i, (retailer_name, count, needs_review) in enumerate(retailer_rows):
                with cols[i % len(cols)]:
                    with st.container(border=True):
                        st.markdown(f"**{retailer_name}**")
                        st.metric("Loaded observations", count)
                        if needs_review > 0:
                            st.caption(f"{needs_review} not yet translation-verified")
                        assigned_names = []
                        for _, assigned_profile in staff_rows.iterrows():
                            try: assigned_platforms = json.loads(assigned_profile.retailers_json or "[]")
                            except Exception: assigned_platforms = []
                            if not assigned_platforms or retailer_name in assigned_platforms:
                                assigned_names.append(str(assigned_profile.staff_name))
                        st.caption("Assigned: " + (", ".join(assigned_names) if assigned_names else "Not assigned"))
        else:
            st.caption("No retailer observations are available for the selected filters yet.")
        st.divider()
        st.markdown("#### Team Capacity & Workload Planning")
        st.caption("Staff can enter their own expected daily output. Team capacity and review completion estimates update from the saved profiles.")
        staff_names = staff_rows.staff_name.tolist() if not staff_rows.empty else []
        profile_choice = st.selectbox("Staff profile", ["＋ Add staff profile"] + staff_names, key="capacity_profile_choice")
        with st.form("staff_capacity_form"):
            if profile_choice == "＋ Add staff profile":
                staff_name = st.text_input("Staff name", placeholder="e.g. Staff A")
                default_assigned = selected_retailers
                default_hours, default_match, default_translation = 8.0, 25, 15
            else:
                existing_profile = staff_rows[staff_rows.staff_name == profile_choice].iloc[0].to_dict()
                staff_name = profile_choice
                try: default_assigned = json.loads(existing_profile.get("retailers_json") or "[]")
                except Exception: default_assigned = []
                default_hours = float(existing_profile.get("work_hours", 8))
                default_match = int(existing_profile.get("matching_capacity", 0))
                default_translation = int(existing_profile.get("translation_capacity", 0))
            assigned = st.multiselect("Retailers assigned", retailer_options, default=[x for x in default_assigned if x in retailer_options], key=f"capacity_assigned_retailers_{re.sub(r'[^A-Za-z0-9_]+', '_', profile_choice)}")
            sc1, sc2, sc3 = st.columns(3)
            with sc1: hours = st.number_input("Working hours today", min_value=0.5, max_value=16.0, value=default_hours, step=0.5, key=f"capacity_hours_{re.sub(r'[^A-Za-z0-9_]+', '_', profile_choice)}")
            with sc2: match_capacity = st.number_input("Matching cases / day", min_value=0, max_value=1000, value=default_match, step=5, key=f"capacity_matching_{re.sub(r'[^A-Za-z0-9_]+', '_', profile_choice)}")
            with sc3: translation_capacity = st.number_input("Translation review items / day", min_value=0, max_value=1000, value=default_translation, step=5, key=f"capacity_translation_{re.sub(r'[^A-Za-z0-9_]+', '_', profile_choice)}")
            save_capacity = st.form_submit_button("Save staff capacity", type="primary")
        if save_capacity:
            if not str(staff_name).strip():
                st.error("Enter a staff name before saving the profile.")
            else:
                write("""INSERT INTO staff_capacity(staff_name,work_date,product_group,retailers_json,work_hours,matching_capacity,translation_capacity,updated_at)
                    VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(staff_name,work_date,product_group) DO UPDATE SET retailers_json=excluded.retailers_json,
                    work_hours=excluded.work_hours,matching_capacity=excluded.matching_capacity,translation_capacity=excluded.translation_capacity,updated_at=excluded.updated_at""",
                    (staff_name.strip(), today_key, selected_group, json.dumps(assigned, ensure_ascii=False), float(hours), int(match_capacity), int(translation_capacity), now_utc()))
                st.success(f"Capacity saved for {staff_name.strip()}."); st.rerun()
        staff_rows = read_df("SELECT * FROM staff_capacity WHERE work_date=? AND product_group=? ORDER BY staff_name", (today_key, selected_group))
        matching_team_capacity, translation_team_capacity = 0, 0
        for _, profile in staff_rows.iterrows():
            try: profile_retailers = json.loads(profile.retailers_json or "[]")
            except Exception: profile_retailers = []
            if not profile_retailers:
                allocation_ratio = 1.0
            else:
                overlap_count = len(set(profile_retailers).intersection(set(use_retailers)))
                allocation_ratio = overlap_count / max(1, len(set(profile_retailers)))
            if allocation_ratio > 0:
                matching_team_capacity += int(round(int(profile.matching_capacity) * allocation_ratio))
                translation_team_capacity += int(round(int(profile.translation_capacity) * allocation_ratio))
        latest = latest_events()
        resolved_ids = read_df("SELECT record_id FROM reviews WHERE decision IN ('LINK_EXISTING','SEND_TO_CREATION')")
        resolved_set = set(resolved_ids.record_id.tolist()) if not resolved_ids.empty else set()
        scoped_record_ids = set(filtered.record_id.tolist()) if not filtered.empty else set()
        pending_matching = 0
        if not latest.empty:
            pending_matching = sum(1 for _, ev in latest.iterrows()
                if ev.decision in {"HUMAN_REVIEW","PRODUCT_CREATION_CANDIDATE","HOLD"}
                and ev.record_id not in resolved_set and ev.record_id in scoped_record_ids)
        pending_translation_rows = read_df("""SELECT tr.review_id, rr.retailer FROM translation_reviews tr
            JOIN raw_records rr ON rr.record_id=tr.record_id
            WHERE tr.status='Pending' AND COALESCE(rr.product_group,'Dental Care')=?""", (selected_group,))
        pending_translation = int(pending_translation_rows.retailer.fillna("Not specified").isin(use_retailers).sum()) if not pending_translation_rows.empty else 0
        matching_days = capacity_days(pending_matching, matching_team_capacity)
        translation_days = capacity_days(pending_translation, translation_team_capacity)
        capacity_cards = []
        if matching_team_capacity > 0: capacity_cards.append(("Matching", matching_team_capacity, pending_matching, matching_days))
        if translation_team_capacity > 0: capacity_cards.append(("Translation", translation_team_capacity, pending_translation, translation_days))
        if capacity_cards:
            capacity_cols = st.columns(len(capacity_cards))
            for col, (label, daily_capacity, workload, days_needed) in zip(capacity_cols, capacity_cards):
                with col:
                    st.metric(f"Team {label} Capacity", f"{daily_capacity:,} / day")
                    if workload > 0:
                        col.caption(f"{workload:,} pending · " + (f"about {days_needed} working days" if days_needed is not None else "capacity not entered"))
                    else:
                        col.caption("No pending workload in this filter.")
        else:
            st.info("No staff capacity has been entered for this Product Group and date. Add staff profiles above to calculate team workload estimates.")
        st.caption("Capacity profiles are editable planning inputs for this prototype. They are not secure staff logins or attendance records.")
    elif subview == "CSV / Excel Import":
        st.caption("Manual offline import is retained. Rows are staged in batches and then enter the Translation and Matching pipeline.")
        template_rows = [
            {"retailer":"Taobao","product_group":"Dental Care","product_name":"飞利浦 Sonicare 充电式声波震动牙刷","brand":"飞利浦","model_number":"HX6511/50","colour":"白色","technology":"声波震动","rechargeable":"充电式","battery_type":"锂离子电池","cleaning_modes":"日常清洁;敏感模式","charging_interface":"USB-C","source_url":"https://example.com/source/HX6511-50"},
            {"retailer":"Lazada","product_group":"Dental Care","product_name":"松下电动牙刷 EW-DC31 黑色","brand":"松下","model_number":"EW-DC31","colour":"黑色","technology":"声波震动","rechargeable":"充电式","battery_type":"锂电池","cleaning_modes":"日常清洁","charging_interface":"Type-C","source_url":"https://example.com/source/EW-DC31"},
        ]
        st.download_button("Download CSV template", data=pd.DataFrame(template_rows).to_csv(index=False).encode("utf-8-sig"), file_name="product_data_ingestion_template.csv", mime="text/csv")
        uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx"], key="ingestion_file_upload")
        c1, c2 = st.columns(2)
        with c1:
            fallback_retailer = st.selectbox("Default retailer", ["Not specified", "Taobao", "Tmall", "Lazada", "JD.com", "Pinduoduo", "Suning", "Other retailer"], key="ingestion_default_retailer")
            custom_fallback = st.text_input("Custom retailer name", disabled=fallback_retailer != "Other retailer", key="ingestion_custom_retailer")
        with c2:
            import_product_group = st.selectbox("Product Group", ["Dental Care", "Beauty & Personal Care", "Home Appliances", "Consumer Electronics"], key="ingestion_product_group")
            import_product_type = st.selectbox("Product Type", ["Electric Toothbrush", "Water Flosser", "Toothpaste", "Replacement Brush Head", "Accessory", "Promotional Gift", "Other"], key="ingestion_product_type")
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
                st.metric("Rows detected", len(nonempty_df))
                st.caption("Columns detected: " + " · ".join(str(x) for x in preview_df.columns.tolist()[:12]))
                if len(nonempty_df) > 1000: st.error("This prototype accepts up to 1,000 rows per batch.")
                elif len(nonempty_df) == 0: st.warning("The uploaded file has no non-empty data rows.")
                elif st.button("Create & Process Batch", type="primary", key="create_ingestion_batch"):
                    default_retailer = custom_fallback.strip() if fallback_retailer == "Other retailer" else ("" if fallback_retailer == "Not specified" else fallback_retailer)
                    payloads = [canonicalize_import_row(row, default_retailer, import_product_type, import_product_group) for row in nonempty_df.to_dict(orient="records")]
                    batch_id = create_ingestion_batch(source_type, uploaded_file.name, default_retailer, payloads)
                    result = process_ingestion_batch(batch_id)
                    st.success(f"{result['imported']} imported · {result['duplicates']} duplicates skipped · {result['failed']} failed.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Could not read this file: {exc}")
        batches = read_df("SELECT * FROM ingestion_batches ORDER BY created_at DESC LIMIT 8")
        if not batches.empty:
            st.markdown("#### Recent import batches")
            for _, batch in batches.iterrows():
                with st.container(border=True):
                    st.markdown(f"**{batch.source_file or 'Imported batch'}**")
                    st.caption(f"{batch.created_at} · {batch.status}")
                    metrics([item for item in [("Total", int(batch.total_records)), ("Imported", int(batch.imported_records)), ("Duplicates", int(batch.duplicate_records)), ("Failed", int(batch.failed_records))] if int(item[1]) > 0])
                    if int(batch.failed_records) > 0 and st.button("Retry failed rows", key=f"retry_{batch.batch_id}"):
                        result = process_ingestion_batch(batch.batch_id, retry_failed=True)
                        st.success(f"Retry finished: {result['imported']} imported; {result['failed']} still failed."); st.rerun()
    elif subview == "Live Crawl":
        st.caption("Capture one permitted public product page. The crawler does not bypass login, CAPTCHA, anti-bot controls or rate limits.")
        with st.form("live_crawl"):
            retailer_col, custom_col = st.columns(2)
            with retailer_col: retailer = st.selectbox("Retailer", ["Taobao", "Tmall", "Lazada", "JD.com", "Pinduoduo", "Suning", "Other retailer"])
            with custom_col: custom_retailer = st.text_input("Retailer name", disabled=retailer != "Other retailer")
            url = st.text_input("Product detail URL", placeholder="https://...")
            product_group = st.selectbox("Product Group", ["Dental Care", "Beauty & Personal Care", "Home Appliances", "Consumer Electronics"])
            ptype = st.selectbox("Product Type", ["Electric Toothbrush", "Water Flosser", "Toothpaste", "Replacement Brush Head", "Accessory", "Other"])
            allowed = st.checkbox("I reviewed the website's terms and have permission to collect this page.")
            run = st.form_submit_button("Crawl and save", type="primary")
        if run:
            try:
                retailer_name = custom_retailer.strip() if retailer == "Other retailer" else retailer
                result = live_crawl(url.strip(), retailer_name, allowed, ptype)
                rid = save_raw(result, product_group=product_group)
                result["record_id"] = rid
                result["images_downloaded"] = download_page_images(rid, result["image_urls"])
                st.success(f"Captured and saved the source observation."); st.rerun()
            except Exception as exc: st.error(f"Crawl stopped: {exc}")
    else:
        if raw.empty:
            st.info("No incoming observations yet. Upload a CSV / Excel file or use Live Crawl.")
        else:
            retailer_options = sorted(x for x in raw.retailer.dropna().astype(str).unique().tolist() if x)
            rfilter = st.multiselect("Retailer", retailer_options, default=retailer_options, key="incoming_retailer_filter")
            gfilter = st.selectbox("Product Group", sorted(raw.product_group.dropna().unique().tolist()), key="incoming_group_filter")
            scoped = raw[raw.product_group.eq(gfilter) & raw.retailer.isin(rfilter)]
            st.caption(f"{len(scoped):,} source observations available for inspection and traceability.")
            if not scoped.empty:
                options = scoped.record_id.tolist()
                selected = st.selectbox("Incoming source observation", options, format_func=lambda rid: f"{scoped.loc[scoped.record_id==rid, 'original_product_name'].iloc[0]} · {scoped.loc[scoped.record_id==rid, 'retailer'].iloc[0]}", key="incoming_record_inspect")
                item = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selected,)))
                with st.container(border=True):
                    st.markdown(f"**{item.get('original_product_name') or 'Product name unavailable'}**")
                    st.caption(f"{item.get('retailer')} · {item.get('product_group','Dental Care')} · Captured {item.get('captured_at','')}")
                    c1,c2,c3 = st.columns(3)
                    c1.metric("Brand", item.get("original_brand") or "Not captured")
                    c2.metric("Model Number", item.get("original_model_number") or "Not captured")
                    c3.metric("Colour", item.get("original_colour") or "Not captured")
                    with st.expander("Source details"):
                        st.write("Product features", {label:item.get("original_"+key) for key,label in FEATURE_FIELDS})
                        if item.get("source_url"): st.link_button("Open retailer source", item["source_url"])
                        st.caption("This view inspects an observation already captured or imported; it does not start a crawl.")

# ================================= TRANSLATION ================================
elif page == "Translation":
    hero("PHASE 2", "Translation", "Use approved Dictionary mappings first. Only unknown or conflicting terms require human review.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    translation_groups = sorted(x for x in raw.product_group.dropna().astype(str).unique().tolist() if x) if not raw.empty else ["Dental Care"]
    translation_group_options = ["All Product Groups"] + list(dict.fromkeys(translation_groups + ["Dental Care", "Beauty & Personal Care", "Home Appliances", "Consumer Electronics"]))
    selected_translation_group = st.selectbox("Product Group", translation_group_options, index=translation_group_options.index("Dental Care") if "Dental Care" in translation_group_options else 0, key="translation_product_group_filter")
    if selected_translation_group != "All Product Groups":
        raw = raw[raw.product_group.fillna("Dental Care").eq(selected_translation_group)].copy()
    pending = read_df("SELECT * FROM translation_reviews WHERE status='Pending' ORDER BY created_at")
    if not raw.empty:
        pending = pending[pending.record_id.isin(set(raw.record_id.tolist()))].copy()
    else:
        pending = pending.iloc[0:0].copy()
    verified_n = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    review_records = int(raw.translation_status.eq("Pending Human Review").sum()) if not raw.empty else 0
    subview = persistent_segmented_control("TRANSLATION", ["Translation Overview", "Human Translation Review"], default="Translation Overview", key="translation_view")
    if subview == "Translation Overview":
        metrics([item for item in [("Incoming Records",len(raw)),("Verified",verified_n),("Records On Hold",review_records),("Pending Dictionary Items",len(pending))] if int(item[1]) > 0])
        st.caption("Dictionary lookup runs automatically when new records arrive and whenever an approved mapping changes. Only unmapped or uncertain terms are sent to Human Translation Review.")
        issue_groups = {}
        if not pending.empty:
            for field_key, group in pending.groupby("field_key"):
                issue_groups[field_key] = len(group)
        issue_labels = {"brand":"Unknown Brand","colour":"Unknown Colour","technology":"Unknown Technology","rechargeable":"Unknown Rechargeable Value","battery_type":"Unknown Battery Type","cleaning_modes":"Unknown Cleaning Mode","charging_interface":"Unknown Charging Interface","movement_rate":"Unknown Movement Rate"}
        st.markdown("#### Work requiring attention")
        shown = False
        cols = st.columns(3)
        visible_issue_index = 0
        for field_key, count in issue_groups.items():
            if count <= 0: continue
            shown = True
            with cols[visible_issue_index % 3]:
                st.markdown(f'<div class="issue-card"><div class="operation-card-title">{html_lib.escape(issue_labels.get(field_key, FIELD_LABELS.get(field_key, field_key)))}</div><div class="operation-card-value">{count}</div><div class="operation-card-note">Dictionary items need review</div></div>', unsafe_allow_html=True)
            visible_issue_index += 1
        if not shown: st.success("No Dictionary issues are currently waiting for review.")
        with st.expander("Dictionary Reference · all approved terms", expanded=False):
            brand_dict = read_df("SELECT source_term,standard_value FROM term_dictionary WHERE field_key='brand' AND status='Approved' ORDER BY standard_value,source_term")
            st.markdown("**Brand aliases → approved standard**")
            if brand_dict.empty: st.caption("No approved Brand mappings yet.")
            else:
                for standard, group in brand_dict.groupby("standard_value", dropna=False):
                    aliases = " · ".join(str(v) for v in group.source_term.tolist())
                    st.markdown(f'<div class="reference-row"><span class="reference-key">{html_lib.escape(str(standard))}</span><span class="reference-aliases">{html_lib.escape(aliases)}</span></div>', unsafe_allow_html=True)
            st.markdown("**Feature aliases → approved standard**")
            render_dictionary_reference()
        st.caption("Product Name is preserved as descriptive source text; Model Number is copied unchanged and is never translated.")
    else:
        if pending.empty:
            st.success("No translation review items are waiting. New approved mappings will be applied automatically.")
        else:
            translation_queue_ids = pending.review_id.tolist()
            translation_index = int(st.session_state.get("translation_queue_index", 0)) % len(translation_queue_ids)
            prev_col, position_col, next_col = st.columns([1,3,1])
            with prev_col:
                if st.button("← Previous", disabled=len(translation_queue_ids) <= 1, key="translation_prev"):
                    st.session_state["translation_queue_index"] = (translation_index - 1) % len(translation_queue_ids); st.rerun()
            with position_col: st.caption(f"Task {translation_index + 1} of {len(translation_queue_ids)} · Oldest pending first")
            with next_col:
                if st.button("Next →", disabled=len(translation_queue_ids) <= 1, key="translation_next"):
                    st.session_state["translation_queue_index"] = (translation_index + 1) % len(translation_queue_ids); st.rerun()
            selected_review = translation_queue_ids[translation_index]
            item = one("SELECT * FROM translation_reviews WHERE review_id=?", (selected_review,))
            record = one("SELECT * FROM raw_records WHERE record_id=?", (item["record_id"],)) if item else None
            with st.container(border=True):
                st.caption(f"{len(pending)} items waiting · {review_records} affected records")
                st.markdown(f"### {FIELD_LABELS.get(item['field_key'],item['field_key'])}")
                st.markdown(f"**Original value:** {item['source_term']}")
                st.error(item.get("reason") or "No approved exact Dictionary mapping exists.")
                if record:
                    st.markdown(f"**Affected product:** {record.get('original_product_name') or 'Product name unavailable'}")
                    d1,d2,d3 = st.columns(3)
                    d1.metric("Brand", record.get("original_brand") or "—")
                    d2.metric("Model Number", record.get("original_model_number") or "—")
                    d3.metric("Retailer", record.get("retailer") or "—")
                    if record.get("source_url"): st.link_button("Open source context", record["source_url"])
                with st.expander("Approved Dictionary references · all terms", expanded=True):
                    render_dictionary_reference(item["field_key"])
                with st.form("approve_dictionary_mapping"):
                    standard_value = st.text_input("Approved English standard value", value=item.get("proposed_value", ""), placeholder="Enter the verified standard value")
                    reviewer_name = st.text_input("Reviewer", value="Operations Staff")
                    reviewer_notes = st.text_area("Why is this mapping correct?", placeholder="Record the source evidence or reference used.")
                    approve = st.form_submit_button("Approve & Add to Dictionary", type="primary")
                if approve:
                    ok, msg = approve_translation_mapping(selected_review, standard_value, reviewer_notes, reviewer_name)
                    if ok:
                        st.success(msg)
                        st.session_state["translation_queue_index"] = 0
                        st.rerun()
                    else:
                        st.error(msg)

# ================================= MDM & MATCHING =============================
elif page == "MDM & Matching":
    subview = persistent_segmented_control("MDM & MATCHING", ["MDM Catalogue", "Matching Overview", "Human Matching Review"], default="MDM Catalogue", key="matching_view")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%' ORDER BY brand,model_number,colour")
    matching_groups = sorted(set((raw.product_group.fillna("Dental Care").astype(str).tolist() if not raw.empty else []) + (masters.product_group.fillna("Dental Care").astype(str).tolist() if not masters.empty else [])))
    matching_group_options = ["All Product Groups"] + list(dict.fromkeys(matching_groups + ["Dental Care", "Beauty & Personal Care", "Home Appliances", "Consumer Electronics"]))
    selected_matching_group = st.selectbox("Product Group", matching_group_options, index=matching_group_options.index("Dental Care") if "Dental Care" in matching_group_options else 0, key="matching_product_group_filter")
    if selected_matching_group != "All Product Groups":
        raw = raw[raw.product_group.fillna("Dental Care").eq(selected_matching_group)].copy()
        masters = masters[masters.product_group.fillna("Dental Care").eq(selected_matching_group)].copy()
    scoped_record_ids = set(raw.record_id.tolist()) if not raw.empty else set()
    events = latest_events()
    if not events.empty:
        events = events[events.record_id.isin(scoped_record_ids)].copy()
    active_masters = masters[masters.status.isin(["Approved","Ready for Use","Ready for Use with Warnings"])] if not masters.empty else masters
    auto_n = int(events.decision.eq("AUTO_MATCH").sum()) if not events.empty else 0
    human_n = int(events.decision.eq("HUMAN_REVIEW").sum()) if not events.empty else 0
    creation_n = int(events.decision.isin(["PRODUCT_CREATION_CANDIDATE","SEND_TO_CREATION"]).sum()) if not events.empty else 0
    verified_n = int(raw.translation_status.eq("Verified").sum()) if not raw.empty else 0
    if subview == "MDM Catalogue":
        hero("MASTER DATA", "MDM Catalogue", "The approved Master Product reference used by the Matching process.")
        metrics([item for item in [("MDM Records",len(masters)),("Brands",masters.brand.nunique() if not masters.empty else 0),("Available Candidates",len(active_masters)),("Pending Approval",int((masters.status=="Pending Approval").sum()) if not masters.empty else 0)] if int(item[1]) > 0])
        if not masters.empty:
            f1,f2 = st.columns([1.4,1])
            with f1: search = st.text_input("Search Product / Brand / Model", key="mdm_search")
            with f2: brand_filter = st.multiselect("Brand", sorted(masters.brand.dropna().unique().tolist()), key="mdm_brand_filter")
            filtered = masters.copy()
            if search:
                filtered = filtered[filtered[["product_name","brand","model_number","colour","mdm_id"]].astype(str).apply(lambda col: col.str.contains(re.escape(search),case=False,na=False)).any(axis=1)]
            if brand_filter: filtered = filtered[filtered.brand.isin(brand_filter)]
            if not filtered.empty:
                selected_mdm = st.selectbox("Master Product", filtered.mdm_id.tolist(), format_func=lambda mid:f"{filtered.loc[filtered.mdm_id==mid,'product_name'].iloc[0]} · {mid}", key="mdm_product_card")
                item = one("SELECT * FROM masters WHERE mdm_id=?", (selected_mdm,))
                with st.container(border=True):
                    st.markdown(f"### {item.get('product_name')}")
                    st.caption(f"{item.get('product_group','Dental Care')} · {item.get('product_type')} · {item.get('status')}")
                    c1,c2,c3 = st.columns(3)
                    c1.metric("Brand",item.get("brand") or "—")
                    c2.metric("Model Number",item.get("model_number") or "—")
                    c3.metric("Colour",item.get("colour") or "—")
                    with st.expander("Master attributes and provenance"):
                        st.json(item)
            else: st.info("No Master Product matches this search.")
        else: st.info("The MDM Catalogue is empty. Approved products will appear here.")
    elif subview == "Matching Overview":
        hero("PHASE 3", "Matching Overview", "Compare Translation-Verified observations with the approved MDM Catalogue.")
        metrics([item for item in [("Ready for Matching",verified_n),("Auto Matched",auto_n),("Human Review",human_n), ("Creation Candidates",creation_n)] if int(item[1]) > 0])
        method = st.segmented_control("Matching method", ["ML-based Matching", "LLM-based Matching"], default="ML-based Matching", key="matching_method_choice")
        if method == "ML-based Matching":
            st.info("Planned model: Logistic Regression using reviewed Same / Different product pairs. Current active engine: strict Python baseline.")
        else:
            st.info("Planned model: connected LLM with MDM candidate context and constrained output. Current active engine: strict Python baseline.")
        st.caption("Auto Match requires an exact Brand + Model Number + Colour match to one unique MDM record. Missing or conflicting identity fields go to Human Review.")
        if st.button("Run Matching", type="primary"):
            standardize_all_pending()
            new_matches = run_auto_matching(product_group=selected_matching_group)
            qc_summary = run_qc_validation()
            st.success(f"Matching rechecked {verified_n} verified records in {selected_matching_group}, created {len(new_matches)} new outcomes and refreshed QC.")
            st.rerun()
        with st.expander("Strict Python validation rules"):
            st.markdown("- Brand must match exactly.\n- Model Number must match exactly, including every suffix and separator.\n- Colour must match exactly.\n- Exactly one MDM candidate must satisfy all three fields.\n- Optional feature gaps do not independently block identity matching.")
    else:
        hero("PHASE 3", "Human Matching Review", "Resolve exceptions, save the decision, and send the next action to its Operations pool.")
        queue_events = events[events.decision.isin(["HUMAN_REVIEW","PRODUCT_CREATION_CANDIDATE","HOLD"])].copy() if not events.empty else pd.DataFrame()
        decided = read_df("SELECT record_id,decision FROM reviews WHERE decision IN ('LINK_EXISTING','SEND_TO_CREATION')")
        resolved = set(decided.record_id.tolist()) if not decided.empty else set()
        if not queue_events.empty:
            queue_events = queue_events[~queue_events.record_id.isin(resolved)]
        queue_ids = queue_events.record_id.tolist() if not queue_events.empty else []
        pool = read_df("SELECT * FROM decision_pool ORDER BY updated_at DESC LIMIT 20")
        pending_creation_count = int((pool.status == "Pending Product Creation").sum()) if not pool.empty else 0
        sent_qc_count = int((pool.status == "Sent to QC").sum()) if not pool.empty else 0
        waiting_evidence_count = int((pool.status == "Waiting for Additional Evidence").sum()) if not pool.empty else 0
        status_metrics = [("Cases to Review", len(queue_ids)), ("Product Creation Pool", pending_creation_count), ("Sent to QC", sent_qc_count)]
        metrics([x for x in status_metrics if int(x[1]) > 0])
        if not queue_ids:
            st.success("No matching cases are waiting for a decision.")
        else:
            queue_index = int(st.session_state.get("matching_queue_index", 0)) % len(queue_ids)
            nav_prev, nav_label, nav_next = st.columns([1,3,1])
            with nav_prev:
                if st.button("← Previous", disabled=len(queue_ids)<=1, key="matching_prev_case"):
                    st.session_state["matching_queue_index"] = (queue_index - 1) % len(queue_ids); st.rerun()
            with nav_label:
                st.caption(f"Case {queue_index+1} of {len(queue_ids)} · oldest pending first")
            with nav_next:
                if st.button("Next →", disabled=len(queue_ids)<=1, key="matching_next_case"):
                    st.session_state["matching_queue_index"] = (queue_index + 1) % len(queue_ids); st.rerun()
            selected_rid = queue_ids[queue_index]
            incoming = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selected_rid,)))
            group_masters = active_masters[active_masters.product_group.fillna("Dental Care").eq(str(incoming.get("product_group") or "Dental Care"))].copy() if not active_masters.empty else active_masters
            latest_event = one("SELECT * FROM match_events WHERE record_id=? ORDER BY created_at DESC LIMIT 1", (selected_rid,))
            evidence = json.loads(latest_event.get("evidence") or "{}") if latest_event else {}
            review_reason = evidence.get("reason") or "The strict identity check could not confirm one unique MDM match."
            with st.container(border=True):
                st.markdown(f"### {incoming.get('original_product_name') or incoming.get('product_name') or 'Product name unavailable'}")
                st.caption(f"{incoming.get('retailer')} · {incoming.get('product_group','Dental Care')} · {incoming.get('record_id')}")
                c1,c2,c3 = st.columns(3)
                c1.metric("Brand", incoming.get("brand") or "Missing")
                c2.metric("Model Number", incoming.get("model_number") or "Missing")
                c3.metric("Colour", incoming.get("colour") or "Missing")
                st.info(f"**System review trigger:** {review_reason}")
                with st.expander("Original vs standardized source view", expanded=False):
                    left,right = st.columns(2)
                    with left:
                        st.markdown("**Original source**")
                        st.write({"Brand":incoming.get("original_brand"),"Model Number":incoming.get("original_model_number"),"Colour":incoming.get("original_colour")})
                    with right:
                        st.markdown("**Standardized values**")
                        st.write({"Brand":incoming.get("brand"),"Model Number":incoming.get("model_number"),"Colour":incoming.get("colour")})
                st.markdown("#### MDM candidate & human decision")
                candidates = evidence.get("candidates", [])
                candidate_ids = [x.get("MDM ID") for x in candidates if x.get("MDM ID")]
                available_ids = candidate_ids if candidate_ids else (group_masters.mdm_id.tolist() if not group_masters.empty else [])
                if candidates:
                    for cand in candidates[:6]:
                        checks = f"Brand {cand.get('Brand Check')} · Model {cand.get('Model Check')} · Colour {cand.get('Colour Check')}"
                        st.markdown(f'<div class="pool-card"><strong>{html_lib.escape(str(cand.get("Product Name","MDM candidate")))}</strong><div class="small-muted">{html_lib.escape(str(cand.get("MDM ID","")))} · {html_lib.escape(checks)}</div></div>', unsafe_allow_html=True)
                else:
                    st.caption("No potential candidate was returned. Confirm the MDM search scope and source evidence before routing a new-product request.")

                draft = load_json_draft("matching_review_drafts", selected_rid)
                prefix = "human_match_" + re.sub(r"[^A-Za-z0-9_]+", "_", selected_rid)
                action_key, mdm_key, comment_key = prefix+"_action", prefix+"_mdm", prefix+"_comment"
                action_options = ["Link to an existing MDM product", "Confirm no existing product — send to Product Creation", "Hold / request more evidence"]
                if action_key not in st.session_state:
                    st.session_state[action_key] = draft.get("action", action_options[2])
                if st.session_state.get(action_key) not in action_options:
                    st.session_state[action_key] = action_options[2]
                if mdm_key not in st.session_state:
                    st.session_state[mdm_key] = draft.get("chosen_mdm", "") if draft.get("chosen_mdm", "") in available_ids else ""
                if comment_key not in st.session_state:
                    st.session_state[comment_key] = draft.get("reviewer_comment", "")
                if st.session_state.get(mdm_key) not in [""] + available_ids:
                    st.session_state[mdm_key] = ""
                st.markdown("**Decision**")
                st.radio("Human decision", action_options, key=action_key, label_visibility="collapsed",
                         on_change=save_matching_draft_from_widgets, args=(selected_rid, prefix))
                decision_value = st.session_state[action_key]
                chosen_mdm = st.selectbox("MDM candidate", [""] + list(dict.fromkeys(available_ids)), key=mdm_key,
                                          disabled=decision_value != action_options[0],
                                          format_func=lambda x: "Select MDM product" if not x else next((str(m.get("product_name"))+" · "+x for m in group_masters.to_dict("records") if m.get("mdm_id")==x), x),
                                          on_change=save_matching_draft_from_widgets, args=(selected_rid, prefix))
                reviewer_comment = st.text_area("Reviewer comment / evidence", key=comment_key,
                                                placeholder="Add source evidence, verification comments or why this decision is appropriate.",
                                                on_change=save_matching_draft_from_widgets, args=(selected_rid, prefix))
                draft_status = one("SELECT updated_at FROM matching_review_drafts WHERE record_id=?", (selected_rid,))
                if draft_status:
                    st.markdown(f'<span class="draft-status">Draft saved automatically · {html_lib.escape(str(draft_status["updated_at"]))}</span>', unsafe_allow_html=True)
                if st.button("Save decision to Operations Pool", type="primary", key=f"save_match_decision_{selected_rid}"):
                    decision = {action_options[0]:"LINK_EXISTING", action_options[1]:"SEND_TO_CREATION", action_options[2]:"HOLD"}[decision_value]
                    comment = str(reviewer_comment or "").strip()
                    if not comment:
                        st.error("Add a short reviewer comment or source evidence before saving.")
                    elif decision == "LINK_EXISTING" and not chosen_mdm:
                        st.error("Select an MDM product before linking.")
                    else:
                        issue_fields = []
                        for key,label in [("brand","Brand"),("model_number","Model Number"),("colour","Colour")]:
                            if not is_captured(incoming.get(key)):
                                issue_fields.append(label + " missing")
                        if not issue_fields and candidates:
                            chosen_candidate = next((x for x in candidates if x.get("MDM ID")==chosen_mdm), None)
                            if chosen_candidate:
                                for key,label in [("Brand Check","Brand"),("Model Check","Model Number"),("Colour Check","Colour")]:
                                    if chosen_candidate.get(key) != "Match": issue_fields.append(label + " conflict")
                        issue_field = "; ".join(issue_fields) or ("Candidate ambiguity" if len(candidate_ids)>1 else "Matching review")
                        if decision == "LINK_EXISTING":
                            chosen = one("SELECT * FROM masters WHERE mdm_id=?", (chosen_mdm,))
                            checks = {k:(bool(chosen) and is_captured(incoming.get(k)) and is_captured(chosen.get(k)) and norm(incoming.get(k))==norm(chosen.get(k))) for k in ("brand","model_number","colour")}
                            if not all(checks.values()):
                                failed_fields = [k.replace("_"," ").title() for k,v in checks.items() if not v]
                                st.error("Python validation failed: " + ", ".join(failed_fields) + " do not exactly match. The case remains in Human Review.")
                            else:
                                write("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)", ("REV-"+uuid.uuid4().hex[:10],selected_rid,decision,chosen_mdm,issue_field,review_reason,comment,now_utc()))
                                write("INSERT INTO match_events VALUES (?,?,?,?,?,?)", ("MATCH-"+uuid.uuid4().hex[:10],selected_rid,"HUMAN_MATCH",chosen_mdm,json.dumps({"reviewed_by_human":True,"python_validation":"PASS","identity_checks":checks,"reviewer_notes":comment}, ensure_ascii=False),now_utc()))
                                pool_payload = {"reviewer_comment":comment,"review_reason":review_reason,"issue_field":issue_field,"reviewed_by":"Operations Staff"}
                                write("INSERT INTO decision_pool(record_id,decision,mdm_id,payload_json,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(record_id) DO UPDATE SET decision=excluded.decision,mdm_id=excluded.mdm_id,payload_json=excluded.payload_json,status=excluded.status,updated_at=excluded.updated_at",
                                      (selected_rid,decision,chosen_mdm,json.dumps(pool_payload,ensure_ascii=False),"Sent to QC",now_utc(),now_utc()))
                                write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)", ("FDB-"+uuid.uuid4().hex[:10],selected_rid,issue_field,review_reason,"Human reviewer linked to the exact MDM identity; Python validation passed.",f"Retain {selected_rid} as a reviewed example.",now_utc()))
                                run_qc_validation()
                                st.success("Decision saved to the Operations Pool and sent to QC.")
                                st.session_state["matching_queue_index"] = 0
                                st.rerun()
                        else:
                            write("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)", ("REV-"+uuid.uuid4().hex[:10],selected_rid,decision,"",issue_field,review_reason,comment,now_utc()))
                            event_decision = "SEND_TO_CREATION" if decision == "SEND_TO_CREATION" else "HOLD"
                            write("INSERT INTO match_events VALUES (?,?,?,?,?,?)", ("MATCH-"+uuid.uuid4().hex[:10],selected_rid,event_decision,"",json.dumps({"reviewed_by_human":True,"reviewer_notes":comment,"review_reason":review_reason,"python_validation":"N/A"},ensure_ascii=False),now_utc()))
                            pool_status = "Pending Product Creation" if decision == "SEND_TO_CREATION" else "Waiting for Additional Evidence"
                            pool_payload = {"reviewer_comment":comment,"review_reason":review_reason,"issue_field":issue_field,"reviewed_by":"Operations Staff"}
                            write("INSERT INTO decision_pool(record_id,decision,mdm_id,payload_json,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(record_id) DO UPDATE SET decision=excluded.decision,mdm_id=excluded.mdm_id,payload_json=excluded.payload_json,status=excluded.status,updated_at=excluded.updated_at",
                                  (selected_rid,decision,"",json.dumps(pool_payload,ensure_ascii=False),pool_status,now_utc(),now_utc()))
                            if decision == "SEND_TO_CREATION":
                                st.success("Saved to the Product Creation Pool. The next operator can open Product Creation and continue with the prefilled source details.")
                            else:
                                st.success("Saved to the evidence follow-up pool. The case remains available for further review.")
                            st.session_state["matching_queue_index"] = 0
                            st.rerun()

        # The pool is the hand-off area: decisions are durable and visible after leaving this page.
        st.markdown("#### Saved decision pool")
        saved_pool = read_df("SELECT * FROM decision_pool ORDER BY updated_at DESC LIMIT 12")
        if not saved_pool.empty:
            pool_status_counts = saved_pool.status.value_counts().to_dict()
            pool_cards = [(label, int(count)) for label,count in pool_status_counts.items() if int(count)>0]
            metrics(pool_cards)
            with st.expander("Recent hand-offs and decisions", expanded=False):
                for _, pool_item in saved_pool.iterrows():
                    src_item = one("SELECT original_product_name,retailer,product_group FROM raw_records WHERE record_id=?", (pool_item.record_id,)) or {}
                    try: pool_payload = json.loads(pool_item.payload_json or "{}")
                    except Exception: pool_payload = {}
                    st.markdown(f'<div class="pool-card"><strong>{html_lib.escape(str(src_item.get("original_product_name") or pool_item.record_id))}</strong><div class="small-muted">{html_lib.escape(str(src_item.get("retailer") or ""))} · {html_lib.escape(str(pool_item.status))} · {html_lib.escape(str(pool_item.updated_at))}</div><div class="small-muted">{html_lib.escape(str(pool_payload.get("reviewer_comment") or ""))}</div></div>', unsafe_allow_html=True)
        else:
            st.caption("Saved human decisions will appear here with their next-action status.")

elif page == "Product Creation":
    hero("PHASE 4", "Product Creation", "Continue human-confirmed new-product requests from the saved Matching decision pool.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    pending = masters[masters.status == "Pending Approval"] if not masters.empty else pd.DataFrame()
    approved = masters[masters.status.isin(["Approved", "Ready for Use", "Ready for Use with Warnings"])] if not masters.empty else pd.DataFrame()
    creation_queue = read_df("""SELECT dp.record_id,dp.status,dp.updated_at,dp.payload_json,
        rr.original_product_name,rr.retailer,rr.product_group,rr.product_name,rr.brand,rr.model_number,rr.colour,
        rr.source_url,rr.product_type,rr.technology,rr.rechargeable,rr.battery_type,rr.cleaning_modes,
        rr.charging_interface,rr.movement_rate
        FROM decision_pool dp JOIN raw_records rr ON rr.record_id=dp.record_id
        WHERE dp.status='Pending Product Creation' ORDER BY dp.updated_at""")
    metrics([item for item in [("Approved Products",len(approved)),("Pending MDM Approval",len(pending)),("Product Creation Pool",len(creation_queue))] if int(item[1])>0])
    if not creation_queue.empty:
        st.markdown("#### Requests ready for product creation")
        for _, qrow in creation_queue.iterrows():
            try: qpayload=json.loads(qrow.payload_json or "{}")
            except Exception: qpayload={}
            st.markdown(f'<div class="pool-card"><strong>{html_lib.escape(str(qrow.original_product_name or qrow.record_id))}</strong><div class="small-muted">{html_lib.escape(str(qrow.retailer or ""))} · {html_lib.escape(str(qrow.product_group or "Dental Care"))} · {html_lib.escape(str(qrow.status))}</div><div class="small-muted">Matching comment: {html_lib.escape(str(qpayload.get("reviewer_comment") or "—"))}</div></div>',unsafe_allow_html=True)
    else:
        st.info("No human-confirmed requests are waiting for Product Creation. Confirm a new-product request in Human Matching Review to add it here.")

    choices = ["Manual entry"] + (creation_queue.record_id.tolist() if not creation_queue.empty else [])
    saved_selection = st.session_state.get("_saved_creation_queue_selection", choices[1] if len(choices)>1 else "Manual entry")
    if saved_selection not in choices: saved_selection = choices[1] if len(choices)>1 else "Manual entry"
    if "creation_queue_selection" not in st.session_state:
        st.session_state["creation_queue_selection"] = saved_selection
    selection = st.selectbox("Work on request", choices,
        format_func=lambda v: "Manual entry" if v=="Manual entry" else f"{creation_queue.loc[creation_queue.record_id==v,'original_product_name'].iloc[0]} · {v}",
        key="creation_queue_selection", on_change=remember_segmented_value, args=("creation_queue_selection",))
    src = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selection,))) if selection != "Manual entry" else None
    creation_record_key = selection if src else "MANUAL-ENTRY"
    creation_prefix = "creation_" + re.sub(r"[^A-Za-z0-9_]+", "_", creation_record_key)
    saved_creation = load_json_draft("product_creation_drafts", creation_record_key)
    latest_human_review = one("SELECT notes FROM reviews WHERE record_id=? AND decision='SEND_TO_CREATION' ORDER BY created_at DESC LIMIT 1", (selection,)) if src else None
    initial_notes = (latest_human_review or {}).get("notes", "")
    defaults = {
        "product_name": (src.get("product_name") or src.get("original_product_name") or "") if src else "",
        "brand": (src.get("brand") or "") if src else "",
        "model_number": (src.get("model_number") or src.get("original_model_number") or "") if src else "",
        "colour": (src.get("colour") or "") if src else "",
        "product_group": (src.get("product_group") or "Dental Care") if src else "Dental Care",
        "product_type": (src.get("product_type") or "Electric Toothbrush") if src else "Electric Toothbrush",
        "source_url": (src.get("source_url") or "") if src else "",
        "technology": (src.get("technology") or "Not Disclosed") if src else "Not Disclosed",
        "rechargeable": (src.get("rechargeable") or "Not Disclosed") if src else "Not Disclosed",
        "battery_type": (src.get("battery_type") or "Not Disclosed") if src else "Not Disclosed",
        "charging_interface": (src.get("charging_interface") or "Not Disclosed") if src else "Not Disclosed",
        "cleaning_modes": (src.get("cleaning_modes") or "") if src else "",
        "movement_rate": (src.get("movement_rate") or "Not Disclosed") if src else "Not Disclosed",
        "verification_notes": initial_notes,
    }
    for field_name, default_value in defaults.items():
        widget_key=creation_prefix+"_"+field_name
        if widget_key not in st.session_state:
            st.session_state[widget_key]=saved_creation.get(field_name,default_value)
    product_groups=["Dental Care","Beauty & Personal Care","Home Appliances","Consumer Electronics"]
    product_types=["Electric Toothbrush","Water Flosser","Toothpaste","Replacement Brush Head","Accessory","Promotional Gift","Other"]
    pfx_callback=lambda: save_creation_draft_from_widgets(creation_record_key,creation_prefix)
    st.markdown("#### MDM Master details")
    if src:
        st.caption("Values are prefilled from the Translation-Verified source. Matching comments are carried into Verification Notes.")
    f1,f2=st.columns(2)
    with f1:
        pname=st.text_input("Product Name *",key=creation_prefix+"_product_name",on_change=pfx_callback)
        brand=st.text_input("Brand *",key=creation_prefix+"_brand",on_change=pfx_callback)
        model=st.text_input("Model Number *",key=creation_prefix+"_model_number",on_change=pfx_callback)
        colour=st.text_input("Colour *",key=creation_prefix+"_colour",on_change=pfx_callback)
    with f2:
        saved_pg=st.session_state[creation_prefix+"_product_group"]
        if saved_pg not in product_groups:
            saved_pg="Dental Care"
            st.session_state[creation_prefix+"_product_group"]=saved_pg
        product_group=st.selectbox("Product Group",product_groups,key=creation_prefix+"_product_group",on_change=pfx_callback)
        saved_pt=st.session_state[creation_prefix+"_product_type"]
        if saved_pt not in product_types:
            saved_pt="Other"
            st.session_state[creation_prefix+"_product_type"]=saved_pt
        ptype=st.selectbox("Product Type",product_types,key=creation_prefix+"_product_type",on_change=pfx_callback)
        source_url=st.text_input("Primary Source URL *",key=creation_prefix+"_source_url",on_change=pfx_callback)
    st.markdown("**Product attributes**")
    a,b,c=st.columns(3)
    with a:
        tech_options=["Not Disclosed","Sonic","Oscillating-Rotating","Other"]
        saved_tech=st.session_state[creation_prefix+"_technology"]
        if saved_tech not in tech_options: tech_options.append(saved_tech)
        tech=st.selectbox("Brushing Technology",tech_options,key=creation_prefix+"_technology",on_change=pfx_callback)
        rechargeable_options=["Not Disclosed","Yes","No"]
        saved_rechargeable=st.session_state[creation_prefix+"_rechargeable"]
        if saved_rechargeable not in rechargeable_options: rechargeable_options.append(saved_rechargeable)
        rechargeable=st.selectbox("Rechargeable",rechargeable_options,key=creation_prefix+"_rechargeable",on_change=pfx_callback)
    with b:
        battery_options=["Not Disclosed","Lithium-ion","Other"]
        saved_battery=st.session_state[creation_prefix+"_battery_type"]
        if saved_battery not in battery_options: battery_options.append(saved_battery)
        battery=st.selectbox("Battery Type",battery_options,key=creation_prefix+"_battery_type",on_change=pfx_callback)
        charging_options=["Not Disclosed","USB-C","USB-A","Charging Base/Stand","Other"]
        saved_charging=st.session_state[creation_prefix+"_charging_interface"]
        if saved_charging not in charging_options: charging_options.append(saved_charging)
        charging=st.selectbox("Charging Interface",charging_options,key=creation_prefix+"_charging_interface",on_change=pfx_callback)
    with c:
        modes=st.text_input("Cleaning Modes",key=creation_prefix+"_cleaning_modes",on_change=pfx_callback,placeholder="Daily Clean; Sensitive")
        rate=st.text_input("Movement Rate",key=creation_prefix+"_movement_rate",on_change=pfx_callback)
    evidence=st.text_area("Verification notes / source evidence *",key=creation_prefix+"_verification_notes",on_change=pfx_callback,placeholder="Reviewer comments are carried here. Add any additional verification evidence.")
    draft_saved=one("SELECT updated_at FROM product_creation_drafts WHERE record_id=?",(creation_record_key,))
    if draft_saved:
        st.markdown(f'<span class="draft-status">Draft saved automatically · {html_lib.escape(str(draft_saved["updated_at"]))}</span>',unsafe_allow_html=True)
    if st.button("Create MDM draft",type="primary",key=f"create_mdm_draft_{creation_record_key}"):
        missing=[label for label,val in [("Product Name",pname),("Brand",brand),("Model Number",model),("Colour",colour),("Primary Source URL",source_url),("Verification notes",evidence)] if not str(val or "").strip()]
        duplicate=read_df("SELECT mdm_id FROM masters WHERE COALESCE(product_group,'Dental Care')=? AND lower(trim(brand))=? AND lower(trim(model_number))=? AND lower(trim(colour))=?",(product_group,norm(brand),norm(model),norm(colour))) if not missing else pd.DataFrame()
        routed_ok=True
        if src:
            route=one("SELECT status FROM decision_pool WHERE record_id=?",(selection,))
            routed_ok=bool(route and route.get("status")=="Pending Product Creation")
        if missing: st.error("Missing mandatory fields: "+", ".join(missing))
        elif not source_url.startswith(("http://","https://")): st.error("Enter a valid http(s) source URL.")
        elif not duplicate.empty: st.error("A Master Record with the same Product Group + Brand + Model Number + Colour already exists. Return to Matching.")
        elif not routed_ok: st.error("This record is not waiting in the Product Creation Pool. Save the Human Matching decision first.")
        else:
            mid="MDM-"+uuid.uuid4().hex[:8].upper()
            write("INSERT INTO masters (mdm_id,product_name,brand,model_number,colour,product_type,technology,rechargeable,battery_type,cleaning_modes,charging_interface,movement_rate,source_url,creation_notes,status,created_at,approved_at,product_group) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (mid,pname.strip(),brand.strip(),model.strip(),colour.strip(),ptype,tech,rechargeable,battery,modes.strip() or "Not Disclosed",charging,rate.strip() or "Not Disclosed",source_url.strip(),evidence.strip(),"Pending Approval",now_utc(),"",product_group))
            write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)",("FDB-"+uuid.uuid4().hex[:10],selection if src else mid,"Product Creation","New MDM draft submitted for human approval.","Validate identity attributes, source evidence, standard values and possible duplicates before approval.","Run Product Data QC after approval.",now_utc()))
            if src:
                write("UPDATE decision_pool SET status='MDM Draft Created',mdm_id=?,updated_at=? WHERE record_id=?",(mid,now_utc(),selection))
            write("DELETE FROM product_creation_drafts WHERE record_id=?",(creation_record_key,))
            st.success(f"Draft created: {mid}. It is Pending Approval and not yet Ready for Use.")
            st.rerun()

    st.markdown("#### MDM approval queue")
    pending=read_df("SELECT * FROM masters WHERE status='Pending Approval' ORDER BY created_at DESC")
    if pending.empty:
        st.caption("No new MDM drafts are waiting for approval.")
    else:
        mid=st.selectbox("Product draft",pending.mdm_id.tolist(),format_func=lambda x:f"{pending.loc[pending.mdm_id==x,'product_name'].iloc[0]} · {x}")
        draft=one("SELECT * FROM masters WHERE mdm_id=?",(mid,))
        with st.container(border=True):
            st.markdown(f"**{draft.get('product_name')}**")
            st.caption(f"{draft.get('brand')} · {draft.get('model_number')} · {draft.get('colour')} · {draft.get('product_group','Dental Care')}")
            confirm=st.checkbox("I have checked the identity fields and source evidence.",key=f"approve_confirm_{mid}")
            if st.button("Approve into MDM",type="primary",disabled=not confirm,key=f"approve_mdm_{mid}"):
                write("UPDATE masters SET status='Approved',approved_at=? WHERE mdm_id=?",(now_utc(),mid))
                run_qc_validation()
                st.success(f"{mid} approved and sent to QC.")
                st.rerun()

# ============================== QC & INSIGHTS ================================
elif page == "QC & Insights":
    hero("PHASE 5", "QC & Insights", "A focused quality dashboard. Select an issue to inspect the affected Master Products and the reasons behind it.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    linked_events = read_df("SELECT * FROM match_events WHERE decision IN ('AUTO_MATCH','HUMAN_MATCH')")
    pending_approvals = int((masters.status=="Pending Approval").sum()) if not masters.empty else 0
    latest_run = one("SELECT qc_id,created_at FROM qc_runs ORDER BY created_at DESC LIMIT 1")
    qc_rows = read_df("SELECT * FROM qc_subject_results WHERE qc_id=? ORDER BY created_at DESC", (latest_run["qc_id"],)) if latest_run else pd.DataFrame()
    tab_dashboard, tab_audit = st.tabs(["Data Quality Dashboard", "Audit & Feedback"])
    with tab_dashboard:
        if st.button("Run QC Now", type="primary"):
            summary = run_qc_validation()
            st.success(f"QC completed · {summary['masters_checked']} MDM products · {summary['links_checked']} matched links · {summary['failed']} failures.")
            st.rerun()
        if qc_rows.empty:
            st.info("QC will run automatically after matching decisions and product approvals. Use Run QC Now to perform a fresh validation.")
        else:
            parsed = []
            for _, row in qc_rows.iterrows():
                try: detail = json.loads(row.result_json or "{}")
                except Exception: detail = {}
                parsed.append({"subject_id":row.subject_id,"mdm_id":row.mdm_id,"status":row.status,"failures":detail.get("failures",[]),"warnings":detail.get("warnings",[])})
            checked = len(parsed)
            failed_count = sum(1 for x in parsed if x["status"]=="Fail")
            warning_count = sum(1 for x in parsed if x["status"]=="Pass with Warnings")
            passed_count = sum(1 for x in parsed if x["status"]=="Pass")
            metrics([item for item in [("Subjects Checked",checked),("Pass",passed_count),("Warning",warning_count),("Fail",failed_count)] if int(item[1]) > 0])
            field_specs = [
                ("Brand", "Fail", ["Brand is missing", "Brand missing", "Brand mismatch"]),
                ("Model Number", "Fail", ["Model Number is missing", "Model Number missing", "Model Number mismatch"]),
                ("Colour", "Fail", ["Colour is missing", "Colour missing", "Colour mismatch"]),
                ("Product Type", "Fail", ["Product Type is missing"]),
                ("Source Traceability", "Fail", ["Source URL is missing", "Source provenance is incomplete"]),
                ("Duplicate Detection", "Fail", ["Duplicate Brand + Model + Colour identity"]),
            ]
            feature_names = [label for _, label in FEATURE_FIELDS]
            field_stats = []
            master_parsed = [x for x in parsed if str(x.get("subject_id", "")).startswith("MDM-")]
            total_masters_checked = len(master_parsed)
            for label, issue_status, phrases in field_specs:
                affected = [x for x in master_parsed if any(any(p.casefold() in str(msg).casefold() for p in phrases) for msg in x["failures"] + x["warnings"])]
                failed = sum(1 for x in affected if any(any(p.casefold() in str(msg).casefold() for p in phrases) for msg in x["failures"]))
                warned = max(0, len(affected) - failed)
                passed = max(0, total_masters_checked - failed - warned)
                if passed or failed or warned:
                    field_stats.append((label, passed, failed, warned, affected))
            for feature in feature_names:
                phrases = [f"Optional feature not disclosed: {feature}"]
                affected = [x for x in master_parsed if any(feature.casefold() in str(msg).casefold() for msg in x["warnings"])]
                warned = len(affected)
                passed = max(0, total_masters_checked - warned)
                if passed or warned:
                    field_stats.append((feature, passed, 0, warned, affected))
            st.markdown("#### Quality by attribute")
            if not field_stats:
                st.success("No QC results are available for the selected checks yet.")
            else:
                card_cols = st.columns(3)
                for i, (label, passed, failed, warned, affected) in enumerate(field_stats):
                    with card_cols[i % 3]:
                        bits = []
                        if passed: bits.append(f'<span style="color:#138A78;font-weight:750">{passed:,} Pass</span>')
                        if failed: bits.append(f'<span style="color:#C84B52;font-weight:750">{failed:,} Fail</span>')
                        if warned: bits.append(f'<span style="color:#B98232;font-weight:750">{warned:,} Warning</span>')
                        st.markdown(f'<div class="issue-card"><div class="operation-card-title">{html_lib.escape(label)}</div><div class="operation-card-note">{" · ".join(bits)}</div><div class="operation-card-note">{total_masters_checked:,} MDM products checked</div></div>', unsafe_allow_html=True)
                        if failed or warned:
                            if st.button(f"Inspect {label}", key=f"qc_focus_{label}", use_container_width=True): st.session_state["qc_focus_field"] = label
            issue_cards = [(x[0], x[4], "Fail" if x[2] else "Warning") for x in field_stats if x[2] or x[3]]
            focus = st.session_state.get("qc_focus_field")
            if focus:
                selected_issue = next((x for x in issue_cards if x[0]==focus),None)
                if selected_issue:
                    st.markdown(f"#### {focus} · affected items")
                    for issue in selected_issue[1][:30]:
                        with st.container(border=True):
                            st.markdown(f"**{issue.get('mdm_id') or issue.get('subject_id')}**")
                            if issue.get("failures"): st.error(" · ".join(issue["failures"]))
                            if issue.get("warnings"): st.warning(" · ".join(issue["warnings"]))
                if st.button("Clear issue focus",key="qc_clear_focus"): st.session_state.pop("qc_focus_field",None); st.rerun()
            st.caption(f"Last QC run: {latest_run.get('created_at','')} · QC uses deterministic Python checks; warnings are not the same as human approval.")
    with tab_audit:
        feedback_rows = read_df("SELECT * FROM feedback ORDER BY created_at DESC")
        st.markdown("#### Record an audit finding")
        with st.form("audit_feedback_v17"):
            related_options = masters.mdm_id.tolist() if not masters.empty else ["General process issue"]
            related_id = st.selectbox("Related MDM / process reference", related_options)
            issue_field = st.selectbox("Issue area", ["Brand","Model Number","Colour","Product Type","Feature Completeness","Source Traceability","Matching Logic","Translation Dictionary","Other"])
            root_cause = st.text_area("Root cause")
            corrective_action = st.text_area("Proposed corrective action")
            regression_test = st.text_area("Regression test / follow-up")
            save_feedback = st.form_submit_button("Save audit finding", type="primary")
        if save_feedback:
            if not root_cause.strip() or not corrective_action.strip() or not regression_test.strip():
                st.error("Complete the root cause, corrective action and regression test.")
            else:
                audit_id = "AUD-"+uuid.uuid4().hex[:8].upper()
                write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)", (audit_id,related_id,issue_field,root_cause.strip(),corrective_action.strip(),regression_test.strip(),now_utc()))
                st.success(f"Audit finding {audit_id} saved."); st.rerun()
        if feedback_rows.empty:
            st.caption("No audit feedback has been recorded yet.")
        else:
            st.markdown(f"#### Recent audit history · {len(feedback_rows)} items")
            for _, item in feedback_rows.iterrows():
                with st.expander(f"{item.feedback_id} · {item.issue_field} · {item.related_id}"):
                    st.markdown(f"**Root cause**\n\n{item.root_cause}")
                    st.markdown(f"**Corrective action**\n\n{item.corrective_action}")
                    st.markdown(f"**Regression test**\n\n{item.regression_test}")
                    st.caption(item.created_at)

# ============================== READY FOR USE ================================
elif page == "Ready for Use":
    hero("PHASE 6", "Ready for Use", "A summary of quality-checked Master Data and the remaining warning areas.")
    ready=read_df("SELECT * FROM masters WHERE status IN ('Ready for Use','Ready for Use with Warnings') ORDER BY brand,model_number")
    failed=read_df("SELECT * FROM masters WHERE status='QC Failed' ORDER BY brand,model_number")
    warning_ready = ready[ready.status.eq("Ready for Use with Warnings")] if not ready.empty else ready
    metrics([item for item in [("Ready for Use",len(ready)),("Ready with Warnings",len(warning_ready)),("QC Failed",len(failed))] if int(item[1]) > 0])
    latest_run = one("SELECT qc_id,created_at FROM qc_runs ORDER BY created_at DESC LIMIT 1")
    qc_rows = read_df("SELECT * FROM qc_subject_results WHERE qc_id=?",(latest_run["qc_id"],)) if latest_run else pd.DataFrame()
    warning_summary = {}
    if not qc_rows.empty:
        for _, row in qc_rows.iterrows():
            try: detail=json.loads(row.result_json or "{}")
            except Exception: detail={}
            for message in detail.get("warnings",[]):
                label = str(message).replace("Optional feature not disclosed: ","")
                warning_summary[label]=warning_summary.get(label,0)+1
    st.markdown("#### Warning concentration")
    if warning_summary:
        cols=st.columns(min(3,len(warning_summary)))
        for i,(label,count) in enumerate(sorted(warning_summary.items(),key=lambda x:x[1],reverse=True)):
            with cols[i%len(cols)]:
                st.markdown(f'<div class="issue-card"><div class="operation-card-title">{html_lib.escape(label)}</div><div class="operation-card-value" style="color:#B98232">{count}</div><div class="operation-card-note">Products with this warning</div></div>',unsafe_allow_html=True)
                if st.button(f"Inspect {label}",key=f"ready_warning_{label}"):
                    st.session_state["ready_focus_field"]=label
    else:
        st.success("No current optional-feature warnings are recorded.")
    focus = st.session_state.get("ready_focus_field")
    if focus and not qc_rows.empty:
        st.markdown(f"#### Products affected by {focus}")
        for _, row in qc_rows.iterrows():
            try: detail=json.loads(row.result_json or "{}")
            except Exception: detail={}
            msgs=detail.get("warnings",[])
            if any(focus.casefold() in str(x).casefold() for x in msgs):
                with st.container(border=True):
                    st.markdown(f"**{row.mdm_id}**")
                    st.caption(row.subject_id)
                    st.warning(" · ".join(msgs))
    if not ready.empty:
        with st.expander(f"Ready product summary · {len(ready)} products"):
            for _, product in ready.head(20).iterrows():
                st.markdown(f"- **{product.product_name}** · {product.brand} · {product.model_number} · {product.colour} · {product.status}")
    if not failed.empty:
        with st.expander(f"QC Failed items · {len(failed)} products"):
            for _, product in failed.head(20).iterrows():
                st.markdown(f"- **{product.product_name}** · {product.brand} · {product.model_number} · {product.colour}")
    st.caption("Only non-zero warning categories are displayed. No spreadsheet-style record table is used.")

st.divider()
st.caption(f"Portfolio prototype · v{APP_VERSION} · Local SQLite workspace · Not a production MDM deployment.")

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



def save_raw(data, product_group="Dental Care"):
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
    cols = ["record_id","source_name","source_url","captured_at","product_name","brand","model_number","mpn","sku","gtin","colour","description","image_urls","product_type","crawl_status","is_demo","technology","rechargeable","battery_type","cleaning_modes","charging_interface","movement_rate","retailer","product_group"] + list(original_values.keys()) + ["translation_status"]
    vals = [rid, data.get("source_name", ""), data["source_url"], data.get("captured_at", now_utc()), "", "", original_values["original_model_number"], "", "", "", "", "", json.dumps(data.get("image_urls", [])), data.get("product_type", "Electric Toothbrush"), data.get("crawl_status", "Live Crawl"), 0, "", "", "", "", "", "", data.get("source_name", ""), product_group]
    vals += list(original_values.values()) + ["Pending Translation"]
    write(f"INSERT INTO raw_records ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})", tuple(vals))
    return rid
