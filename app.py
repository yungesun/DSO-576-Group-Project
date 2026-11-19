"""Run with: py -m streamlit run app.py."""
from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src import backend_analysis as analysis


SHORTLIST_COLUMNS = [
    "parent_asin", "product_title", "store", "concern", "matches",
    "helpful_votes", "date_added",
]


@st.cache_data
def load_data(dataset_path, modified_ns):
    return analysis.load_cleaned_data(dataset_path)


def main():
    st.set_page_config(page_title="Listing Quality Review", page_icon="🔎", layout="wide")
    st.title("Appliance Listing Quality Review")
    st.caption("Prioritize recurring customer concerns, compare listing claims, and queue catalog updates.")
    try:
        base_dir = Path(__file__).resolve().parent
        full_dataset = base_dir / "appliances_cleaned_full.pkl"
        deploy_dataset = base_dir / "appliances_cleaned_deploy.pkl"

        # 优先读取本地全量文件；若不存在（如云端环境），自动平滑降级至轻量部署包
        if full_dataset.exists():
            dataset = full_dataset
        elif deploy_dataset.exists():
            dataset = deploy_dataset
        else:
            raise FileNotFoundError("No dataset found. Ensure appliances_cleaned_deploy.pkl is committed.")

        data = load_data(str(dataset), dataset.stat().st_mtime_ns)
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    st.caption(f"Data source: {dataset.name} · {len(data):,} cleaned reviews")

    options = analysis.get_filter_options(data)
    st.session_state.setdefault("shortlist", [])
    st.subheader("1 · User controls")
    with st.form("filters"):
        cols = st.columns([2, 1, 2, 2])
        concern = cols[0].selectbox("Concern", options["concerns"])
        rating = cols[1].selectbox("Rating", [1, 2], index=1, format_func=lambda n: f"≤ {n} ★")
        verified = cols[2].checkbox("Verified Purchase", value=True)
        brand = cols[3].selectbox("Brand", options["brands"])
        applied = st.form_submit_button("APPLY FILTERS", type="primary")

    if applied or "active_filters" not in st.session_state:
        st.session_state.active_filters = dict(
            concern=concern, max_rating=rating, verified_only=verified, brand=brand,
        )
        st.session_state.table_revision = st.session_state.get("table_revision", 0) + 1

    active = st.session_state.active_filters
    matched = analysis.filter_reviews(data, **active)
    products = analysis.get_prioritized_products(data, matched)
    analytics_tab, triage_tab = st.tabs([
        "📊 Defect Patterns & Analytics", "🔍 Listing Quality Triage",
    ])
    with analytics_tab:
        st.markdown("**1 · Keyword categories in matching reviews**")
        breakdown = analysis.get_concern_breakdown(matched)
        st.bar_chart(
            breakdown, x="Concern", y="Reviews", horizontal=True,
            x_label="Matching reviews", y_label="Keyword category",
            height=450,
        )
        st.caption("Active filters apply, including Concern. Categories overlap; counts are not additive.")

        st.divider()
        header_col, control_col = st.columns([3, 1])
        with header_col:
            st.markdown("**2 · Top brands by matching complaint volume**")
        with control_col:
            top_n_brands = st.slider("Show Top N Brands", min_value=3, max_value=10, value=5, step=1)

        cross_brand_matched = analysis.filter_reviews(
            data,
            concern=active["concern"],
            max_rating=active["max_rating"],
            verified_only=active["verified_only"],
            brand="All"
        )

        if cross_brand_matched.empty:
            st.caption("No matching reviews across brands to plot.")
        else:
            invalid_brands = {"", "none", "nan", "null", "n/a", "#na", "unknown", "generic", "not listed", "all"}
            brand_series = cross_brand_matched["store"].dropna().astype(str).str.strip()
            valid_brands = brand_series[
                ~brand_series.str.lower().isin(invalid_brands)
                & ~brand_series.str.startswith(("#", "$", "("))
                & (brand_series.str.len() > 1)
            ]
            # 统计原始大小写频次，选出每种拼写里最常见的作为标准展示名（如统一合并 SAMSUNG 和 Samsung）
            raw_counts = valid_brands.value_counts()
            canonical_map = {}
            for name in raw_counts.index:
                low = name.lower()
                if low not in canonical_map:
                    canonical_map[low] = name

            brand_counts = (
                valid_brands.str.lower()
                .map(canonical_map)
                .value_counts()
                .head(top_n_brands)
                .reset_index()
            )
            brand_counts.columns = ["Brand", "Complaints"]
            if brand_counts.empty:
                st.caption("No brand metadata available.")
            else:
                brand_chart = (
                    alt.Chart(brand_counts)
                    .mark_bar()
                    .encode(
                        x=alt.X("Complaints:Q", title="Matching complaints"),
                        y=alt.Y("Brand:N", sort="-x", title="Brand / Store"),
                        tooltip=["Brand", "Complaints"]
                    )
                    .properties(height=450)
                )
                st.altair_chart(brand_chart, use_container_width=True)
                st.caption(f"Showing Top {top_n_brands} brands with the most complaints under the active concern & rating (evaluated across all brands).")

        st.divider()
        st.markdown("**3 · Keyword correlation heatmap · top 10 listings × 6 concerns**")
        if products.empty:
            st.caption("No matching products to plot.")
        else:
            def _shorten(title):
                if not isinstance(title, str):
                    return "Unknown"
                for sep in [" - ", " | ", ", "]:
                    if sep in title:
                        parts = [p.strip() for p in title.split(sep) if p.strip()]
                        if len(parts) > 1 and len(parts[0]) < 20:
                            title = f"{parts[0]} - {parts[1]}"
                            break
                        elif parts:
                            title = parts[0]
                            break
                return title[:35] + "..." if len(title) > 35 else title
            
            rank_map = {asin: f"#{i+1}" for i, asin in enumerate(products["parent_asin"].tolist())}
            display_order = [f"#{i+1}" for i in range(len(products))]

            heatmap_rows = []
            for category in options["concerns"]:
                category_reviews = analysis.filter_reviews(
                    matched, **{**active, "concern": category},
                )
                for _, product in products.iterrows():
                    count = 0
                    if not category_reviews.empty:
                        category_evidence = analysis.get_listing_evidence(
                            matched, product["parent_asin"], active_concern=category,
                            top_reviews_limit=0, filtered_df=category_reviews,
                        )
                        count = category_evidence["evidence_summary"]["total_matching_reviews"]
                    heatmap_rows.append({
                        "Rank": rank_map[product["parent_asin"]],
                        "Listing_ASIN": product["parent_asin"],
                        "Product": product["Product"],
                        "Concern": category,
                        "Reviews": count,
                    })

            heatmap = (
                alt.Chart(pd.DataFrame(heatmap_rows))
                .mark_rect()
                .encode(
                    x=alt.X("Concern:N", sort=options["concerns"], title="Keyword category"),
                    y=alt.Y("Rank:N", sort=display_order, title="Priority Rank"),
                    color=alt.Color("Reviews:Q", scale=alt.Scale(scheme="blues"), title="Matches"),
                    tooltip=[
                        alt.Tooltip("Rank:N", title="Priority Rank"),
                        alt.Tooltip("Product:N", title="Product Title"),
                        alt.Tooltip("Listing_ASIN:N", title="ASIN"),
                        alt.Tooltip("Concern:N", title="Concern"),
                        alt.Tooltip("Reviews:Q", title="Matching Reviews")
                    ],
                )
                .properties(height=550)
            )
            st.altair_chart(heatmap, use_container_width=True)
            st.caption("Rows show Priority Ranks (#1 to #10) matching the triage table below; hover over any cell to see product details.")
    with triage_tab:
        st.subheader("2 · Triage Queue: Prioritize & Compare Listings")
        st.caption(
            f"Active concern: {active['concern']} · Rating ≤ {active['max_rating']} ★ · "
            f"{'Verified purchases' if active['verified_only'] else 'All purchases'} · Brand: {active['brand']}"
        )
        with st.container(border=True):
            st.markdown(
                "**Priority Tier Definitions**\n"
                "- 🔴 **P1 · High Impact & Incomplete:** ≥ 5 matching complaints and ≥ 2 metadata gaps — immediate catalog remediation.\n"
                "- 🟡 **P2 · Needs Spec Verification:** ≥ 1 metadata gap (*Missing in Source* or *Extraction Gap*) — audit missing specs.\n"
                "- 🟢 **P3 · Content Copy Update:** Core specs complete (0 gaps) — refine copy clarity or customer expectations."
            )

        selected = None
        if products.empty:
            st.warning("No products match the selected criteria. Try adjusting the rating threshold or switching Brand to 'All'.")
        else:
            triage_rows = []
            for rank_idx, (_, prod) in enumerate(products.iterrows(), start=1):
                ev = analysis.get_listing_evidence(
                    data, prod["parent_asin"], active_concern=active["concern"],
                    top_reviews_limit=0, filtered_df=matched,
                )
                ls = ev["listing_says"]
                issues = ls["Data_Issues"]
                triage_rows.append({
                    "Priority": assign_priority_tier(int(prod["Matches"]), issues),
                    "Product": prod["Product"],
                    "parent_asin": prod["parent_asin"],
                    "Avg ★": prod["Avg ★"],
                    "Matches": prod["Matches"],
                    "Helpful V.": prod["Helpful V."],
                    "Capacity": f"{ls['Capacity']['value']} [{ls['Capacity']['status']}]",
                    "Features": f"{len(ls['Features'])} bullets" if ls["Features"] else "Missing in source",
                    "Description": "Present" if ls["Description"] else "Missing in source",
                    "Detected Gaps": ", ".join(issues) if issues else "None",
                })
            triage_df = pd.DataFrame(triage_rows)

            st.caption("Select a row to inspect full details, or expand the comparison matrix below to compare products side-by-side.")
            def _clean_title(t):
                if not isinstance(t, str):
                    return t
                for sep in [" - ", " | ", ", "]:
                    if sep in t:
                        parts = [p.strip() for p in t.split(sep) if p.strip()]
                        if len(parts) > 1 and len(parts[0]) < 25:
                            t = f"{parts[0]} - {parts[1]}"
                            break
                        elif parts:
                            t = parts[0]
                            break
                return t[:60] + "..." if len(t) > 60 else t

            event = st.dataframe(
                triage_df.assign(Product=triage_df["Product"].map(_clean_title)),
                hide_index=True,
                width="stretch",
                column_order=["Priority", "Product", "Avg ★", "Matches", "Helpful V.", "Detected Gaps"],
                column_config={"Avg ★": st.column_config.NumberColumn(format="%.1f")},
                on_select="rerun",
                selection_mode="single-row",
                key=f"products_{st.session_state.table_revision}",
            )
            rows = event.selection.rows
            selected = triage_df.iloc[rows[0] if rows else 0]["parent_asin"]

            with st.expander("📊 Compare Top Matching Listings Side-by-Side (Attributes & Metadata Completeness)"):
                st.dataframe(
                    triage_df.assign(Product=triage_df["Product"].map(_clean_title))[
                        ["Priority", "Product", "Matches", "Helpful V.", "Capacity", "Features", "Description"]
                    ],
                    hide_index=True,
                    width="stretch",
                )

        st.subheader("3 · Inspect Listing Claims vs. Customer Evidence")
        asin_lookup = st.text_input(
            "Optional: Quick lookup by parent_asin (leave blank to inspect selected table row)",
            value="",
            placeholder="e.g., B081KSD3BK or B01AGQ4MH4",
        ).strip().upper()
        target_asin = asin_lookup if asin_lookup else selected

        if target_asin is None:
            st.info("No product selected")
        else:
            evidence = analysis.get_listing_evidence(
                data, target_asin, active_concern=active["concern"], filtered_df=matched,
            )
            if "error" in evidence:
                st.warning(f"ASIN `{target_asin}` was not found in the active dataset (`{dataset.name}`). Clear the box to return to the triage table.")
            else:
                issues = evidence["listing_says"]["Data_Issues"]
                summary = evidence["evidence_summary"]
                computed_tier = assign_priority_tier(summary["total_matching_reviews"], issues)

                st.markdown(f"#### {evidence['product_title']}")
                st.caption(
                    f"ASIN: {target_asin} · Brand: {evidence['store']} · "
                    f"Assigned Tier: **{computed_tier}**"
                )

                if issues:
                    st.warning(f"**Listing Diagnostics ({computed_tier}):** {' · '.join(issues)}")
                else:
                    st.success(f"**Listing Diagnostics ({computed_tier}):** Core metadata fields are populated.")

                left, right = st.columns(2, gap="large")
                with left:
                    st.markdown("**LISTING SAYS (Cleaned & Provenance-Tagged)**")
                    for attribute in ["Dimensions", "Voltage", "Capacity"]:
                        attr_obj = evidence["listing_says"][attribute]
                        st.markdown(f"**{attribute}:** `{attr_obj['value']}` — *{attr_obj['status']}*")

                    with st.expander("Features (Bullet Points)", expanded=True):
                        feats = evidence["listing_says"]["Features"]
                        if feats:
                            for bullet in feats:
                                st.markdown(f"- {bullet}")
                        else:
                            st.caption("Missing in source data (`features` list is empty).")

                    with st.expander("Description", expanded=True):
                        desc = evidence["listing_says"]["Description"]
                        if desc:
                            st.write(desc)
                        else:
                            st.caption("Missing in source data (`description` field is empty).")

                    st.caption(
                        "Provenance guide: 'Extracted (Details)' = structured specs table; "
                        "'Extracted (Title/Text)' = recovered from unstructured copy; "
                        "'Extraction Gap' = keyword present in copy but unparsed; "
                        "'Missing in Source' = absent in raw catalog metadata; "
                        "'Not Applicable' = category-exempt accessory or passive part."
                    )

                with right:
                    st.markdown("**CUSTOMERS SAY (Top Helpful Low-Rated Reviews)**")
                    if not evidence["customers_say"]:
                        st.caption("No low-rated reviews match the active concern & filter criteria for this ASIN.")
                    else:
                        for review in evidence["customers_say"]:
                            with st.container(border=True):
                                st.caption(
                                    f"{review['rating']:g} ★ · {review['helpful_vote']} helpful votes · "
                                    f"{'Verified purchase' if review['verified'] else 'Unverified purchase'}"
                                )
                                st.write(review["text"])

                st.write(
                    f"**Evidence Summary:** {summary['total_matching_reviews']} reviews matching active filters · "
                    f"{summary['total_helpful_votes']} total helpful votes."
                )
                if st.button("+ ADD TO FIX SHORTLIST", type="primary"):
                    duplicate = any(
                        item["parent_asin"] == target_asin and item["concern"] == active["concern"]
                        for item in st.session_state.shortlist
                    )
                    if duplicate:
                        st.warning("Product already in shortlist.")
                    else:
                        st.session_state.shortlist.append(dict(
                            parent_asin=target_asin,
                            product_title=evidence["product_title"],
                            store=evidence["store"],
                            concern=active["concern"],
                            matches=summary["total_matching_reviews"],
                            helpful_votes=summary["total_helpful_votes"],
                            date_added=datetime.now(timezone.utc).isoformat(),
                        ))
                        st.success("Added to fix shortlist.")

        st.divider()
        st.markdown(f"**Fix shortlist · {len(st.session_state.shortlist)} items**")
        shortlist = pd.DataFrame(st.session_state.shortlist, columns=SHORTLIST_COLUMNS)
        if not shortlist.empty:
            with st.expander("View shortlisted listings"):
                st.dataframe(shortlist, hide_index=True, width="stretch")
        st.download_button(
            "DOWNLOAD SHORTLIST CSV",
            shortlist.to_csv(index=False).encode("utf-8-sig"),
            file_name="listing_fix_shortlist.csv",
            mime="text/csv",
            disabled=shortlist.empty,
        )
        st.caption("Shortlist is retained during this browser session. Download it to keep a copy.")
def assign_priority_tier(matches: int, issues: list[str]) -> str:
    """Deterministic triage tiering shared by the Triage Queue and ASIN lookup."""
    if matches >= 5 and len(issues) >= 2:
        return "P1 · High Impact & Incomplete"
    if issues:
        return "P2 · Needs Spec Verification"
    return "P3 · Content Copy Update"
if __name__ == "__main__":
    main()
