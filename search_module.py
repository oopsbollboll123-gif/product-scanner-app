import requests


def search_products(query: str, api_key: str, num_results: int = 6) -> list[dict]:
    """
    Tìm sản phẩm qua Serper.dev (ưu tiên Google Shopping, fallback sang Google Search).
    Trả về list[dict]: {"title", "link", "snippet", "thumbnail"}
    """
    if not query or not query.strip():
        return []

    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "q": query,
        "gl": "vn",   # Ưu tiên kết quả tại Việt Nam (đổi thành "us" nếu tìm đồ quốc tế)
        "hl": "vi",
        "num": num_results,
    }

    # 1. Thử tìm trên Google Shopping trước (có sẵn ảnh + giá)
    resp = requests.post("https://google.serper.dev/shopping", headers=headers, json=payload, timeout=10)
    resp.raise_for_status()
    shopping_items = resp.json().get("shopping", [])

    if shopping_items:
        products = []
        for item in shopping_items[:num_results]:
            price = item.get("price", "")
            source = item.get("source", "")
            snippet = " • ".join(part for part in [price, source] if part)
            products.append({
                "title": item.get("title", "Không có tiêu đề"),
                "link": item.get("link", ""),
                "snippet": snippet,
                "thumbnail": item.get("thumbnail", ""),
            })
        return products

    # 2. Nếu Shopping không có, chuyển sang Google Search thường
    resp = requests.post("https://google.serper.dev/search", headers=headers, json=payload, timeout=10)
    resp.raise_for_status()
    organic_items = resp.json().get("organic", [])

    return [
        {
            "title": item.get("title", "Không có tiêu đề"),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", ""),
            "thumbnail": "",
        }
        for item in organic_items[:num_results]
    ]