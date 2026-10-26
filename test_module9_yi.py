"""Run from the repository root: python test_module9_yi.py
Tests the actual src/backend_analysis.py; does not modify application code.
"""
import pandas as pd
from src.backend_analysis import get_filter_options, get_listing_evidence

# Feature: unique, trimmed, sorted brands and six concern categories.
brands_df = pd.DataFrame({'store': ['Samsung', 'LG', 'Samsung', 'Whirlpool', '  LG  ', '', None]})
options = get_filter_options(brands_df)
expected_brands = ['All', 'LG', 'Samsung', 'Whirlpool']
print('FEATURE expected:', expected_brands)
print('FEATURE actual:  ', options['brands'])
print('FEATURE concern count:', len(options['concerns']))
assert options['brands'] == expected_brands, 'Brand dropdown mismatch'
assert len(options['concerns']) == 6, 'Concern dropdown must have six categories'

# Number: sum helpful votes from the selected product's ACTIVE filtered reviews.
full_df = pd.DataFrame([
    {'parent_asin':'P1','product_title':'Test Washer','store':'TestBrand','details':{},'features':[], 'description':'', 'text':'Too noisy', 'rating':1,'helpful_vote':3,'verified_purchase':True},
    {'parent_asin':'P1','product_title':'Test Washer','store':'TestBrand','details':{},'features':[], 'description':'', 'text':'Loud noise', 'rating':2,'helpful_vote':5,'verified_purchase':True},
    {'parent_asin':'P1','product_title':'Test Washer','store':'TestBrand','details':{},'features':[], 'description':'', 'text':'Buzzing noise', 'rating':1,'helpful_vote':2,'verified_purchase':True},
    {'parent_asin':'P1','product_title':'Test Washer','store':'TestBrand','details':{},'features':[], 'description':'', 'text':'Fine', 'rating':5,'helpful_vote':100,'verified_purchase':True},
    {'parent_asin':'P2','product_title':'Other','store':'TestBrand','details':{},'features':[], 'description':'', 'text':'Noise', 'rating':1,'helpful_vote':50,'verified_purchase':True},
])
active_filtered_df = full_df.iloc[[0,1,2]].copy()
result = get_listing_evidence(full_df, 'P1', active_concern='Noise', filtered_df=active_filtered_df)
summary = result['evidence_summary']
print('NUMBER expected: reviews=3, helpful_votes=10')
print('NUMBER actual:  ', summary)
assert summary['total_matching_reviews'] == 3
assert summary['total_helpful_votes'] == 10
assert sum(r['helpful_vote'] for r in result['customers_say']) == 10
print('PASS: both isolated checks passed against imported repository functions.')
