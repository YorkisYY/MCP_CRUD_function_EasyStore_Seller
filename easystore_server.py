"""
EasyStore MCP Server
Run: python easystore_server.py

支援：單品/多規格上架、分類指定、商品搜尋/查看/更新/刪除

注意：多規格商品的前台規格標籤會顯示 "sku"（API 限制），
      需到 EasyStore 後台手動改成 "大小" 或 "款式"。
"""
import json
import time
from mcp.server.fastmcp import FastMCP
from easystore_config import DELAY_MS
from easystore_api import api_call, assign_collections, create_one_product

mcp = FastMCP("easystore")


# ---- 商品建立 ----

@mcp.tool()
def create_product(
    title: str,
    body_html: str,
    price: str = "",
    sku: str = "",
    inventory_quantity: int = 0,
    image_url: str = "",
    collection_names: str = "",
    variants_json: str = "",
) -> str:
    """建立一筆 EasyStore 商品，支援單品或多規格（套裝拆賣/尺寸）。

    單品模式: 填 price, sku, inventory_quantity
    多規格模式: 填 variants_json，格式為 JSON 陣列:
      [{"sku": "上衣", "price": "350", "inventory_quantity": 5},
       {"sku": "裙子", "price": "590", "inventory_quantity": 3}]
      sku 欄位作為規格選項的顯示名稱，建立後會自動清空 sku 值。

    collection_names: 逗號分隔的分類名稱，如 "旗袍,首頁推薦"
    可用分類: 首頁推薦, 人氣推薦, 新品推薦, 馬面裙, 旗袍, 大尺碼旗袍, 禮服·洋裝, 秀禾服, 其他配件
    """
    product_data = {
        'title': title,
        'body_html': body_html,
        'sku': sku,
        'price': price,
        'inventory_quantity': inventory_quantity,
    }

    if variants_json:
        try:
            product_data['variants'] = json.loads(variants_json)
        except json.JSONDecodeError as e:
            return json.dumps({'error': f'variants_json 解析失敗: {e}'}, ensure_ascii=False)

    cols = [n.strip() for n in collection_names.split(',') if n.strip()] if collection_names else []
    output = create_one_product(product_data, image_url, cols)
    return json.dumps(output, ensure_ascii=False, indent=2)


@mcp.tool()
def bulk_create_products(products_json: str) -> str:
    """批量上架商品，支援單品和多規格混合。

    products_json: JSON 陣列字串，每筆格式:

    單品: {"title": "商品名", "body_html": "<p>描述</p>", "price": "680",
           "sku": "SKU-001", "inventory_quantity": 20, "collections": ["旗袍"]}

    多規格: {"title": "XX套裝", "body_html": "<p>描述</p>",
             "variants": [{"sku": "上衣", "price": "350", "inventory_quantity": 5}, ...],
             "collections": ["馬面裙"]}
    """
    try:
        products = json.loads(products_json)
    except json.JSONDecodeError as e:
        return json.dumps({'error': f'JSON 解析失敗: {e}'}, ensure_ascii=False)

    results = []
    for i, p in enumerate(products):
        cols = p.get('collections', [])
        output = create_one_product(p, p.get('image_url', ''), cols)
        results.append(output)
        if i < len(products) - 1:
            time.sleep(DELAY_MS / 1000)

    return json.dumps({'total': len(products), 'results': results}, ensure_ascii=False, indent=2)


# ---- 商品查詢 ----

@mcp.tool()
def search_products(keyword: str) -> str:
    """用關鍵字搜尋商品名稱。一次拉取所有商品，本地過濾。"""
    r = api_call('/products.json?limit=250')
    if r['status'] not in (200, 201):
        return json.dumps({'error': f"查詢失敗 ({r['status']})"}, ensure_ascii=False)

    matches = []
    for p in r['data'].get('products', []):
        title = p.get('title', '')
        if keyword.lower() in title.lower():
            entry = {
                'id': p['id'],
                'title': title,
                'min_price': p.get('min_price'),
                'max_price': p.get('max_price'),
                'total_quantity': p.get('total_quantity'),
            }
            variants = p.get('variants', [])
            if len(variants) > 1:
                entry['variants'] = [
                    {'id': v['id'], 'name': v.get('name', ''), 'price': v['price'], 'quantity': v['inventory_quantity']}
                    for v in variants
                ]
            matches.append(entry)

    return json.dumps({'keyword': keyword, 'count': len(matches), 'products': matches}, ensure_ascii=False, indent=2)


@mcp.tool()
def get_product(product_id: int) -> str:
    """查看單一商品的完整資訊（含 variants、variant_types、images 等）。"""
    r = api_call(f'/products/{product_id}.json')
    if r['status'] not in (200, 201):
        return json.dumps({'error': f"查詢失敗 ({r['status']})", 'detail': r['data']}, ensure_ascii=False)

    p = r['data'].get('product', r['data'])
    output = {
        'id': p['id'],
        'title': p.get('title', ''),
        'body_html': p.get('body_html', ''),
        'min_price': p.get('min_price'),
        'max_price': p.get('max_price'),
        'total_quantity': p.get('total_quantity'),
        'variant_types': p.get('variant_types', []),
        'variant_options': p.get('variant_options', []),
        'variants': [
            {'id': v['id'], 'name': v.get('name', ''), 'sku': v.get('sku', ''), 'price': v['price'], 'quantity': v['inventory_quantity']}
            for v in p.get('variants', [])
        ],
        'images': [{'id': img.get('id'), 'src': img.get('src', '')} for img in p.get('images', [])],
        'is_published': p.get('is_published'),
        'created_at': p.get('created_at'),
    }
    return json.dumps(output, ensure_ascii=False, indent=2)


@mcp.tool()
def list_products(limit: int = 10, page: int = 1) -> str:
    """列出現有商品（含 variants 規格明細和 variant ID）。"""
    r = api_call(f'/products.json?limit={limit}&page={page}')
    if r['status'] not in (200, 201):
        return json.dumps({'error': f"查詢失敗 ({r['status']})"}, ensure_ascii=False)

    products = r['data'].get('products', [])
    output = []
    for p in products:
        entry = {
            'id': p['id'],
            'title': p.get('title', p.get('name', '')),
            'min_price': p.get('min_price'),
            'max_price': p.get('max_price'),
            'total_quantity': p.get('total_quantity'),
        }
        variants = p.get('variants', [])
        if len(variants) > 1:
            entry['variants'] = [
                {'id': v['id'], 'name': v.get('name', ''), 'sku': v.get('sku', ''), 'price': v['price'], 'quantity': v['inventory_quantity']}
                for v in variants
            ]
        elif len(variants) == 1:
            entry['variant_id'] = variants[0]['id']
        output.append(entry)
    return json.dumps({'total': r['data'].get('total_count', 0), 'products': output}, ensure_ascii=False, indent=2)


# ---- 商品更新/刪除 ----

@mcp.tool()
def update_product(
    product_id: int,
    title: str = "",
    body_html: str = "",
    collection_names: str = "",
    variants_json: str = "",
) -> str:
    """更新已存在的商品。只會更新有填值的欄位。

    product_id: 商品 ID（必填）
    title: 新的商品名稱
    body_html: 新的商品描述 HTML
    collection_names: 逗號分隔的分類名稱（會新增關聯，不會移除現有分類）
    variants_json: 更新 variants，格式為 JSON 陣列:
      [{"id": 73725482, "price": "500", "inventory_quantity": 10}]
      需要帶 variant 的 id。用 list_products 或 get_product 查看現有 variant id。
    """
    update_body = {}
    if title:
        update_body['title'] = title
    if body_html:
        update_body['body_html'] = body_html

    output = {'product_id': product_id}

    if update_body:
        r = api_call(f'/products/{product_id}.json', 'PUT', {'product': update_body})
        if r['status'] not in (200, 201):
            return json.dumps({'error': f"更新失敗 ({r['status']})", 'detail': r['data']}, ensure_ascii=False)
        output['updated_fields'] = list(update_body.keys())

    if variants_json:
        try:
            variants = json.loads(variants_json)
        except json.JSONDecodeError as e:
            return json.dumps({'error': f'variants_json 解析失敗: {e}'}, ensure_ascii=False)

        variant_results = []
        for v in variants:
            vid = v.pop('id', None)
            if not vid:
                variant_results.append({'error': '缺少 variant id'})
                continue
            r = api_call(f'/products/{product_id}/variants/{vid}.json', 'PUT', {'variant': v})
            if r['status'] in (200, 201):
                variant_results.append({'variant_id': vid, 'status': 'updated'})
            else:
                variant_results.append({'variant_id': vid, 'status': 'failed', 'error': str(r['data'])})
            time.sleep(DELAY_MS / 1000)
        output['variants'] = variant_results

    if collection_names:
        names = [n.strip() for n in collection_names.split(',') if n.strip()]
        output['collections'] = assign_collections(product_id, names)

    output['status'] = 'updated'
    return json.dumps(output, ensure_ascii=False, indent=2)


@mcp.tool()
def delete_product(product_id: int) -> str:
    """刪除一筆商品。"""
    r = api_call(f'/products/{product_id}.json', 'DELETE')
    if r['status'] in (200, 204):
        return json.dumps({'status': 'deleted', 'product_id': product_id}, ensure_ascii=False)
    return json.dumps({'status': 'failed', 'product_id': product_id, 'error': str(r['data'])}, ensure_ascii=False)


# ---- 分類 ----

@mcp.tool()
def list_collections() -> str:
    """列出所有 EasyStore 商品分類和 ID。"""
    r = api_call('/collections.json')
    if r['status'] not in (200, 201):
        return json.dumps({'error': f"查詢失敗 ({r['status']})", 'detail': r['data']}, ensure_ascii=False)

    collections = r['data'].get('collections', [])
    output = []
    for c in collections:
        output.append({
            'id': c['id'],
            'name': c['name'],
            'parent_id': c.get('parent_id', 0),
            'is_published': c.get('is_published', False),
        })
    return json.dumps(output, ensure_ascii=False, indent=2)


@mcp.tool()
def assign_collection(product_id: int, collection_name: str) -> str:
    """手動把一個已存在的產品加到某個分類。
    可用分類: 首頁推薦, 人氣推薦, 新品推薦, 馬面裙, 旗袍, 大尺碼旗袍, 禮服·洋裝, 秀禾服, 其他配件
    """
    results = assign_collections(product_id, [collection_name])
    return json.dumps(results[0], ensure_ascii=False, indent=2)


# ---- 文字提取 ----

@mcp.tool()
def extract_products(raw_text: str) -> str:
    """從原始文字描述中提取結構化商品資料（需人工確認後再上架）。
    會根據商品描述建議適合的分類，並判斷是單品還是套裝拆賣。
    回傳可直接餵給 bulk_create_products 的 JSON。
    """
    prompt = f"""從以下文字中提取商品資料，輸出 JSON 陣列。

每筆商品有兩種格式：

格式A - 單品（一個價格）:
{{
  "title": "商品名稱",
  "body_html": "<p>HTML 描述，含尺寸等資訊</p>",
  "price": "價格數字",
  "sku": "自動產生的 SKU",
  "inventory_quantity": 預設 10,
  "image_url": "如果有圖片網址就填",
  "collections": ["分類名"]
}}

格式B - 套裝拆賣/多規格（多個品項各有價格，或同商品不同尺寸各有價格）:
{{
  "title": "套裝名稱",
  "body_html": "<p>HTML 描述</p>",
  "variants": [
    {{"sku": "上衣", "price": "350", "inventory_quantity": 5}},
    {{"sku": "裙子", "price": "590", "inventory_quantity": 3}},
    {{"sku": "配件", "price": "260", "inventory_quantity": 10}}
  ],
  "image_url": "如果有圖片網址就填",
  "collections": ["分類名"]
}}

判斷規則：
- 如果文字中一個商品頁面包含多個可分開購買的品項（上衣+裙子+配件各有價格）→ 用格式B
- 如果同商品有不同尺寸且價格不同（如 L=$390, XL=$690）→ 用格式B，sku 填尺寸名
- 如果只有一個價格 → 用格式A

分類建議規則:
- 馬面裙相關 → ["馬面裙"]
- 旗袍/改良旗袍 → ["旗袍"]，胸圍100cm以上 → 加 ["大尺碼旗袍"]
- 禮服/洋裝/連衣裙 → ["禮服·洋裝"]
- 秀禾服相關 → ["秀禾服"]
- 頭飾/配件/耳環等 → ["其他配件"]
- 新上架的都可加 "新品推薦"

可用分類: 首頁推薦, 人氣推薦, 新品推薦, 馬面裙, 旗袍, 大尺碼旗袍, 禮服·洋裝, 秀禾服, 其他配件

只輸出 JSON，不要其他文字。

原始文字:
{raw_text}"""

    return json.dumps({
        'instruction': '請把以下 prompt 貼給 AI 處理，取得結構化 JSON 後再用 bulk_create_products 上架',
        'prompt': prompt,
    }, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    mcp.run(transport='stdio')
