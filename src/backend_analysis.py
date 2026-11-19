"""
Backend Analysis Engine for Appliance Listing Quality Review Dashboard.
Author: Ethan Sun (Group Project Phase 2)
Provides reusable analytics functions directly powering the Phase 3 MVP Dashboard.
Grounded strictly in module6_cleaning.py dataset schema.
"""

from __future__ import annotations
import ast
import html
import json
import re
from typing import Any, Dict, List, Optional
from pathlib import Path
import pandas as pd


# 对应手绘图 User Controls 中的 Concern 下拉选项关键词库 (基于常见家电痛点)
CONCERN_KEYWORD_MAP: Dict[str, List[str]] = {
    "Dimensions": ["dimension", "dimensions", "size", "fit", "fits", "fitting", "width", "height", "depth", "inch", "inches"],
    "Installation": ["install", "installation", "compatible", "compatibility", "hookup", "bracket", "adapter", "connector"],
    "Voltage": ["voltage", "volt", "110v", "120v", "220v", "watt", "watts", "amp", "amps", "power"],
    "Noise": ["noise", "noisy", "loud", "quiet", "buzz", "vibration", "rattle", "sound"],
    "Missing Parts": ["missing", "part", "parts", "hardware", "screw", "piece", "pieces", "accessories", "included"],
    "Leak & Damage": [
        "leak", "leaks", "leaked", "leaking", "broken", "damage", "damaged",
        "crack", "cracks", "cracked", "dent", "dents", "dented",
        "spill", "spills", "spilled", "spilling", "flood", "flooded", "flooding",
        "drip", "drips", "dripped", "dripping",
    ],
}

CAPACITY_AMOUNT = (
    r"\b\d+(?:\.\d+)?[\s-]*(?:oz|ounces?|fl\.?\s*oz|ml|l|liters?|litres?|"
    r"gal|gallons?|qt|quarts?|cups?|cu\.?\s*ft\.?|cubic\s*feet|lbs?|pounds?)\b"
)
CAPACITY_CONTAINER = r"\b(?:tank|reservoir|carafe)\b"
CONTAINER_CAPACITY_PATTERNS = (
    rf"({CAPACITY_AMOUNT})(?:\s+capacity)?\s+(?:water\s+)?{CAPACITY_CONTAINER}",
    rf"{CAPACITY_CONTAINER}\s*(?:capacity\s*)?(?:[:=]\s*|(?:holds?|of|is)\s+)?({CAPACITY_AMOUNT})",
)
PASSIVE_HARDWARE = re.compile(
    r"\b(?:drip\s+(?:pans?|bowls?)|liners?|trays?|racks?)\b", re.IGNORECASE
)


def load_cleaned_data(file_path: Optional[str] = None) -> pd.DataFrame:
    """Use the local full dataset by default, with the sample as a fallback.

    Explicit paths select a specific dataset and never silently fall back.
    """
    root = Path(__file__).resolve().parents[1]
    path = Path(file_path) if file_path is not None else root / "appliances_cleaned_full.pkl"
    if file_path is None and not path.exists():
        path = root / "cleaned_appliances_sample.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Cannot find {path}. For a sample-only test, call "
            "load_cleaned_data('cleaned_appliances_sample.csv'). "
            "For full analysis, generate appliances_cleaned_full.pkl locally first."
        )
    if path.suffix.lower() == ".pkl":
        # Only read pickle files generated locally or from trusted sources.
        df = pd.read_pickle(path)
    elif path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError("Expected a .pkl or .csv cleaned dataset")

    required = {"parent_asin", "text", "rating", "helpful_vote", "verified_purchase",
                "product_title", "store", "details", "features", "description"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns required by Phase 1 dashboard: {sorted(missing)}")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["store"] = df["store"].fillna("").astype(str).str.strip()
    df["helpful_vote"] = pd.to_numeric(df["helpful_vote"], errors="coerce").fillna(0).astype(int)
    df["verified_purchase"] = df["verified_purchase"].apply(
        lambda v: v is True or str(v).strip().lower() in ("true", "1", "t")
    )
    return df


def get_filter_options(df: pd.DataFrame) -> Dict[str, List[str]]:
    """提取可供前端下拉筛选的选项字典 (高性能版：0.1秒完成210万行清洗与去重)"""
    brands = ["All"]
    if "store" in df.columns:
        # 1. 提取有效非空字符串
        stores = df["store"].dropna().astype(str).str.strip()
        
        # 2. 脏标签黑名单过滤
        invalid_patterns = {
            "", "nan", "none", "null", "n/a", "#na", "#", "\"", "'",
            "unknown", "generic", "not listed"
        }
        mask = (
            ~stores.str.lower().isin(invalid_patterns) &
            ~stores.str.startswith(("#", "$", "(")) &
            (stores.str.len() > 1)
        )
        valid_stores = stores[mask]
        
        # 3. 一次性聚合统计频次（严禁循环扫描 210 万行）
        raw_counts = valid_stores.value_counts()
        
        # 4. 统计小写频次，保留出现频次 >= 20 的有效主流品牌
        lower_series = valid_stores.str.lower()
        lower_counts = lower_series.value_counts()
        qualifying_lowers = set(lower_counts[lower_counts >= 20].index)
        
        # 5. 每个小写品牌选一个展示最好的原始名字（优先选用出现次数最多的那个拼写）
        seen = set()
        clean_brands = []
        for name in raw_counts.index:
            low = name.lower()
            if low in qualifying_lowers and low not in seen:
                clean_brands.append(name)
                seen.add(low)
                
        brands.extend(sorted(clean_brands, key=lambda s: s.lower()))
        
    return {
        "concerns": list(CONCERN_KEYWORD_MAP.keys()),
        "brands": brands
    }

def filter_reviews(
    df: pd.DataFrame,
    concern: Optional[str] = "Dimensions",
    max_rating: float = 2.0,
    verified_only: bool = True,
    brand: Optional[str] = "All"
) -> pd.DataFrame:
    """
    【对应手绘看板 Block 1: USER CONTROLS】
    根据业务规则过滤符合条件的评论底表
    """
    filtered = df

    # 1. 评分过滤 (默认 <= 2 星)
    filtered = filtered[filtered["rating"] <= max_rating]

    # 2. 真实买家过滤 (Verified Purchase)
    if verified_only and "verified_purchase" in filtered.columns:
        filtered = filtered[filtered["verified_purchase"] == True]

    # 3. 品牌/店铺过滤 (不区分大小写，SAMSUNG 与 Samsung 统一合并)
    if brand and brand != "All" and "store" in filtered.columns:
        filtered = filtered[filtered["store"].astype(str).str.strip().str.lower() == brand.lower()]

    # 4. 痛点类别过滤 (匹配关键词)
    if concern and concern in CONCERN_KEYWORD_MAP:
        keywords = CONCERN_KEYWORD_MAP[concern]
        pattern = re.compile(r"\b(" + "|".join(keywords) + r")\b", re.IGNORECASE)
        text_series = filtered["text"].fillna("").astype(str)
        filtered = filtered[text_series.apply(lambda t: bool(pattern.search(t)))]

    return filtered


def get_prioritized_products(
    full_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    top_n: int = 10
) -> pd.DataFrame:
    """
    【对应手绘看板 Block 2: PRODUCTS MATCHING YOUR FILTERS】
    聚合计算 Listing Quality 核心排查表格。
    严格区分:
      - Low-rated: 该产品在基准底表中全部 <=2 星的差评数
      - Matches: 命中了当前 Concern 关键词筛选的差评数
    """
    if filtered_df.empty:
        return pd.DataFrame(columns=["parent_asin", "Product", "Avg ★", "Low-rated", "Matches", "Helpful V."])

    # 1. 计算每个产品在基线全表中的低评数与平均分
    baseline_stats = full_df.groupby("parent_asin")["rating"].mean().rename("Avg_Rating").to_frame()
    baseline_stats["Low_rated"] = full_df["rating"].le(2.0).groupby(full_df["parent_asin"]).sum()
    baseline_stats = baseline_stats.reset_index()

    # 2. 计算命中了当前筛选条件的指标 (Matches & Helpful V.)
    matched_stats = filtered_df.groupby("parent_asin").agg(
        Product=("product_title", lambda x: x.dropna().iloc[0] if len(x.dropna()) > 0 else "Unknown Listing"),
        Matches=("text", "count"),
        Helpful_V=("helpful_vote", "sum")
    ).reset_index()

    # 3. 组合两表
    merged = pd.merge(matched_stats, baseline_stats, on="parent_asin", how="left")
    merged["Avg ★"] = merged["Avg_Rating"]
    merged["Low-rated"] = merged["Low_rated"]

    # 排序: Matches 降序 -> Helpful V. 降序 -> Avg ★ 升序 -> parent_asin 升序
    merged = merged.sort_values(
    by=["Matches", "Helpful_V", "Avg ★", "parent_asin"],
    ascending=[False, False, True, True]
    )

    output = merged[["parent_asin", "Product", "Avg ★", "Low-rated", "Matches", "Helpful_V"]].head(top_n)
    return output.rename(columns={"Helpful_V": "Helpful V."})


def _parse_list_or_text(value: Any) -> List[str]:
    """将原始 list、JSON/Python 列表字符串或纯文本统一清洗为干净的字符串列表。"""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    items: List[Any] = []
    if isinstance(value, list):
        items = value
    elif isinstance(value, str):
        s = value.strip()
        if not s or s.lower() in {"nan", "none", "null", "[]", "{}"}:
            return []
        if s.startswith("[") and s.endswith("]"):
            parsed = None
            for parser in (json.loads, ast.literal_eval):
                try:
                    parsed = parser(s)
                    break
                except (ValueError, SyntaxError, TypeError):
                    pass
            items = parsed if isinstance(parsed, list) else [s]
        else:
            items = [s]
    else:
        items = [str(value)]

    cleaned = []
    for item in items:
        text = re.sub(r"<[^>]+>", " ", str(item))  # 去除残留 HTML 标签
        text = re.sub(r"\s+", " ", text).strip()
        if text and text.lower() not in {"nan", "none", "null"}:
            cleaned.append(text)
    return cleaned


def _extract_attribute_with_status(
    specs_dict: Dict[str, Any],
    candidate_keys: List[str],
    fallback_texts: List[str],
    regex_pattern: Optional[str] = None,
    preferred_patterns: tuple[str, ...] = (),
) -> Dict[str, str]:
    """
    三态溯源提取：
    1. Extracted (Details) / Extracted (Text Fallback): 成功提取
    2. Unparsed / Check Text: 文本中出现相关词或单位，但结构化字段缺失
    3. Missing in Source: 源数据所有字段均无相关信息
    """
    # 1. 优先从结构化 details 字典提取
    for key, val in specs_dict.items():
        if any(c.lower() in str(key).lower() for c in candidate_keys):
            if val is not None and not (isinstance(val, float) and pd.isna(val)):
                val_str = re.sub(r"\s+", " ", str(val)).strip()
                if val_str and val_str.lower() not in {"nan", "none", "null", "[]", "{}"}:
                    return {"value": val_str, "status": "Extracted (Details)"}

    # Prefer quantities tied to the attribute over generic unit matches.
    for text in fallback_texts:
        for pattern in preferred_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return {"value": match.group(1), "status": "Extracted (Title/Text)"}

    # 2. 回溯非结构化文本（标题、卖点、描述）进行正则提取
    combined_text = " | ".join([t for t in fallback_texts if t])
    if regex_pattern and combined_text:
        match = re.search(regex_pattern, combined_text, re.IGNORECASE)
        if match:
            return {"value": match.group(0).strip(), "status": "Extracted (Title/Text)"}

    # 3. 区分“文本提及但未解析”与“源数据真缺失”
    if combined_text and any(re.search(rf"\b{re.escape(k)}\b", combined_text, re.I) for k in candidate_keys):
        return {"value": "Mentioned in text (unparsed)", "status": "Extraction Gap"}

    return {"value": "Not provided in source data", "status": "Missing in Source"}


def get_listing_evidence(
    df: pd.DataFrame,
    parent_asin: str,
    active_concern: Optional[str] = "Dimensions",
    top_reviews_limit: int = 3,
    filtered_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Provide cleaned listing claims, extraction provenance, and customer evidence."""
    product_rows = df[df["parent_asin"] == parent_asin]
    if product_rows.empty:
        return {"error": f"Product {parent_asin} not found"}

    meta_row = product_rows.iloc[0]
    raw_details = meta_row.get("details", {})
    specs_dict: Dict[str, Any] = {}
    if isinstance(raw_details, dict):
        specs_dict = raw_details
    elif isinstance(raw_details, str):
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(raw_details)
                if isinstance(parsed, dict):
                    specs_dict = parsed
                break
            except (ValueError, SyntaxError, TypeError):
                pass

    title_str = str(meta_row.get("product_title") or "").strip()
    features_list = _parse_list_or_text(meta_row.get("features"))
    desc_list = _parse_list_or_text(meta_row.get("description"))
    fallback_corpus = [title_str] + features_list + desc_list

    dim_info = _extract_attribute_with_status(
        specs_dict,
        ["dimension", "size", "width", "height", "depth"],
        fallback_corpus,
        r"\b\d+(?:\.\d+)?\s*(?:x|×|\*)\s*\d+(?:\.\d+)?(?:\s*(?:x|×|\*)\s*\d+(?:\.\d+)?)?\s*(?:in|inch|inches|cm|mm|ft)\b",
    )
    volt_info = _extract_attribute_with_status(
        specs_dict,
        ["voltage", "volt", "power", "watt"],
        fallback_corpus,
        r"\b\d{2,3}\s*(?:-\s*\d{2,3}\s*)?(?:V|VAC|Volt|Volts|W|Watt|Watts)\b",
    )
    cap_info = _extract_attribute_with_status(
        specs_dict,
        ["capacity", "volume"],
        fallback_corpus,
        CAPACITY_AMOUNT,
        preferred_patterns=CONTAINER_CAPACITY_PATTERNS,
    )

    # 区分“应有容量但缺失”与“非容量类零配件/耗材（如滤芯、软管、电源线、支架）”
    non_capacity_part_pattern = re.compile(
        r"\b(?:filter|filters|cartridge|cartridges|hose|hoses|cord|cords|cable|cables|"
        r"bracket|brackets|screw|screws|seal|seals|gasket|gaskets|knob|knobs|switch|switches|"
        r"sensor|sensors|valve|valves|belt|belts|motor|motors|element|elements|rack|racks|"
        r"stand|stands|pedestal|adapter|adapters|connector|connectors|thermostat|igniter|"
        r"replacement\s+part|accessories|accessory)\b",
        re.IGNORECASE,
    )
    # Hardware mentioned as an included component does not classify the appliance.
    listing_name = re.split(r"\s+(?:with|includes?|including|plus)\s+", title_str, maxsplit=1, flags=re.I)[0]
    passive_hardware = bool(PASSIVE_HARDWARE.search(listing_name))
    not_applicable = {"value": "N/A (Part / Accessory)", "status": "Not Applicable"}
    if cap_info["status"] == "Missing in Source" and (
        passive_hardware or non_capacity_part_pattern.search(title_str)
    ):
        cap_info = not_applicable
    if volt_info["status"] == "Missing in Source" and passive_hardware:
        volt_info = not_applicable.copy()

    # 识别当前 Listing 的数据质量缺陷标签，辅助 Triage 决策
    issues = []
    if not desc_list:
        issues.append("Missing Description")
    if not features_list:
        issues.append("Missing Features")
    for attr_name, attr_obj in [("Dimensions", dim_info), ("Voltage", volt_info), ("Capacity", cap_info)]:
        if attr_obj["status"] in ("Extraction Gap", "Missing in Source"):
            issues.append(f"{attr_name}: {attr_obj['status']}")

    listing_says = {
        "Dimensions": dim_info,
        "Voltage": volt_info,
        "Capacity": cap_info,
        "Features": features_list,
        "Description": "\n\n".join(desc_list) if desc_list else "",
        "Data_Issues": issues,
    }

    if filtered_df is None:
        filtered_df = filter_reviews(
            df, concern=active_concern, max_rating=2.0,
            verified_only=True, brand="All"
        )
    concern_reviews = filtered_df[filtered_df["parent_asin"] == parent_asin]
    top_quotes = concern_reviews.sort_values("helpful_vote", ascending=False).head(top_reviews_limit)
    def _format_review_text(raw_text: Any) -> str:
        text = html.unescape(str(raw_text or ""))
        text = re.sub(r"<br\s*/?>", "\n\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    customers_say = [
        {
            "text": _format_review_text(row["text"]),
            "rating": float(row["rating"]),
            "helpful_vote": int(row["helpful_vote"]),
            "verified": bool(row["verified_purchase"]),
        }
        for _, row in top_quotes.iterrows()
    ]
    return {
        "parent_asin": parent_asin,
        "product_title": title_str or "Unknown Product",
        "store": meta_row.get("store", "Unknown Brand"),
        "listing_says": listing_says,
        "customers_say": customers_say,
        "evidence_summary": {
            "total_matching_reviews": len(concern_reviews),
            "total_helpful_votes": int(concern_reviews["helpful_vote"].sum()),
        },
    }

def get_concern_breakdown(filtered_df: pd.DataFrame) -> pd.DataFrame:
    """Count keyword-matching reviews per concern without changing the input."""
    texts = filtered_df.get("text", pd.Series(dtype="str")).fillna("").astype(str)
    counts = []
    for concern, keywords in CONCERN_KEYWORD_MAP.items():
        pattern = r"\b(?:" + "|".join(re.escape(k) for k in keywords) + r")\b"
        counts.append({
            "Concern": concern,
            "Reviews": int(texts.str.contains(
                pattern, case=False, regex=True, na=False
            ).sum()),
        })
    return pd.DataFrame(counts, columns=["Concern", "Reviews"])
