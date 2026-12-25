import os, json, glob, pandas as pd, shutil

os.environ['KAGGLE_USERNAME'] = os.environ.get('KAGGLE_USER', '')
os.environ['KAGGLE_KEY'] = os.environ.get('KAGGLE_KEY', '')

from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()

datasets = [
  "devra/ai-google-keyword-search-performance",
  "zestrank/seo-keyword-intent-dataset-2027-500-keywords"
]

all_data = []
for ds in datasets:
    try:
        if os.path.exists("./data"):
            shutil.rmtree("./data")
        os.makedirs("./data", exist_ok=True)
        api.dataset_download_files(ds, path="./data", unzip=True)
        files = glob.glob("./data/*.csv")
        if not files:
            continue
        df = pd.read_csv(files[0])
        records = df.head(500).fillna("").to_dict('records')
        all_data.append({"dataset": ds, "rows": records})
        print(f"OK {ds} - {len(df)} rows")
    except Exception as e:
        print(f"FAIL {ds} - {e}")
        all_data.append({"dataset": ds, "rows": [], "error": str(e)})

with open('winners.json', 'w') as f:
    json.dump(all_data, f)
print("Done - winners.json saved")
