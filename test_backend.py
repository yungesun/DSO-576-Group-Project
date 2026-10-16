from src.backend_analysis import (
    load_cleaned_data,
    filter_reviews,
    get_prioritized_products,
    get_listing_evidence
)

# 1. 读取完整清洗数据
df = load_cleaned_data()

# 2. 使用 Phase 1 Dashboard 的默认筛选条件
filtered = filter_reviews(
    df,
    concern="Dimensions",
    max_rating=2.0,
    verified_only=True,
    brand="All"
)

# 3. 生成产品优先级表格
products = get_prioritized_products(df, filtered)

print(products)

# 4. 点击排名第一的产品，查看详情
if not products.empty:
    selected_asin = products.iloc[0]["parent_asin"]

    evidence = get_listing_evidence(
        df,
        parent_asin=selected_asin,
        active_concern="Dimensions",
        filtered_df=filtered
    )

    print(evidence)