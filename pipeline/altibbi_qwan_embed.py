# altibbi_qwan_embed.py
import requests

def get_altibbi_embeddings(url, api_key, docs, dense_weight=1.0, sparse_weight=0.0, convert_to_float32=True, normalize_vectors=False):
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json"
    }

    data = {
        "docs": docs,
        "dense_weight": dense_weight,
        "sparse_weight": sparse_weight,
        "convert_to_float32": convert_to_float32,
        "normalize_vectors": normalize_vectors
    }

    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 200:
        return response.json()
    else:
        raise RuntimeError(f"Altibbi Qwan error: {response.status_code} {response.text}")

