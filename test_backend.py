"""
Acceptance verification script for DSO 576 Phase 2.
Runs out-of-the-box using the committed sample dataset.
"""
from pathlib import Path
from src.backend_analysis import load_cleaned_data, filter_reviews, get_prioritized_products, get_listing_evidence

def test_pipeline_on_sample():
    # 1. 优先读取完整数据，不存在则自动回退到 committed sample
    data_path = "appliances_cleaned_full.pkl" if Path("appliances_cleaned_full.pkl").exists() else "cleaned_appliances_sample.csv"
    print(f"Running verification with: {data_path}")
    
    df = load_cleaned_data(data_path)
    assert not df.empty, "Dataset should not be empty"

    # 2. 验证过滤逻辑
    filtered_df = filter_reviews(df, concern="Dimensions", max_rating=2.0, verified_only=True)
    assert isinstance(filtered_df, type(df))

    # 3. 验证优先级排序表
    table = get_prioritized_products(df, filtered_df, top_n=5)
    assert "Avg ★" in table.columns
    assert "Matches" in table.columns

    # 4. 验证详情展示（即使没有结构化数据也不能崩溃）
    if not table.empty:
        sample_asin = table.iloc[0]["parent_asin"]
        evidence = get_listing_evidence(df, sample_asin, active_concern="Dimensions", filtered_df=filtered_df)
        assert "listing_says" in evidence
        assert "customers_say" in evidence

    print("✔ All acceptance checks passed successfully!")

if __name__ == "__main__":
    test_pipeline_on_sample()