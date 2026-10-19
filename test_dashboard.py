"""Streamlit integration checks; run with pytest test_dashboard.py."""
import io

import pandas as pd
from streamlit.testing.v1 import AppTest

from app import SHORTLIST_COLUMNS
from src import backend_analysis as backend


def test_dashboard_shortlist_and_filters():
    app = AppTest.from_file("app.py", default_timeout=120).run()
    assert not app.exception
    assert any("appliances_cleaned_full.pkl" in caption.value for caption in app.caption)
    assert len(app.dataframe[0].value) > 0
    assert app.get("download_button")[0].disabled
    app.button[1].click().run()
    assert len(app.session_state["shortlist"]) == 1
    app.button[1].click().run()
    assert app.warning[0].value == "Product already in shortlist."
    frame = pd.DataFrame(app.session_state["shortlist"], columns=SHORTLIST_COLUMNS)
    exported = pd.read_csv(io.StringIO(frame.to_csv(index=False)))
    assert list(exported.columns) == SHORTLIST_COLUMNS
    assert exported.iloc[0]["matches"] > 0
    app.selectbox[0].select("Noise")
    assert app.session_state["active_filters"]["concern"] == "Dimensions"
    app.button[0].click().run()
    assert app.session_state["active_filters"]["concern"] == "Noise"
    assert not app.exception
    assert len(app.session_state["shortlist"]) == 1


def test_empty_state():
    app = AppTest.from_file("app.py", default_timeout=120).run()
    data = backend.load_cleaned_data()
    # Choose a real brand / concern combination with no qualifying reviews.
    for brand in backend.get_filter_options(data)["brands"][1:]:
        if backend.filter_reviews(data, concern="Voltage", brand=brand).empty:
            break
    else:
        raise AssertionError("Sample must include an empty filter combination")
    app.selectbox[0].select("Voltage")
    app.selectbox[2].select(brand)
    app.button[0].click().run()
    assert not app.exception
    assert "No products match" in app.warning[0].value
    assert app.info[0].value == "No product selected"


def test_deterministic_baselines_and_evidence():
    rows = []
    for asin, ratings in [("B", [1, 1, 3.1]), ("A", [1, 1, 3.2]), ("C", [1, 1, 3.2])]:
        for rating in ratings:
            rows.append(dict(parent_asin=asin, product_title=asin, rating=rating,
                             helpful_vote=2, text="wrong size", verified_purchase=True,
                             store="Brand", details={"Dimensions": None}, features=[], description=[]))
    data = pd.DataFrame(rows)
    filtered = backend.filter_reviews(data)
    table = backend.get_prioritized_products(data, filtered)
    assert table["parent_asin"].tolist() == ["B", "A", "C"]
    assert table["Low-rated"].tolist() == [2, 2, 2]
    assert table["Matches"].tolist() == [2, 2, 2]
    assert table["Helpful V."].tolist() == [4, 4, 4]
    evidence = backend.get_listing_evidence(data, "B", filtered_df=filtered)
    assert evidence["listing_says"]["Dimensions"] == "NOT FOUND IN DETAILS"
    assert evidence["evidence_summary"] == dict(total_matching_reviews=2, total_helpful_votes=4)
    assert len(evidence["customers_say"]) == 2
