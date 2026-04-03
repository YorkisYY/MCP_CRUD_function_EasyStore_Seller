"""EasyStore API 底層呼叫和共用邏輯"""
import json
import urllib.request
import urllib.error
import time
from easystore_config import API_BASE, ACCESS_TOKEN, COLLECTION_MAP, DELAY_MS


def api_call(endpoint, method='GET', body=None, retries=3):
    """Send HTTP request to EasyStore API with retry on connection errors."""
    url = f'{API_BASE}{endpoint}'
    data = json.dumps(body).encode('utf-8') if body else None

    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, method=method, headers={
            'Content-Type': 'application/json',
            'EasyStore-Access-Token': ACCESS_TOKEN,
        })
        try:
            with urllib.request.urlopen(req) as res:
                result = json.loads(res.read().decode('utf-8'))
                return {'status': res.status, 'data': result}
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            return {'status': e.code, 'data': error_body}
        except (urllib.error.URLError, ConnectionResetError):
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            return {'status': 0, 'data': '連線失敗，請稍後再試'}


def assign_collections(product_id: int, collection_names: list[str]) -> list[dict]:
    """POST /collects.json for each collection name."""
    results = []
    for name in collection_names:
        name = name.strip()
        cid = COLLECTION_MAP.get(name)
        if not cid:
            results.append({'collection': name, 'status': 'skipped', 'error': f'未知分類: {name}'})
            continue
        r = api_call('/collects.json', 'POST', {'collect': {'product_id': product_id, 'collection_id': cid}})
        if r['status'] in (200, 201):
            results.append({'collection': name, 'collection_id': cid, 'status': 'ok'})
        else:
            results.append({'collection': name, 'collection_id': cid, 'status': 'failed', 'error': str(r['data'])})
        time.sleep(DELAY_MS / 1000)
    return results


def clear_variant_skus(product_id: int, variants: list[dict]):
    """建立多規格後，PUT 清空每個 variant 的 sku，避免前台顯示 sku 值。"""
    for v in variants:
        vid = v.get('id')
        if vid and v.get('sku', ''):
            api_call(f'/products/{product_id}/variants/{vid}.json', 'PUT', {'variant': {'sku': ''}})
            time.sleep(DELAY_MS / 1000)


def build_variants(product_data: dict) -> list[dict]:
    """Build variants list from product data.

    單品: {"price": "680", "sku": "XXX", "inventory_quantity": 10}
    多規格: {"variants": [{"sku": "上衣", "price": "350", "inventory_quantity": 5}, ...]}
    """
    if 'variants' in product_data and isinstance(product_data['variants'], list):
        variants = []
        for v in product_data['variants']:
            variants.append({
                'sku': v.get('sku', v.get('name', '')),
                'price': str(v.get('price', '0')),
                'inventory_management': 'easystore',
                'inventory_quantity': v.get('inventory_quantity', 0),
            })
        return variants

    return [{
        'sku': product_data.get('sku', ''),
        'price': str(product_data.get('price', '0')),
        'inventory_management': 'easystore',
        'inventory_quantity': product_data.get('inventory_quantity', 0),
    }]


def create_one_product(product_data: dict, image_url: str = '', collection_names: list[str] = None) -> dict:
    """Shared logic for creating a single product."""
    is_multi = 'variants' in product_data and isinstance(product_data.get('variants'), list) and len(product_data['variants']) > 1

    product = {
        'title': product_data.get('title', ''),
        'body_html': product_data.get('body_html', ''),
        'variants': build_variants(product_data),
    }
    if image_url:
        product['images'] = [{'src': image_url}]

    result = api_call('/products.json', 'POST', {'product': product})
    if result['status'] not in (200, 201):
        return {'error': f"建立失敗 ({result['status']})", 'detail': result['data']}

    resp = result['data']
    pid = resp.get('product', resp).get('id')
    created_variants = resp.get('product', resp).get('variants', [])

    if is_multi:
        clear_variant_skus(pid, created_variants)

    output = {
        'product_id': pid,
        'title': product_data.get('title', ''),
        'status': 'created',
        'variants': [{'name': v.get('name', ''), 'price': v['price'], 'quantity': v['inventory_quantity']} for v in created_variants],
    }

    if collection_names:
        output['collections'] = assign_collections(pid, collection_names)

    return output
