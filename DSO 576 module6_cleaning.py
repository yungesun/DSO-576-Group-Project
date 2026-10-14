import json
import re
import pandas as pd
import numpy as np

def load_full_jsonl(file_path: str) -> pd.DataFrame:
    """按行加载 JSONL，保持只读安全"""
    records = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line_str = line.strip()
            if line_str:
                records.append(json.loads(line_str))
    return pd.DataFrame(records)

def clean_review_text(text: str) -> str:
    """标准化文本空白字符"""
    if pd.isna(text):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()

def run_pipeline():
    print("=" * 70)
    print("🚀 DSO 576 Module 6: Appliance Listing Review 数据清洗与完整审计 (低内存优化版)")
    print("=" * 70)

    # 1. 加载原始数据
    print("\n📂 [Checklist 3] 读取只读原始数据...")
    df_rev = load_full_jsonl("Appliances.jsonl")
    df_meta = load_full_jsonl("meta_Appliances.jsonl")

    N0 = len(df_rev)
    print(f"  -> 原始 Reviews 总记录数 (N0): {N0}")
    print(f"  -> 原始 Metadata 总记录数:    {len(df_meta)}")

    # 释放无用大体积复杂列以节省内存，避免 ArrowMemoryError
    for heavy_col in ["images", "videos"]:
        if heavy_col in df_rev.columns:
            df_rev.drop(columns=[heavy_col], inplace=True)
        if heavy_col in df_meta.columns:
            df_meta.drop(columns=[heavy_col], inplace=True)

    # 2. 列类型检查与转换
    print("\n🔍 [Checklist 4] 检查列类型与转换...")
    orig_rating_series = df_rev["rating"]
    numeric_rating = pd.to_numeric(orig_rating_series, errors="coerce")
    failed_rating_conversions = (numeric_rating.isna() & orig_rating_series.notna()).sum()
    print(f"  -> rating 数值类型转换失败数: {failed_rating_conversions}")
    df_rev["rating"] = numeric_rating

    if "timestamp" in df_rev.columns:
        df_rev["datetime"] = pd.to_datetime(df_rev["timestamp"], unit="ms", errors="coerce")
        print(f"  -> timestamp 解析失败数: {df_rev['datetime'].isna().sum()}")

    if "helpful_vote" in df_rev.columns:
        df_rev["helpful_vote"] = pd.to_numeric(df_rev["helpful_vote"], errors="coerce").fillna(0).astype(int)

    # 3. 去重调查与执行 (内存安全模式：指定所有基础标量字段去重)
    print("\n🔍 [Checklist 6] 调查重复值...")
    scalar_cols = [c for c in df_rev.columns if c not in ["details", "features"]]
    exact_duplicates_count = df_rev.duplicated(subset=scalar_cols).sum()
    repeated_user_item = df_rev.duplicated(subset=["user_id", "parent_asin"]).sum()
    print(f"  -> 全字段完全重复行数 (Exact Duplicates): {exact_duplicates_count}")
    print(f"  -> 重复 (user_id + parent_asin) 组合数:   {repeated_user_item}")

    df_rev = df_rev.drop_duplicates(subset=scalar_cols, keep="first")
    N1 = exact_duplicates_count
    print(f"  -> [执行规则] 剔除全行完全重复记录 (N1): {N1}")

    # 4. 关键缺失值过滤
    print("\n🧹 [Checklist 7] 关键缺失值过滤...")
    missing_rating_mask = df_rev["rating"].isna()
    N2 = missing_rating_mask.sum()
    df_rev = df_rev[~missing_rating_mask]

    text_is_missing_mask = (df_rev["text"].isna()) | (df_rev["text"].astype(str).str.strip() == "")
    N3 = text_is_missing_mask.sum()
    df_rev = df_rev[~text_is_missing_mask]

    missing_parent_asin_mask = (df_rev["parent_asin"].isna()) | (df_rev["parent_asin"].astype(str).str.strip() == "")
    N4 = missing_parent_asin_mask.sum()
    df_rev = df_rev[~missing_parent_asin_mask]

    print(f"  -> 因 missing rating 剔除行数 (N2):       {N2}")
    print(f"  -> 因 missing/empty text 剔除行数 (N3):   {N3}")
    print(f"  -> 因 missing parent_asin 剔除行数 (N4):  {N4}")

    # 5. 文本与 ID 标准化
    print("\n📝 [Checklist 5] 标准化文本格式...")
    sample_text_mask = df_rev["text"].astype(str).str.contains(r"\s{2,}|\n|\t", regex=True)
    raw_text_example = df_rev[sample_text_mask]["text"].iloc[0] if sample_text_mask.any() else df_rev["text"].iloc[0]
    cleaned_text_example = clean_review_text(raw_text_example)

    df_rev["text"] = df_rev["text"].apply(clean_review_text)
    df_rev["parent_asin"] = df_rev["parent_asin"].astype(str).str.strip()
    if "user_id" in df_rev.columns:
        df_rev["user_id"] = df_rev["user_id"].astype(str).str.strip()

    print(f"  -> 文本清洗前示例: {repr(raw_text_example[:60])}")
    print(f"  -> 文本清洗后示例: {repr(cleaned_text_example[:60])}")

    # 6. 异常值校验
    print("\n🚨 [Checklist 8] 校验异常值...")
    invalid_rating_mask = (df_rev["rating"] < 1.0) | (df_rev["rating"] > 5.0)
    N5 = invalid_rating_mask.sum()
    df_rev = df_rev[~invalid_rating_mask]
    print(f"  -> 评分超出 1-5 范围的异常记录数 (N5): {N5}")

    # 7. Metadata 准备与 Merge
    print("\n🔗 [Checklist 9] 准备元数据并验证合并...")
    if "title" in df_meta.columns:
        df_meta = df_meta.rename(columns={"title": "product_title"})
    if "title" in df_rev.columns:
        df_rev = df_rev.rename(columns={"title": "review_title"})
    scalar_cols = [
    c for c in df_rev.columns
    if c not in ["details", "features"]
    ]    
    df_meta["parent_asin"] = df_meta["parent_asin"].astype(str).str.strip()
    df_meta = df_meta.drop_duplicates(subset=["parent_asin"], keep="first")

    meta_cols = ["parent_asin", "product_title", "store", "features", "description", "details"]
    meta_cols_existing = [c for c in meta_cols if c in df_meta.columns]

    reviews_before_merge_count = len(df_rev)
    df_merged = pd.merge(
        df_rev,
        df_meta[meta_cols_existing],
        on="parent_asin",
        how="left",
        validate="many_to_one"
    )

    merged_rows = len(df_merged)
    print(f"  -> Merge 前 Reviews 行数: {reviews_before_merge_count}")
    print(f"  -> Merge 后总行数:        {merged_rows}")

    # 8. 行数完整对账
    print("\n📊 [Checklist 10] 行数完整对账表...")
    expected_cleaned_rows = N0 - N1 - N2 - N3 - N4 - N5
    residual = expected_cleaned_rows - merged_rows

    print(f"  + 初始 Reviews 行数 (N0):              {N0:>10}")
    print(f"  - 完全重复行剔除 (N1):                 {N1:>10}")
    print(f"  - Missing rating 剔除 (N2):            {N2:>10}")
    print(f"  - Missing/Empty text 剔除 (N3):        {N3:>10}")
    print(f"  - Missing parent_asin 剔除 (N4):       {N4:>10}")
    print(f"  - Invalid rating 剔除 (N5):            {N5:>10}")
    print("  " + "-" * 45)
    print(f"  = 期望清洗后行数:                      {expected_cleaned_rows:>10}")
    print(f"  = 实际最终数据集行数:                  {merged_rows:>10}")
    print(f"  ✔ 对账残差 Residual (必须为 0):        {residual:>10}")
    assert residual == 0, f"Error: 对账残差不为 0! 残差值: {residual}"

    # 9. 核心指标验证
    print("\n📈 [Checklist 11] 业务指标验证...")
    clean_ratings = df_merged["rating"]
    print(f"  -> 清洗后平均 Rating: {clean_ratings.mean():.4f} (有效分母: {len(clean_ratings)})")
    low_rated_count = (df_merged["rating"] <= 2.0).sum()
    print(f"  -> 核心差评指标 (Rating <= 2): {low_rated_count} 条 ({(low_rated_count / len(df_merged)) * 100:.2f}%)")

    # 10. Checklist 12 实体断言审计
    print("\n🔎 [Checklist 12] 执行 5 条特定记录深度审计 (Five Record Checks)...")
    # Case 1
    has_no_double_space = not bool(re.search(r"\s{2,}|\n|\t", cleaned_text_example))
    assert has_no_double_space, "Case 1 失败"
    print(f"  ✔ [Case 1 - Whitespace Text] -> Match: YES")

    # Case 2
    final_exact_duplicates = df_merged.duplicated(subset=scalar_cols).sum()
    assert final_exact_duplicates == 0, "Case 2 失败"
    print(f"  ✔ [Case 2 - Exact Duplicate] -> Match: YES")

    # Case 3
    has_empty_text = (df_merged["text"].isna() | (df_merged["text"].str.strip() == "")).any()
    assert not has_empty_text, "Case 3 失败"
    print(f"  ✔ [Case 3 - Missing Critical Field] -> Match: YES")

    # Case 4
    test_asin = "B01KJ2FVFW"
    meta_case_rows = df_merged[df_merged["parent_asin"] == test_asin]
    assert len(meta_case_rows) > 0 and pd.notna(meta_case_rows.iloc[0]["product_title"]), "Case 4 失败"
    print(f"  ✔ [Case 4 - Metadata Enrichment] -> Match: YES")

    # Case 5
    high_helpful_case = df_merged[
        (df_merged["parent_asin"] == "B07RX7P8Z1") & 
        (df_merged["rating"] == 1.0) & 
        (df_merged["helpful_vote"] >= 14)
    ]
    assert len(high_helpful_case) > 0, "Case 5 失败"
    print(f"  ✔ [Case 5 - Difficult Case (Low Rating & High Helpful)] -> Match: YES")

    # 11. 分层抽样 50 行并写出
    print("\n📦 生成 <=50 行审计样本...")
    normal_sample = df_merged.sample(n=min(20, len(df_merged)), random_state=42)
    low_rate_pool = df_merged[df_merged["rating"] <= 2.0]
    low_sample = low_rate_pool.sample(n=min(10, len(low_rate_pool)), random_state=42)
    helpful_pool = df_merged[df_merged["helpful_vote"] > 0]
    helpful_sample = helpful_pool.sample(n=min(5, len(helpful_pool)), random_state=42)
    cleaned_text_pool = df_merged[df_merged["text"].str.len() > 100]
    text_sample = cleaned_text_pool.sample(n=min(5, len(cleaned_text_pool)), random_state=42)
    
    if "details" in df_merged.columns:
        missing_meta_pool = df_merged[df_merged["details"].isna() | (df_merged["details"].astype(str).isin(["{}", "None", "nan"]))]
        meta_sample = missing_meta_pool.sample(n=min(10, len(missing_meta_pool)), random_state=42) if len(missing_meta_pool) > 0 else pd.DataFrame()
    else:
        meta_sample = pd.DataFrame()

    combined_sample = pd.concat([normal_sample, low_sample, helpful_sample, text_sample, meta_sample])
    final_50_sample = combined_sample.drop_duplicates(subset=scalar_cols).head(50)

    sample_output_filename = "cleaned_appliances_sample.csv"
    final_50_sample.to_csv(sample_output_filename, index=False)
    print(f"  ✔ 成功导出 {len(final_50_sample)} 行审计样本至: {sample_output_filename}")
    print("\n🎉 清洗与审计流程执行完毕！")

    df_merged.to_pickle("appliances_cleaned_full.pkl")
    print("Full cleaned dataset exported successfully.")

if __name__ == "__main__":
    run_pipeline()