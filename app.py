"""Run with: py -m streamlit run app.py."""
from datetime import datetime, timezone
from pathlib import Path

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
        dataset = Path(__file__).resolve().parent / "appliances_cleaned_full.pkl"
        if not dataset.exists():
            raise FileNotFoundError("Full dataset not found. Run python module6_cleaning.py first.")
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
    with st.expander("Complaint patterns and priority overview", expanded=True):
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.markdown("**Keyword categories in matching reviews**")
            breakdown = analysis.get_concern_breakdown(matched)
            st.bar_chart(
                breakdown, x="Concern", y="Reviews", horizontal=True,
                x_label="Matching reviews", y_label="Keyword category",
            )
            st.caption("Active filters apply, including Concern. Categories overlap; counts are not additive.")
        with chart_right:
            st.markdown("**Top 10 listings: complaint volume vs. helpful votes**")
            if products.empty:
                st.caption("No matching products to plot.")
            else:
                st.scatter_chart(products, x="Matches", y="Helpful V.", size="Low-rated")
                st.caption("Each point is a listing. Larger bubbles indicate more low-rated reviews overall.")
    st.subheader("2 · Products matching your filters")
    st.caption(f"Active concern: {active['concern']} · Rating ≤ {active['max_rating']} ★ · "
               f"{'Verified purchases' if active['verified_only'] else 'All purchases'} · Brand: {active['brand']}")
    selected = None
    if products.empty:
        st.warning("No products match the selected criteria. Try adjusting the rating threshold or switching Brand to 'All'.")
    else:
        st.caption("Select a row to inspect it. The highest-priority product is selected by default.")
        event = st.dataframe(
            products, hide_index=True, width="stretch",
            column_order=["Product", "Avg ★", "Low-rated", "Matches", "Helpful V."],
            column_config={"Avg ★": st.column_config.NumberColumn(format="%.1f")},
            on_select="rerun", selection_mode="single-row",
            key=f"products_{st.session_state.table_revision}",
        )
        rows = event.selection.rows
        selected = products.iloc[rows[0] if rows else 0]["parent_asin"]

    st.subheader("3 · Review product")
    if selected is None:
        st.info("No product selected")
    else:
        evidence = analysis.get_listing_evidence(
            data, selected, active_concern=active["concern"], filtered_df=matched,
        )
        st.markdown(f"#### {evidence['product_title']}")
        st.caption(f"{selected} · {evidence['store']}")
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("**LISTING SAYS**")
            for attribute in ["Dimensions", "Voltage", "Capacity"]:
                st.markdown(f"**{attribute}**")
                st.write(evidence["listing_says"][attribute])
            for field in ["Features", "Description"]:
                with st.expander(field):
                    st.write(evidence["listing_says"][field] or "No metadata available")
            st.caption("Missing structured attributes are candidates for human review; compare the supplemental listing text before deciding.")
        with right:
            st.markdown("**CUSTOMERS SAY**")
            for review in evidence["customers_say"]:
                with st.container(border=True):
                    st.caption(f"{review['rating']:g} ★ · {review['helpful_vote']} helpful votes · "
                               f"{'Verified purchase' if review['verified'] else 'Unverified purchase'}")
                    st.write(review["text"])
        summary = evidence["evidence_summary"]
        st.write(f"Evidence: {summary['total_matching_reviews']} reviews matching the active filters. "
                 f"Total helpful votes: {summary['total_helpful_votes']}.")
        if st.button("+ ADD TO FIX SHORTLIST", type="primary"):
            duplicate = any(item["parent_asin"] == selected and item["concern"] == active["concern"]
                            for item in st.session_state.shortlist)
            if duplicate:
                st.warning("Product already in shortlist.")
            else:
                st.session_state.shortlist.append(dict(
                    parent_asin=selected, product_title=evidence["product_title"],
                    store=evidence["store"], concern=active["concern"],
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
        "DOWNLOAD SHORTLIST CSV", shortlist.to_csv(index=False).encode("utf-8-sig"),
        file_name="listing_fix_shortlist.csv", mime="text/csv", disabled=shortlist.empty,
    )
    st.caption("Shortlist is retained during this browser session. Download it to keep a copy.")


if __name__ == "__main__":
    main()
