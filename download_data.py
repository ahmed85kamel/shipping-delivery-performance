"""Download the Olist public dataset from Kaggle's public API endpoint.
Source: Brazilian E-Commerce Public Dataset by Olist, CC BY-NC-SA 4.0.
Run: python download_data.py  -> writes CSVs into ./data/"""
import urllib.request, zipfile, io, os
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
os.makedirs("data", exist_ok=True)
print("Downloading", URL)
raw = urllib.request.urlopen(URL).read()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    z.extractall("data")
print("Done:", sorted(os.listdir("data")))
