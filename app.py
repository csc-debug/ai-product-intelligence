from __future__ import annotations

import json
import io
import re
import hashlib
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
USER_AGENT = "AIProductIntelligencePortfolioDemo/1.3"
APP_VERSION = "1.4"
SCHEMA_VERSION = 4
DICTIONARY_VERSION = "DICT-1.0"

st.set_page_config(page_title="AI Product Intelligence Platform", page_icon="🪥", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.block-container {padding-top:1.5rem; max-width:1480px;}
[data-testid="stSidebar"] {border-right:1px solid rgba(120,140,160,.2);}
.hero {padding:1.55rem 1.8rem;border-radius:18px;background:linear-gradient(115deg,#102b46,#174d68 58%,#287c83);color:white;margin-bottom:1rem;}
.hero .eyebrow {font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;font-weight:700;opacity:.82;}
.hero h1 {font-size:2.05rem;line-height:1.15;margin:.3rem 0 .55rem;color:white;}
.hero p {color:rgba(255,255,255,.88);margin:0;font-size:.98rem;}
.soft-card {border:1px solid rgba(125,145,165,.25);border-radius:14px;padding:1rem;background:rgba(125,145,165,.045);min-height:112px;}
.soft-card .num {font-size:.72rem;letter-spacing:.1em;color:#43818d;font-weight:700;}
.soft-card h3 {font-size:1rem;margin:.35rem 0;}
.soft-card p {font-size:.85rem;color:#718096;margin:0;}
div[data-testid="stMetric"] {background:rgba(125,145,165,.05);border:1px solid rgba(125,145,165,.18);padding:.8rem .95rem;border-radius:13px;}
.stButton>button,.stFormSubmitButton>button {border-radius:9px;font-weight:600;min-height:2.5rem;}
.section-label {font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;color:#43818d;font-weight:750;margin-bottom:.25rem;}
.data-panel {border:1px solid rgba(125,145,165,.24);border-radius:14px;padding:1rem 1.1rem;background:rgba(125,145,165,.035);}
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
    # Colour aliases
    ("colour", "白", "White"), ("colour", "白色", "White"), ("colour", "White", "White"),
    ("colour", "黑", "Black"), ("colour", "黑色", "Black"), ("colour", "Black", "Black"),
    ("colour", "粉色", "Pink"), ("colour", "Pink", "Pink"),
    ("colour", "蓝色", "Blue"), ("colour", "Blue", "Blue"),
    ("colour", "银色", "Silver"), ("colour", "Silver", "Silver"),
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
        if field_key == "movement_rate" and not re.search(r"[\u4e00-\u9fff]", raw_value):
            updates[target_col] = raw_value
            continue
        terms = split_feature_terms(raw_value) if field_key == "cleaning_modes" else [raw_value]
        mapped_terms = []
        for term in terms:
            mapped = dictionary_map(field_key, term)
            if mapped is None:
                reason = "No exact approved Dictionary mapping exists. Human review is required; the system will not guess."
                add_translation_review(record_id, field_key, term, reason)
                unmapped.append({"field": field_key, "term": term})
            else:
                mapped_terms.append(mapped)
        if not unmapped or len(mapped_terms) == len(terms):
            updates[target_col] = "; ".join(mapped_terms)
        else:
            updates[target_col] = ""

    # Model Number is copied verbatim. It is never translated, normalized by AI, or stripped of suffixes.
    original_model = str(record.get("original_model_number") or "")
    updates["model_number"] = original_model
    updates["mpn"] = str(record.get("original_mpn") or record.get("mpn") or "")
    updates["sku"] = str(record.get("original_sku") or record.get("sku") or "")
    updates["gtin"] = str(record.get("original_gtin") or record.get("gtin") or "")

    all_pending = read_df("SELECT field_key,source_term FROM translation_reviews WHERE record_id=? AND status='Pending'", (record_id,))
    has_pending = not all_pending.empty or bool(unmapped)
    set_parts = [f"{col}=?" for col in updates]
    vals = list(updates.values())
    set_parts += ["translation_status=?", "translation_version=?", "translation_notes=?"]
    vals += ["Pending Human Review" if has_pending else "Verified", DICTIONARY_VERSION,
             f"{len(unmapped)} unmapped field term(s)" if has_pending else "All populated dictionary-controlled fields have approved mappings."]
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
with st.sidebar:
    st.markdown("## 🪥 Product Intelligence")
    st.caption(f"PORTFOLIO DEMONSTRATION · V{APP_VERSION}")
    page = st.radio("NAVIGATION", ["Overview", "Data Intake", "Translation", "Matching", "Product Creation", "QC & Insights", "Ready for Use"])
    st.divider()
    st.markdown("**Workspace**")
    st.success("DEMO MODE")
    st.caption("Dictionary-controlled standardization · Exact identity matching")
    if st.button("Reset demo data", use_container_width=True, help="Deletes the local demo database and recreates the bundled examples."):
        if DB_PATH.exists():
            backup_path = BACKUP_DIR / f"portfolio_demo_before_reset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DB_PATH, backup_path)
            DB_PATH.unlink()
        for k in list(st.session_state.keys()):
            if k.startswith(("match_", "translation_", "qc_", "live_")):
                del st.session_state[k]
        init_db(); st.rerun()
    st.caption("Portfolio prototype, not a production MDM.")

# ================================= OVERVIEW ===================================
if page == "Overview":
    hero("AI-ASSISTED PRODUCT DATA OPERATIONS", "AI Product Intelligence Platform", "Chinese product data intake · Dictionary-controlled translation · Exact product matching · MDM quality control")
    st.write("The platform collects retailer product data, standardizes Chinese source terms using approved dictionaries, matches products against the MDM catalogue and validates the resulting master data before business use.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%'")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    verified = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    pending_terms = int(read_df("SELECT COUNT(*) AS n FROM translation_reviews WHERE status='Pending'").iloc[0]["n"])
    ev = read_df("SELECT * FROM match_events")
    rev = read_df("SELECT * FROM reviews")
    metrics([
        ("Raw observations", len(raw), "Original source records retained."),
        ("Translation verified", verified, "Records with approved dictionary mappings for populated controlled fields."),
        ("Unmapped terms", pending_terms, "Terms waiting for human translation review."),
        ("MDM Master Records", len(masters), "Existing and newly created product masters."),
    ])
    st.subheader("End-to-end workflow")
    steps = [
        ("01", "Data Intake", "Import batches or crawl and preserve original Chinese product records."),
        ("02", "Translation", "Apply approved Brand / Feature dictionaries; review unknown terms."),
        ("03", "Matching", "Exact Brand + Model + Colour gate; exceptions go to humans."),
        ("04", "Product Creation", "Create a complete new MDM Master when no match is verified."),
        ("05", "QC & Insights", "Validate data, duplicates, links, traceability and feature coverage."),
        ("06", "Ready for Use", "Release quality-checked Master Data to business applications."),
    ]
    cols = st.columns(3)
    for col, (num, title, desc) in zip(cols, steps):
        with col:
            st.markdown(f'<div class="soft-card"><div class="num">{num}</div><h3>{title}</h3><p>{desc}</p></div>', unsafe_allow_html=True)
    st.info("Core principle: the AI may extract and propose, but only approved Dictionary mappings and exact identity rules can pass the automated gates. Unmapped terms or uncertain identities are sent to a human.")
    with st.expander("Project rules and scope"):
        st.markdown("""
        - Brand aliases and controlled feature terms are standardized only through approved dictionaries.
        - The project mapping `飞利浦 / Philips → Sonicare` is an explicit portfolio policy; it is not a general-purpose statement about Philips across all product categories.
        - Model Number is copied exactly from the source. Suffixes and separators are preserved.
        - Auto Match requires one unique exact match on Brand + Model Number + Colour.
        - Missing optional features reduce completeness but do not independently block matching.
        - Sample brands, model details and retailer search links are demonstration data, not verified product catalogue facts.
        """)

# ================================= DATA INTAKE ================================
elif page == "Data Intake":
    hero("PHASE 1", "Data Intake", "Import CSV / Excel batches or collect permitted retailer pages. Original source-language records are preserved before translation and matching.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    live_count = int((raw.crawl_status == "Live Crawl").sum()) if not raw.empty else 0
    imported_count = int((raw.crawl_status == "CSV/Excel Import").sum()) if not raw.empty else 0
    metrics([
        ("Incoming records", len(raw), "One row per source observation."),
        ("Taobao records", int((raw.retailer.map(norm) == "taobao").sum()) if not raw.empty else 0, "Retailer label from the source queue."),
        ("Lazada records", int((raw.retailer.map(norm) == "lazada").sum()) if not raw.empty else 0, "Retailer label from the source queue."),
        ("CSV / Excel imports", imported_count, "Records staged from uploaded files."),
        ("Live crawls", live_count, "Records collected through the optional URL crawler."),
    ])

    st.markdown('<div class="section-label">01 · Batch data ingestion</div>', unsafe_allow_html=True)
    st.caption("Upload a CSV or Excel file. The first step only stages the rows as Pending; Python processes them in batches afterwards.")
    template_rows = [
        {"retailer": "Taobao", "product_name": "飞利浦 Sonicare 充电式声波震动牙刷", "brand": "飞利浦", "model_number": "HX6511/50", "colour": "白色", "technology": "声波震动", "rechargeable": "充电式", "battery_type": "锂离子电池", "cleaning_modes": "日常清洁;敏感模式", "charging_interface": "USB-C", "description": "示例中文原始资料", "source_url": "https://example.com/source/HX6511-50"},
        {"retailer": "Lazada", "product_name": "松下电动牙刷 EW-DC31 黑色", "brand": "松下", "model_number": "EW-DC31", "colour": "黑色", "technology": "", "rechargeable": "", "battery_type": "", "cleaning_modes": "", "charging_interface": "", "description": "示例中文原始资料", "source_url": "https://example.com/source/EW-DC31"},
    ]
    template_csv = pd.DataFrame(template_rows).to_csv(index=False).encode("utf-8-sig")
    with st.expander("＋ Import CSV / Excel file", expanded=True):
        st.download_button("Download CSV template", data=template_csv, file_name="product_data_ingestion_template.csv", mime="text/csv", use_container_width=False)
        uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx"], key="ingestion_file_upload")
        left_import, right_import = st.columns(2)
        with left_import:
            fallback_retailer = st.selectbox("Default retailer (used when the file has no retailer column)", ["Not specified", "Taobao", "Lazada", "Other retailer"], key="ingestion_default_retailer")
            custom_fallback = st.text_input("Custom retailer name", disabled=fallback_retailer != "Other retailer", key="ingestion_custom_retailer")
        with right_import:
            import_product_type = st.selectbox("Product type", ["Electric Toothbrush", "Replacement Brush Head", "Accessory", "Promotional Gift"], key="ingestion_product_type")
        if uploaded_file is not None:
            try:
                file_bytes = uploaded_file.getvalue()
                if uploaded_file.name.lower().endswith(".csv"):
                    try:
                        preview_df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, encoding="utf-8-sig")
                    except UnicodeDecodeError:
                        preview_df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, encoding="gb18030")
                    source_type = "CSV"
                else:
                    preview_df = pd.read_excel(io.BytesIO(file_bytes), dtype=str, keep_default_na=False, engine="openpyxl")
                    source_type = "Excel"
                nonempty_df = preview_df[preview_df.apply(lambda row: any(str(v).strip() for v in row.values), axis=1)]
                st.caption(f"File preview · {len(nonempty_df)} non-empty rows · first 5 shown")
                st.dataframe(preview_df.head(5), use_container_width=True, hide_index=True)
                if len(nonempty_df) > 1000:
                    st.error("This portfolio demo accepts up to 1,000 rows per batch. Split larger files into smaller batches.")
                elif len(nonempty_df) == 0:
                    st.warning("The uploaded file has no non-empty data rows.")
                elif st.button("Create Pending Batch", type="primary", key="create_ingestion_batch"):
                    default_retailer = custom_fallback.strip() if fallback_retailer == "Other retailer" else ("" if fallback_retailer == "Not specified" else fallback_retailer)
                    payloads = [canonicalize_import_row(row, default_retailer, import_product_type) for row in nonempty_df.to_dict(orient="records")]
                    batch_id = create_ingestion_batch(source_type, uploaded_file.name, default_retailer, payloads)
                    st.success(f"Batch {batch_id} created with {len(payloads)} Pending records. Go to Batch Processing below.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Could not read this file: {exc}")

    st.markdown('<div class="section-label">02 · Batch processing</div>', unsafe_allow_html=True)
    batches = read_df("SELECT * FROM ingestion_batches ORDER BY created_at DESC")
    if batches.empty:
        st.info("No import batches yet. Upload a CSV or Excel file above to create your first batch.")
    else:
        batch_view = batches[["batch_id", "source_file", "total_records", "imported_records", "duplicate_records", "failed_records", "status", "created_at"]].rename(columns={
            "batch_id": "Batch ID", "source_file": "Source File", "total_records": "Total", "imported_records": "Imported", "duplicate_records": "Duplicates", "failed_records": "Failed", "status": "Status", "created_at": "Created At"
        })
        st.dataframe(batch_view, use_container_width=True, hide_index=True)
        selected_batch_id = st.selectbox("Select a batch", batches.batch_id.tolist(), format_func=lambda bid: f"{bid} · {batches.loc[batches.batch_id == bid, 'status'].iloc[0]}", key="selected_ingestion_batch")
        selected_batch = one("SELECT * FROM ingestion_batches WHERE batch_id=?", (selected_batch_id,))
        item_counts = read_df("SELECT status,COUNT(*) AS n FROM ingestion_batch_items WHERE batch_id=? GROUP BY status", (selected_batch_id,))
        count_map = dict(zip(item_counts.status, item_counts.n)) if not item_counts.empty else {}
        bcols = st.columns(4)
        bcols[0].metric("Total rows", selected_batch["total_records"])
        bcols[1].metric("Imported", count_map.get("Imported", 0))
        bcols[2].metric("Duplicates skipped", count_map.get("Skipped Duplicate", 0))
        bcols[3].metric("Failed", count_map.get("Failed", 0))
        pending_rows = int(count_map.get("Pending", 0)) + int(count_map.get("Processing", 0))
        failed_rows = int(count_map.get("Failed", 0))
        action_left, action_right = st.columns(2)
        with action_left:
            if st.button("Process / Resume Pending Records", type="primary", disabled=pending_rows == 0, key=f"process_{selected_batch_id}"):
                result = process_ingestion_batch(selected_batch_id)
                st.success(f"Batch processing finished: {result['imported']} imported, {result['duplicates']} duplicates skipped, {result['failed']} failed.")
                st.rerun()
        with action_right:
            if st.button("Retry Failed Records", disabled=failed_rows == 0, key=f"retry_{selected_batch_id}"):
                result = process_ingestion_batch(selected_batch_id, retry_failed=True)
                st.success(f"Retry finished: {result['imported']} imported, {result['duplicates']} duplicates skipped, {result['failed']} still failed.")
                st.rerun()
        batch_items = read_df("SELECT row_number AS Row,record_id AS Record_ID,status AS Status,message AS Message FROM ingestion_batch_items WHERE batch_id=? ORDER BY row_number", (selected_batch_id,))
        with st.expander("View row-level processing results", expanded=False):
            st.dataframe(batch_items, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown('<div class="section-label">03 · Original incoming records</div>', unsafe_allow_html=True)
    st.caption("This table shows the source-language values exactly as captured. Retailer, Source Link and Record ID are kept at the end for traceability.")
    if not raw.empty:
        table = make_original_record_view(raw)
        link_table(table)
        selected = st.selectbox("Inspect source record", raw.record_id.tolist(), format_func=lambda rid: f"{raw.loc[raw.record_id == rid, 'original_product_name'].iloc[0] or raw.loc[raw.record_id == rid, 'product_name'].iloc[0]} · {rid}", key="intake_source_select")
        item = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selected,)))
        with st.container(border=True):
            left, right = st.columns([1.15, 1])
            with left:
                st.markdown("**Original Chinese source fields**")
                st.json({
                    "Product Name": item.get("original_product_name"), "Brand": item.get("original_brand"),
                    "Model Number": item.get("original_model_number"), "Colour": item.get("original_colour"),
                    "Brushing Technology": item.get("original_technology"), "Rechargeable": item.get("original_rechargeable"),
                    "Battery Type": item.get("original_battery_type"), "Cleaning Modes": item.get("original_cleaning_modes"),
                    "Charging Interface": item.get("original_charging_interface"), "Description": item.get("original_description"),
                })
            with right:
                st.markdown("**Source provenance**")
                st.write(f"Retailer: {item.get('retailer') or item.get('source_name')}")
                st.write(f"Capture status: {item.get('crawl_status')}")
                st.write(f"Captured: {item.get('captured_at')}")
                if item.get("batch_id"):
                    st.write(f"Batch ID: {item.get('batch_id')}")
                extra_fields = json.loads(item.get("original_extra_fields") or "{}")
                if extra_fields:
                    with st.expander("Other original source fields"):
                        st.json(extra_fields)
                st.link_button("Open original source", item.get("source_url") or "https://www.example.com", disabled=not bool(item.get("source_url")), use_container_width=True)
                images = read_df("SELECT * FROM raw_images WHERE record_id=? AND download_status='SAVED'", (selected,))
                if not images.empty:
                    for _, img in images.head(4).iterrows():
                        p = APP_DIR / img["local_path"]
                        if p.exists(): st.image(str(p), caption="Captured image candidate", use_container_width=True)
                elif item.get("image_urls"):
                    st.caption("Image candidates captured:")
                    for u in item["image_urls"][:4]: st.code(u, language="text")
    else:
        st.info("No source records yet. Use the crawler section below to add a permitted product page.")

    st.divider()
    with st.expander("＋ Crawl a retailer product page", expanded=False):
        st.caption("Enter one public product detail URL. This tool does not bypass login, CAPTCHA, anti-bot controls or rate limits.")
        with st.form("live_crawl"):
            retailer = st.selectbox("Retailer", ["Taobao", "Lazada", "Other retailer"])
            custom_retailer = st.text_input("Retailer name (only for Other retailer)", disabled=retailer != "Other retailer")
            url = st.text_input("Product detail URL", placeholder="https://...")
            ptype = st.selectbox("Expected product type", ["Electric Toothbrush", "Replacement Brush Head", "Accessory", "Promotional Gift"])
            allowed = st.checkbox("I reviewed the website's terms and have permission to collect this page.")
            run = st.form_submit_button("Crawl and save original data", type="primary", use_container_width=True)
        if run:
            try:
                retailer_name = custom_retailer.strip() if retailer == "Other retailer" else retailer
                result = live_crawl(url.strip(), retailer_name, allowed, ptype)
                rid = save_raw(result)
                result["record_id"] = rid
                result["images_downloaded"] = download_page_images(rid, result["image_urls"])
                st.success(f"Captured as {rid}. Saved {result['images_downloaded']} image file(s). Next step: Translation.")
                st.rerun()
            except Exception as exc:
                st.error(f"Crawl stopped: {exc}")
    with st.expander("What Data Intake does / does not do"):
        st.markdown("- Does: import CSV/Excel files or crawl permitted pages; preserve original Chinese text, source links, retailer, timestamps and batch history.\n- Batch Processing: track Pending / Processing / Completed / Failed rows, skip duplicate source observations and retry failed rows.\n- Does not: translate, standardize Brand/Features, compare with MDM, decide Auto Match or create a Master Record.\n- MDM Catalogue is intentionally not displayed here; it belongs in Matching.")

# ================================= TRANSLATION ================================
elif page == "Translation":
    hero("PHASE 2", "Translation & Dictionary", "Apply approved exact mappings to Brand and product features. Unmapped terms go to Human Review; nothing is guessed.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    pending = read_df("SELECT * FROM translation_reviews WHERE status='Pending' ORDER BY created_at")
    verified_n = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    todo_n = int(raw.translation_status.isin(["Pending Translation", "Legacy - needs review", "Pending Human Review"]).sum()) if not raw.empty else 0
    metrics([
        ("Raw records", len(raw), "Source observations waiting for standardization."),
        ("Verified for Matching", verified_n, "All populated dictionary-controlled fields have approved mappings."),
        ("Records to process", todo_n, "Pending, legacy or review-needed records."),
        ("Unmapped review items", len(pending), "Field terms without an approved dictionary entry."),
    ])
    run_col, note_col = st.columns([1, 2.6])
    with run_col:
        run_std = st.button("Apply Approved Dictionaries", type="primary", use_container_width=True)
    with note_col:
        st.caption("Brand, Colour and populated feature fields are matched to exact approved dictionary terms. Model Number is copied exactly and never translated.")
    if run_std:
        outcomes = standardize_all_pending()
        good = sum(1 for _, r in outcomes if r["status"] == "Verified")
        st.success(f"Processed {len(outcomes)} records. {good} are verified; the remaining records need human translation review.")
        st.rerun()

    st.markdown('<div class="section-label">01 · Translation status</div>', unsafe_allow_html=True)
    if not raw.empty:
        status_view = raw[["record_id", "original_product_name", "original_brand", "original_model_number", "original_colour", "translation_status", "retailer", "source_url"]].copy()
        status_view.columns = ["Record ID", "Original Product Name", "Original Brand", "Model Number", "Original Colour", "Translation Status", "Retailer", "Source Link"]
        link_table(status_view)

    st.divider()
    st.markdown('<div class="section-label">02 · Human translation review queue</div>', unsafe_allow_html=True)
    pending = read_df("SELECT * FROM translation_reviews WHERE status='Pending' ORDER BY created_at")
    if pending.empty:
        st.success("No unmapped terms are waiting for translation review.")
    else:
        queue_view = pending[["review_id", "field_key", "source_term", "record_id", "reason", "created_at"]].copy()
        queue_view.columns = ["Review ID", "Field", "Original Term", "Example Record", "Why flagged", "Created"]
        st.dataframe(queue_view, use_container_width=True, hide_index=True)
        selected_review = st.selectbox("Select an unmapped term", pending.review_id.tolist(), format_func=lambda rid: f"{pending.loc[pending.review_id == rid, 'field_key'].iloc[0]} · {pending.loc[pending.review_id == rid, 'source_term'].iloc[0]} · {rid}")
        item = one("SELECT * FROM translation_reviews WHERE review_id=?", (selected_review,))
        record = one("SELECT * FROM raw_records WHERE record_id=?", (item["record_id"],))
        with st.container(border=True):
            st.markdown(f"**Field:** {FIELD_LABELS.get(item['field_key'], item['field_key'])}")
            st.markdown(f"**Original value:** {item['source_term']}")
            if record:
                source_col = FIELD_SOURCE_COLUMNS.get(item["field_key"], "original_product_name")
                st.caption(f"Example source record: {record.get('original_product_name','')} · Retailer: {record.get('retailer') or record.get('source_name','')}")
            with st.form("approve_dictionary_mapping"):
                standard_value = st.text_input("Approved English standard value", value=item.get("proposed_value", ""), placeholder="e.g. White / Sonicare / Lithium-ion")
                reviewer_name = st.text_input("Reviewer", value="Portfolio Reviewer")
                reviewer_notes = st.text_area("Review rationale", placeholder="Explain why this source term maps to this approved standard value.")
                approve = st.form_submit_button("Approve & Add to Dictionary", type="primary", use_container_width=True)
            if approve:
                ok, msg = approve_translation_mapping(selected_review, standard_value, reviewer_notes, reviewer_name)
                if ok:
                    st.success(msg); st.rerun()
                else:
                    st.error(msg)

    st.divider()
    st.markdown('<div class="section-label">03 · Approved dictionaries</div>', unsafe_allow_html=True)
    brand_dict = read_df("SELECT source_term AS 'Original Chinese / Alias', standard_value AS 'Approved Brand', version AS 'Version', approved_by AS 'Approved By' FROM term_dictionary WHERE field_key='brand' AND status='Approved' ORDER BY source_term")
    feature_dict = read_df("SELECT field_key AS 'Feature', source_term AS 'Original Term', standard_value AS 'Standard English Value', version AS 'Version' FROM term_dictionary WHERE field_key!='brand' AND status='Approved' ORDER BY field_key,source_term")
    tab_brand, tab_features = st.tabs(["Brand Dictionary", "Feature & Product Dictionary"])
    with tab_brand:
        st.dataframe(brand_dict, use_container_width=True, hide_index=True)
    with tab_features:
        st.dataframe(feature_dict, use_container_width=True, hide_index=True)
    with st.expander("Dictionary control policy"):
        st.markdown("- Exact approved mapping only; no fuzzy translation or synonym guessing.\n- Any unmapped source term is routed to human review.\n- Human approval adds an alias to the dictionary with reviewer and version metadata.\n- Model Number is copied unchanged; its suffix and separators must be preserved.\n- The current v1.3 implementation is a deterministic dictionary workflow; no live LLM translation API has been connected yet.")

# ================================= MATCHING ===================================
elif page == "Matching":
    hero("PHASE 3", "Matching", "Auto Matching runs only on Translation-Verified records. This workspace is primarily for records that require human matching review.")
    raw = read_df("SELECT * FROM raw_records WHERE COALESCE(translation_status,'') NOT LIKE 'Archived%' ORDER BY captured_at DESC")
    masters = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings') ORDER BY mdm_id")
    events = latest_events()
    auto_n = int((events.decision == "AUTO_MATCH").sum()) if not events.empty else 0
    human_n = int((events.decision == "HUMAN_REVIEW").sum()) if not events.empty else 0
    creation_n = int((events.decision == "PRODUCT_CREATION_CANDIDATE").sum()) if not events.empty else 0
    verified_n = int((raw.translation_status == "Verified").sum()) if not raw.empty else 0
    metrics([
        ("Ready for Matching", verified_n, "Translation-Verified incoming records."),
        ("Auto Matched", auto_n, "Exact unique Brand + Model + Colour match."),
        ("Human Review", human_n, "Missing, conflicting or ambiguous identity evidence."),
        ("Creation Candidates", creation_n, "No candidate found; requires verification before creation."),
    ])
    run1, run2 = st.columns([1, 2.5])
    with run1:
        run_auto = st.button("Run Auto Matching", type="primary", use_container_width=True)
    with run2:
        reprocess = st.checkbox("Reprocess records with an existing decision", value=False)
        st.caption("Only Verified English records are processed. A unique exact match on all three identity attributes is required.")
    if run_auto:
        results = run_auto_matching(reprocess=reprocess)
        if results:
            st.success(f"Processed {len(results)} records: {sum(x[1]=='AUTO_MATCH' for x in results)} Auto Match, {sum(x[1]=='HUMAN_REVIEW' for x in results)} Human Review, {sum(x[1]=='PRODUCT_CREATION_CANDIDATE' for x in results)} Creation Candidate.")
        else:
            st.info("No new eligible records were processed. Check Translation status or enable reprocessing.")
        st.rerun()

    st.markdown('<div class="section-label">01 · Human review queue</div>', unsafe_allow_html=True)
    events = latest_events()
    queue_events = events[events.decision.isin(["HUMAN_REVIEW", "PRODUCT_CREATION_CANDIDATE"])].copy() if not events.empty else pd.DataFrame()
    # Only show records that have not yet received a final human action.
    if not queue_events.empty:
        decided = read_df("SELECT record_id,decision FROM reviews ORDER BY created_at DESC")
        if not decided.empty:
            finalised = set(decided.record_id.tolist())
            queue_events = queue_events[~queue_events.record_id.isin(finalised)]
    if queue_events.empty:
        st.success("No pending human matching cases. Auto-Matched records go directly to QC.")
        selected_rid = None
    else:
        qrows = []
        for _, ev in queue_events.iterrows():
            r = one("SELECT * FROM raw_records WHERE record_id=?", (ev.record_id,)) or {}
            qrows.append({"Product": r.get("product_name") or r.get("original_product_name"), "Brand": r.get("brand") or r.get("original_brand"),
                          "Model Number": r.get("model_number") or r.get("original_model_number"), "Colour": r.get("colour") or r.get("original_colour"),
                          "Issue / Route": ev.decision.replace("_", " "), "Retailer": r.get("retailer") or r.get("source_name"),
                          "Source Link": r.get("source_url"), "Record ID": ev.record_id})
        link_table(pd.DataFrame(qrows))
        options = queue_events.record_id.tolist()
        selected_rid = st.selectbox("Select a case to review", options, format_func=lambda rid: f"{one('SELECT original_product_name FROM raw_records WHERE record_id=?',(rid,)).get('original_product_name','')} · {rid}", key="manual_match_record")

    if selected_rid:
        incoming = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selected_rid,)))
        latest_event = one("SELECT * FROM match_events WHERE record_id=? ORDER BY created_at DESC LIMIT 1", (selected_rid,))
        evidence = json.loads(latest_event.get("evidence") or "{}") if latest_event else {}
        st.markdown('<div class="section-label">02 · Incoming product record</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(f"**{incoming.get('product_name') or incoming.get('original_product_name') or 'Product name not translated'}**")
            source_col, status_col = st.columns([3, 1])
            with source_col:
                st.caption(f"Retailer: {incoming.get('retailer') or incoming.get('source_name')} · Record ID: {selected_rid}")
            with status_col:
                st.caption(f"Translation: {incoming.get('translation_status')}")
            c1, c2, c3 = st.columns(3)
            c1.metric("Brand", incoming.get("brand") or "Missing")
            c2.metric("Model Number", incoming.get("model_number") or "Missing")
            c3.metric("Colour", incoming.get("colour") or "Missing")
            with st.expander("View original Chinese and translated values"):
                st.json({"Original Product Name": incoming.get("original_product_name"), "English Product Name": incoming.get("product_name"),
                         "Original Brand": incoming.get("original_brand"), "English Brand": incoming.get("brand"),
                         "Original Model Number": incoming.get("original_model_number"), "Model Number (preserved)": incoming.get("model_number"),
                         "Original Colour": incoming.get("original_colour"), "English Colour": incoming.get("colour"),
                         "Original Features": {label: incoming.get("original_" + key) for key, label in FEATURE_FIELDS},
                         "Standardized Features": {label: incoming.get(key) for key, label in FEATURE_FIELDS}})

        st.markdown('<div class="section-label">03 · Existing MDM catalogue</div>', unsafe_allow_html=True)
        st.caption("Existing MDM Master Records appear here for comparison. The catalogue is intentionally placed in Matching, not Data Intake.")
        mdm_view = masters[["mdm_id", "product_name", "brand", "model_number", "colour", "product_type", "status"]].copy()
        mdm_view.columns = ["MDM ID", "Product Name", "Brand", "Model Number", "Colour", "Product Type", "Status"]
        st.dataframe(mdm_view, use_container_width=True, hide_index=True)

        if evidence.get("candidates"):
            st.markdown("**Candidate field comparison**")
            st.dataframe(pd.DataFrame(evidence["candidates"]), use_container_width=True, hide_index=True)
        else:
            st.info("No candidate was found in the current MDM catalogue. The human reviewer must confirm search coverage before Product Creation.")

        st.markdown('<div class="section-label">04 · Human decision</div>', unsafe_allow_html=True)
        with st.form("manual_match_review"):
            action = st.radio("Decision", ["Link to an existing MDM product", "Confirm no existing product — send to Product Creation", "Hold / request more evidence"])
            candidate_ids = masters.mdm_id.tolist()
            chosen_mdm = st.selectbox("Select MDM Item ID", [""] + candidate_ids, disabled=action != "Link to an existing MDM product")
            issue = st.selectbox("Issue field", ["Brand", "Model Number", "Colour", "Multiple identity fields", "Insufficient source information", "Candidate ambiguity", "Other"])
            root_cause = st.text_input("Why did automatic matching need human review?")
            notes = st.text_area("Evidence and reviewer rationale *", placeholder="Describe the source evidence and why this decision is correct.")
            save = st.form_submit_button("Save human decision", type="primary", use_container_width=True)
        if save:
            if not notes.strip():
                st.error("Reviewer rationale is required.")
            elif action == "Link to an existing MDM product" and not chosen_mdm:
                st.error("Select the MDM Item ID before linking.")
            else:
                decision = {"Link to an existing MDM product": "LINK_EXISTING", "Confirm no existing product — send to Product Creation": "SEND_TO_CREATION", "Hold / request more evidence": "HOLD"}[action]
                write("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)", ("REV-" + uuid.uuid4().hex[:10], selected_rid, decision, chosen_mdm, issue, root_cause, notes, now_utc()))
                event_decision = "HUMAN_MATCH" if decision == "LINK_EXISTING" else decision
                write("INSERT INTO match_events VALUES (?,?,?,?,?,?)", ("MATCH-" + uuid.uuid4().hex[:10], selected_rid, event_decision, chosen_mdm if decision == "LINK_EXISTING" else "", json.dumps({"reviewed_by_human": True, "issue_field": issue, "reviewer_notes": notes}), now_utc()))
                write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)", ("FDB-" + uuid.uuid4().hex[:10], selected_rid, issue, root_cause or "Human reviewer resolved an automated matching exception.", "Review the field extraction, dictionary alias or deterministic matching rule; test before release.", f"Add {selected_rid} and similar cases to regression tests.", now_utc()))
                st.success("Human decision saved. Linked products proceed to QC; confirmed new products proceed to Product Creation.")
                st.rerun()

    st.divider()
    with st.expander("Exact matching gate"):
        st.markdown("- Brand, Model Number and Colour must all be present and exactly equal after approved dictionary standardization.\n- Exactly one matching MDM record is required for Auto Match.\n- Any missing field, any conflict or multiple exact candidates blocks Auto Match.\n- No candidate + complete identity values is only a Creation Candidate; a human must confirm that MDM search coverage is sufficient.\n- Optional features are not identity gates.")

# ============================== PRODUCT CREATION =============================
elif page == "Product Creation":
    hero("PHASE 4", "Product Creation", "Create a complete new MDM Master Record only after translation is verified and the absence of an existing product has been confirmed.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%'")
    pending = masters[masters.status == "Pending Approval"]
    approved = masters[masters.status.isin(["Approved", "Ready for Use", "Ready for Use with Warnings"]) ]
    metrics([("Approved products", len(approved), "Existing approved MDM Master Records."), ("Pending approval", len(pending), "New product drafts awaiting approval."), ("Required identity fields", "3", "Brand, Model Number and Colour.")])
    raw = read_df("SELECT * FROM raw_records WHERE translation_status='Verified' ORDER BY captured_at DESC")
    choices = ["Manual entry"] + raw.record_id.tolist()
    selection = st.selectbox("Start from a Translation-Verified incoming record", choices, format_func=lambda v: "Manual entry" if v == "Manual entry" else f"{raw.loc[raw.record_id == v, 'product_name'].iloc[0] or v} · {v}")
    src = raw_dict(one("SELECT * FROM raw_records WHERE record_id=?", (selection,))) if selection != "Manual entry" else None
    creation_route = one("SELECT decision FROM match_events WHERE record_id=? ORDER BY created_at DESC LIMIT 1", (selection,)) if src else None
    creation_route_ok = bool(creation_route and creation_route["decision"] in {"PRODUCT_CREATION_CANDIDATE", "SEND_TO_CREATION"}) if src else True
    if src:
        if not creation_route_ok:
            st.warning("This record has not yet been confirmed for Product Creation. Complete Matching review first.")
        else:
            st.caption("Matching has routed this verified source record to Product Creation. Confirm its complete MDM attributes before submitting a draft.")
        st.caption("Verified English values are prefilled. Confirm the source evidence before submitting a draft.")
    with st.form("create_product"):
        c1, c2 = st.columns(2)
        with c1:
            pname = st.text_input("Product Name *", value=src["product_name"] if src else "")
            brand = st.text_input("Brand *", value=src["brand"] if src else "")
            model = st.text_input("Model Number *", value=src["model_number"] if src else "")
        with c2:
            colour = st.text_input("Colour *", value=src["colour"] if src else "")
            ptype = st.selectbox("Product Type", ["Electric Toothbrush", "Replacement Brush Head", "Accessory", "Promotional Gift"])
            source_url = st.text_input("Primary Source URL *", value=src["source_url"] if src else "")
        st.markdown("**Product features**")
        a, b, c = st.columns(3)
        with a:
            tech = st.selectbox("Brushing Technology", ["Not Disclosed", "Sonic", "Oscillating-Rotating", "Other"], index=0 if not src else ( ["Not Disclosed", "Sonic", "Oscillating-Rotating", "Other"].index(src.get("technology")) if src.get("technology") in ["Not Disclosed", "Sonic", "Oscillating-Rotating", "Other"] else 0))
            rechargeable = st.selectbox("Rechargeable", ["Not Disclosed", "Yes", "No"])
        with b:
            battery = st.selectbox("Battery Type", ["Not Disclosed", "Lithium-ion", "Other"])
            charging = st.selectbox("Charging Interface", ["Not Disclosed", "USB-C", "USB-A", "Charging Base/Stand", "Other"])
        with c:
            modes = st.text_input("Cleaning Modes", value=src.get("cleaning_modes", "") if src else "", placeholder="Daily Clean; Sensitive")
            rate = st.text_input("Movement Rate (movements/min)", value=src.get("movement_rate", "Not Disclosed") if src else "Not Disclosed")
        evidence = st.text_area("Verification notes *", placeholder="Confirm where Brand, Model Number, Colour and product features were verified.")
        submit = st.form_submit_button("Create MDM draft", type="primary", use_container_width=True)
    if submit:
        missing = [label for label, val in [("Product Name", pname), ("Brand", brand), ("Model Number", model), ("Colour", colour), ("Primary Source URL", source_url), ("Verification notes", evidence)] if not str(val or "").strip()]
        duplicate = read_df("SELECT mdm_id FROM masters WHERE lower(trim(brand))=? AND lower(trim(model_number))=? AND lower(trim(colour))=?", (norm(brand), norm(model), norm(colour))) if not missing else pd.DataFrame()
        if missing:
            st.error("Missing mandatory fields: " + ", ".join(missing))
        elif not source_url.startswith(("http://", "https://")):
            st.error("Enter a valid http(s) source URL.")
        elif not duplicate.empty:
            st.error("A Master Record with the same Brand + Model Number + Colour already exists. Return to Matching instead of creating a duplicate.")
        elif src and not creation_route_ok:
            st.error("This record has not been routed to Product Creation by Matching. Complete Matching review first.")
        else:
            mid = "MDM-" + uuid.uuid4().hex[:8].upper()
            write("INSERT INTO masters VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (mid, pname.strip(), brand.strip(), model.strip(), colour.strip(), ptype, tech, rechargeable, battery, modes.strip() or "Not Disclosed", charging, rate.strip() or "Not Disclosed", source_url.strip(), evidence.strip(), "Pending Approval", now_utc(), ""))
            write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)", ("FDB-" + uuid.uuid4().hex[:10], selection if src else mid, "Product Creation", "New MDM draft submitted for human approval.", "Validate identity attributes, source evidence, standard values and possible duplicates before approval.", "Run Product Data QC after approval.", now_utc()))
            st.success(f"Draft created: {mid}. It is Pending Approval and is not yet Ready for Use.")
            st.rerun()
    st.divider(); st.subheader("Approval queue")
    pending = read_df("SELECT * FROM masters WHERE status='Pending Approval' ORDER BY created_at DESC")
    if pending.empty:
        st.caption("No new MDM drafts are waiting for approval.")
    else:
        st.dataframe(pending[["mdm_id", "product_name", "brand", "model_number", "colour", "status", "created_at"]], use_container_width=True, hide_index=True)
        mid = st.selectbox("Select draft", pending.mdm_id.tolist())
        confirm = st.checkbox("I have checked the identity fields and source evidence.")
        if st.button("Approve into MDM", type="primary", disabled=not confirm):
            write("UPDATE masters SET status='Approved',approved_at=? WHERE mdm_id=?", (now_utc(), mid))
            st.success(f"{mid} approved. Run Post-Matching QC before business use."); st.rerun()

# ============================== QC & INSIGHTS ================================
elif page == "QC & Insights":
    hero("PHASE 5", "QC & Insights", "Validate final MDM records and matching links. Feature gaps are reported as completeness warnings, not automatically as identity failures.")
    masters = read_df("SELECT * FROM masters WHERE COALESCE(status,'') NOT LIKE 'Archived%' ORDER BY mdm_id")
    linked_events = read_df("SELECT * FROM match_events WHERE decision IN ('AUTO_MATCH','HUMAN_MATCH') ORDER BY created_at DESC")
    feedback = read_df("SELECT * FROM feedback ORDER BY created_at DESC")
    latest_qc = read_df("SELECT * FROM qc_subject_results ORDER BY created_at DESC")
    pending_approvals = int((masters.status == "Pending Approval").sum()) if not masters.empty else 0
    metrics([
        ("MDM Masters", len(masters), "All current Master Records."),
        ("Linked incoming records", len(linked_events), "Auto-Matched and Human-Matched source observations."),
        ("Pending approvals", pending_approvals, "Not yet eligible for final QC."),
        ("QC results logged", len(latest_qc), "Record-level QC results saved in this workspace."),
    ])
    rules = pd.DataFrame([
        ["QC-01", "Match Result Validation", "Incoming Brand + Model + Colour exactly agrees with linked MDM ID", "Fail on any known mismatch or missing identity field"],
        ["QC-02", "Mandatory Attribute Validation", "Product Name, Brand, Model, Colour, Product Type and Source URL are populated", "Fail when a mandatory MDM attribute is blank"],
        ["QC-03", "Approved Value Standardization", "Brand, Colour and populated controlled features use approved dictionary values", "Fail / flag non-standard values for review"],
        ["QC-04", "Duplicate Master Detection", "No duplicate Brand + Model Number + Colour identity", "Flag potential duplicate Master Records"],
        ["QC-05", "Feature Completeness", "Optional feature coverage is measured for each MDM product", "Warning for blank / Not Disclosed optional features; not an identity failure"],
        ["QC-06", "Source & Audit Traceability", "Source URL and creation / matching evidence are retained", "Fail when required provenance is missing"],
        ["QC-07", "Product Relationship Integrity", "Related Brush Head / Accessory Item IDs exist and relationship types are valid", "Checked when relationships are configured; none are seeded in this demo"],
    ], columns=["Rule", "QC Control", "Expected Condition", "Exception Handling"])
    with st.expander("View QC rule catalogue", expanded=False):
        st.dataframe(rules, use_container_width=True, hide_index=True)
        st.caption("This is a portfolio QC design inspired by product-data governance capabilities; it is not represented as an exact Oracle out-of-the-box checklist.")

    tab_dashboard, tab_run, tab_audit = st.tabs(["Data Quality Dashboard", "Run QC", "Auto Match Sample Audit"])
    with tab_dashboard:
        eligible = masters[masters.status.isin(["Approved", "Ready for Use", "Ready for Use with Warnings", "QC Failed"])].copy()
        if eligible.empty:
            st.info("No approved MDM records are ready for post-matching QC yet.")
        else:
            feature_stats = []
            for key, label in FEATURE_FIELDS:
                present = int(eligible[key].apply(is_captured).sum())
                missing = len(eligible) - present
                feature_stats.append({"Feature": label, "Complete": present, "Missing / Not Disclosed": missing, "Completeness %": round(present / len(eligible) * 100, 1) if len(eligible) else 0})
            feature_df = pd.DataFrame(feature_stats)
            identity_stats = []
            for key, label in IDENTITY_FIELDS:
                present = int(eligible[key].apply(is_captured).sum())
                identity_stats.append({"Identity Field": label, "Complete": present, "Missing": len(eligible)-present, "Completeness %": round(present/len(eligible)*100,1) if len(eligible) else 0})
            identity_df = pd.DataFrame(identity_stats)
            status_counts = eligible.status.value_counts()
            metrics([
                ("Approved / QC scope", len(eligible), "Approved or previously checked MDM products."),
                ("QC Failed", int(status_counts.get("QC Failed", 0)), "Records with blocking quality issues."),
                ("Ready for Use", int(status_counts.get("Ready for Use", 0) + status_counts.get("Ready for Use with Warnings", 0)), "QC passed, possibly with optional feature warnings."),
                ("Avg. feature completeness", f"{feature_df['Completeness %'].mean():.0f}%", "Average coverage across the six optional features."),
            ])
            st.markdown("**A. Identity Attribute Validation**")
            st.dataframe(identity_df, use_container_width=True, hide_index=True)
            st.markdown("**B. Product Feature Completeness**")
            st.caption("These features enrich the MDM record. Missing optional values lower completeness but do not independently mean the product identity is wrong.")
            st.bar_chart(feature_df.set_index("Feature")[["Completeness %"]])
            st.dataframe(feature_df, use_container_width=True, hide_index=True)
            st.markdown("**C. Product-level Data Gaps**")
            gaps = []
            for _, r in eligible.iterrows():
                missing_id = [label for key, label in IDENTITY_FIELDS if not is_captured(r.get(key))]
                missing_features = [label for key, label in FEATURE_FIELDS if not is_captured(r.get(key))]
                if missing_id or missing_features:
                    gaps.append({"MDM ID": r.mdm_id, "Product": r.product_name, "Brand": r.brand, "Model Number": r.model_number,
                                 "Missing Identity Fields": ", ".join(missing_id) or "—", "Missing Features": ", ".join(missing_features) or "—", "QC Status": r.status})
            if gaps:
                st.dataframe(pd.DataFrame(gaps), use_container_width=True, hide_index=True)
            else:
                st.success("No missing identity or optional feature values were detected in the current MDM scope.")
            st.markdown("**D. Where are issues concentrated?**")
            brands = eligible.groupby("brand", dropna=False).size().reset_index(name="MDM Products").rename(columns={"brand": "Brand"})
            st.bar_chart(brands.set_index("Brand"))

    with tab_run:
        st.caption("Run checks on approved Masters and all Auto-Match / Human-Match links. Pending product drafts must first be approved.")
        if st.button("Run Post-Matching QC", type="primary", use_container_width=True):
            qc_id = "QC-" + uuid.uuid4().hex[:10].upper()
            master_scope = read_df("SELECT * FROM masters WHERE status IN ('Approved','Ready for Use','Ready for Use with Warnings','QC Failed')")
            dictionary_df = read_df("SELECT field_key,standard_value FROM term_dictionary WHERE status='Approved'")
            allowed_by_field = {k: {norm(v) for v in dictionary_df[dictionary_df.field_key == k].standard_value.tolist()} for k in dictionary_df.field_key.unique()}
            master_results = []
            for _, r in master_scope.iterrows():
                failures, warnings = [], []
                mandatory = {"Product Name": r.product_name, "Brand": r.brand, "Model Number": r.model_number, "Colour": r.colour, "Product Type": r.product_type, "Source URL": r.source_url}
                for label, value in mandatory.items():
                    if not is_captured(value): failures.append(f"Missing mandatory attribute: {label}")
                for fkey, label in [("brand", "Brand"), ("colour", "Colour")]:
                    allowed = allowed_by_field.get(fkey, set())
                    if is_captured(r.get(fkey)) and allowed and norm(r.get(fkey)) not in allowed:
                        failures.append(f"Non-approved standardized {label}: {r.get(fkey)}")
                for fkey, label in FEATURE_FIELDS:
                    value = str(r.get(fkey) or "").strip()
                    if not is_captured(value):
                        warnings.append(f"Optional feature not populated: {label}")
                    elif fkey in allowed_by_field and allowed_by_field[fkey] and fkey != "movement_rate":
                        values_to_check = split_feature_terms(value) if fkey == "cleaning_modes" else [value]
                        invalid_values = [v for v in values_to_check if norm(v) not in allowed_by_field[fkey]]
                        if invalid_values:
                            warnings.append(f"Feature value requires dictionary review: {label} = {', '.join(invalid_values)}")
                duplicates = master_scope[(master_scope.mdm_id != r.mdm_id) & (master_scope.brand.map(norm) == norm(r.brand)) & (master_scope.model_number.map(norm) == norm(r.model_number)) & (master_scope.colour.map(norm) == norm(r.colour))]
                if not duplicates.empty: failures.append("Potential duplicate Master identity: " + ", ".join(duplicates.mdm_id.tolist()))
                if not is_captured(r.source_url): failures.append("Source traceability missing")
                if not is_captured(r.creation_notes): failures.append("Creation / verification evidence notes missing")
                # Validate configured relationships when the project has any; no relation is not an error for every product.
                rels = read_df("SELECT * FROM product_relationships WHERE source_mdm_id=? OR target_mdm_id=?", (r.mdm_id, r.mdm_id))
                allowed_relationship_types = {"Compatible With", "Includes", "Replacement For", "Promotional Gift"}
                for _, rel in rels.iterrows():
                    source_exists = one("SELECT mdm_id FROM masters WHERE mdm_id=?", (rel.source_mdm_id,)) is not None
                    target_exists = one("SELECT mdm_id FROM masters WHERE mdm_id=?", (rel.target_mdm_id,)) is not None
                    if not source_exists or not target_exists:
                        failures.append(f"Relationship {rel.relationship_id} points to a missing MDM Item ID")
                    if rel.relationship_type not in allowed_relationship_types:
                        failures.append(f"Relationship {rel.relationship_id} has an unsupported relationship type")
                    if rel.relationship_type in {"Compatible With", "Replacement For"} and not is_captured(rel.evidence_url):
                        warnings.append(f"Relationship {rel.relationship_id} has no supporting evidence URL")
                status = "Fail" if failures else ("Pass with Warnings" if warnings else "Pass")
                master_results.append({"Subject Type": "MDM Master", "Subject ID": r.mdm_id, "MDM ID": r.mdm_id, "Product": r.product_name,
                                       "Status": status, "Failures": "; ".join(failures), "Warnings": "; ".join(warnings)})
                new_status = "QC Failed" if failures else ("Ready for Use with Warnings" if warnings else "Ready for Use")
                write("UPDATE masters SET status=? WHERE mdm_id=?", (new_status, r.mdm_id))
                write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)", ("QCR-" + uuid.uuid4().hex[:10], qc_id, "MDM Master", r.mdm_id, r.mdm_id, status, json.dumps({"failures": failures, "warnings": warnings}, ensure_ascii=False), now_utc()))

            # Validate each matched incoming source observation against its linked Master.
            link_results = []
            links = read_df("SELECT me.* FROM match_events me JOIN raw_records rr ON rr.record_id=me.record_id WHERE me.decision IN ('AUTO_MATCH','HUMAN_MATCH') AND COALESCE(rr.translation_status,'') NOT LIKE 'Archived%'")
            for _, ev in links.iterrows():
                src = one("SELECT * FROM raw_records WHERE record_id=?", (ev.record_id,))
                master = one("SELECT * FROM masters WHERE mdm_id=?", (ev.mdm_id,))
                failures, warnings = [], []
                if not src or not master:
                    failures.append("Incoming record or linked MDM Master could not be found")
                else:
                    for key, label in [("brand", "Brand"), ("model_number", "Model Number"), ("colour", "Colour")]:
                        if not is_captured(src.get(key)) or not is_captured(master.get(key)):
                            failures.append(f"{label} missing on source or Master")
                        elif norm(src.get(key)) != norm(master.get(key)):
                            failures.append(f"{label} mismatch between source and MDM Master")
                    if src.get("translation_status") != "Verified": failures.append("Source record is not Translation Verified")
                    if not is_captured(src.get("source_url")) or not is_captured(src.get("retailer") or src.get("source_name")):
                        failures.append("Source provenance is incomplete")
                status = "Fail" if failures else "Pass"
                link_results.append({"Subject Type": "Matched Source Link", "Subject ID": ev.record_id, "MDM ID": ev.mdm_id, "Product": master.get("product_name") if master else "",
                                     "Status": status, "Failures": "; ".join(failures), "Warnings": "; ".join(warnings)})
                write("INSERT INTO qc_subject_results VALUES (?,?,?,?,?,?,?,?)", ("QCR-" + uuid.uuid4().hex[:10], qc_id, "Matched Source Link", ev.record_id, ev.mdm_id, status, json.dumps({"failures": failures, "warnings": warnings}, ensure_ascii=False), now_utc()))
            all_results = master_results + link_results
            result_df = pd.DataFrame(all_results)
            write("INSERT INTO qc_runs VALUES (?,?,?)", (qc_id, result_df.to_json(orient="records"), now_utc()))
            st.session_state["last_qc_id"] = qc_id
            st.session_state["last_qc_results"] = result_df
            st.success(f"QC completed: {len(master_results)} MDM masters and {len(link_results)} matched source links checked.")
        result_df = st.session_state.get("last_qc_results")
        if result_df is not None:
            c1, c2, c3 = st.columns(3)
            c1.metric("Subjects checked", len(result_df))
            c2.metric("Pass / Warnings", int(result_df.Status.isin(["Pass", "Pass with Warnings"]).sum()))
            c3.metric("Failed", int((result_df.Status == "Fail").sum()))
            st.dataframe(result_df, use_container_width=True, hide_index=True)
        else:
            st.info("Run Post-Matching QC to generate record-level results.")

    with tab_audit:
        st.caption("Illustrative sample audit only. The 8/10 example is synthetic and is not a measured AI accuracy result.")
        audit = pd.DataFrame([
            ["AUD-001", "RAW-A01", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-002", "RAW-A02", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-003", "RAW-A03", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-004", "RAW-A04", "Fail", "Model Number", "Suffix removed during normalization", "Over-aggressive suffix normalization"],
            ["AUD-005", "RAW-A05", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-006", "RAW-A06", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-007", "RAW-A07", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-008", "RAW-A08", "Pass", "", "Identity fields verified", "No issue"],
            ["AUD-009", "RAW-A09", "Fail", "Colour", "Image treated as confirmed colour evidence", "Image evidence given too much weight"],
            ["AUD-010", "RAW-A10", "Pass", "", "Identity fields verified", "No issue"],
        ], columns=["Audit ID", "Incoming Record", "Result", "Incorrect Field", "Finding", "Root Cause"])
        c = st.columns(3); c[0].metric("Sample size", 10); c[1].metric("Correct", 8); c[2].metric("Incorrect", 2)
        st.progress(0.8); st.dataframe(audit, use_container_width=True, hide_index=True)
        failed = audit[audit.Result == "Fail"]
        selected_audit = st.selectbox("Investigate sample error", failed["Audit ID"].tolist())
        item = failed[failed["Audit ID"] == selected_audit].iloc[0]
        suggested = ("Preserve the complete Model Number including suffixes; never remove suffixes without an approved policy." if item["Incorrect Field"] == "Model Number" else "Treat image colour only as supporting evidence. Require an explicit source-stated colour mapping before confirming Colour.")
        with st.form("audit_feedback"):
            cause = st.text_area("Confirmed root cause", value=item["Root Cause"])
            action = st.text_area("Proposed prompt / rule improvement", value=suggested)
            regression = st.text_area("Regression test to add", value="Add this scenario and a related edge case to the matching regression set.")
            save_audit = st.form_submit_button("Save audit finding")
        if save_audit:
            if cause.strip() and action.strip() and regression.strip():
                write("INSERT INTO feedback VALUES (?,?,?,?,?,?,?)", ("FDB-" + uuid.uuid4().hex[:10], item["Incoming Record"], item["Incorrect Field"], cause.strip(), action.strip(), regression.strip(), now_utc()))
                st.success("Audit finding saved to the controlled improvement backlog.")
            else: st.error("Complete all audit fields before saving.")
        improvements = read_df("SELECT related_id,issue_field,root_cause,corrective_action,regression_test,created_at FROM feedback ORDER BY created_at DESC")
        if not improvements.empty:
            with st.expander(f"View improvement backlog ({len(improvements)} items)"):
                st.dataframe(improvements, use_container_width=True, hide_index=True)

# ============================== READY FOR USE ================================
elif page == "Ready for Use":
    hero("PHASE 6", "Ready for Use", "MDM Master Records that have passed mandatory QC checks. Optional feature gaps may remain visible as accepted warnings.")
    ready = read_df("SELECT * FROM masters WHERE status IN ('Ready for Use','Ready for Use with Warnings') ORDER BY brand,model_number")
    failed = read_df("SELECT * FROM masters WHERE status='QC Failed' ORDER BY brand,model_number")
    metrics([
        ("Ready for Use", int((ready.status == "Ready for Use").sum()) if not ready.empty else 0, "No blocking QC failures."),
        ("Ready with warnings", int((ready.status == "Ready for Use with Warnings").sum()) if not ready.empty else 0, "Optional feature or non-blocking quality warnings."),
        ("QC Failed", len(failed), "Must be corrected and rechecked."),
    ])
    st.markdown("**Approved MDM data available for business applications**")
    if ready.empty:
        st.info("No records have passed QC yet. Approve a product and run QC first.")
    else:
        display = ready[["mdm_id","product_name","brand","model_number","colour","product_type","status"]].copy()
        display.columns = ["MDM ID","Product Name","Brand","Model Number","Colour","Product Type","Readiness"]
        st.dataframe(display, use_container_width=True, hide_index=True)
        csv_data = ready.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Export Ready-for-Use Master Data (CSV)", data=csv_data, file_name="ready_for_use_mdm_products.csv", mime="text/csv")
    if not failed.empty:
        with st.expander(f"QC Failed records ({len(failed)})"):
            st.dataframe(failed[["mdm_id","product_name","brand","model_number","colour","status"]], use_container_width=True, hide_index=True)
    st.info("This section represents the approved data output layer. A future production implementation could connect this dataset to Power BI, APIs and downstream business applications.")

st.divider()
st.caption("Portfolio prototype · Local SQLite demo database · Synthetic example records and retailer search links · Live crawling depends on source permissions and website behavior · Not a production MDM.")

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
