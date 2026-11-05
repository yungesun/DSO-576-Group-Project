import pandas as pd

df = pd.read_pickle("appliances_cleaned_full.pkl")
sample_df = df.sample(n=min(20000, len(df)), random_state=42)
sample_df.to_pickle("appliances_cleaned_deploy.pkl")