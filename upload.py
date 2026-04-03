"""
EasyStore 產品上架工具
Run: python upload.py

使用方式：
1. 把產品資料填入 products.json
2. 執行 python upload.py
3. 看 terminal 結果確認上架成功
"""
import json
import urllib.request
import time
import sys
import os
from dotenv import load_dotenv

load_dotenv()

# ---- Config ----
SHOP = os.getenv('EASYSTORE_SHOP', '')
ACCESS_TOKEN = os.getenv('EASYSTORE_ACCESS_TOKEN', '')
API_BASE = f'https://{SHOP}/api/3.0'
PRODUCT_FILE = os.path.join(os.path.dirname(__file__), 'products.json')
DELAY_MS = 500  # 每筆之間暫停 500ms，避免 rate limit


def api_call(endpoint, method='GET', body=None):
    """Send HTTP request to EasyStore API"""
    url = f'{API_BASE}{endpoint}'
    data = json.dumps(body).encode('utf-8') if body else None

    req = urllib.request.Request(url, data=data, method=method, headers={
        'Content-Type': 'application/json',
        'EasyStore-Access-Token': ACCESS_TOKEN,
    })

    try:
        with urllib.request.urlopen(req) as res:
            result = json.loads(res.read().decode('utf-8'))
            remaining = res.headers.get('X-RateLimit-Remaining', '?')
            return {'status': res.status, 'data': result, 'remaining': remaining}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        return {'status': e.code, 'data': error_body, 'remaining': '?'}


def upload_products():
    """Read products.json and upload each product to EasyStore"""

    # 1. Read product data
    if not os.path.exists(PRODUCT_FILE):
        print(f'❌ 找不到 {PRODUCT_FILE}')
        print(f'   請先建立 products.json 檔案')
        sys.exit(1)

    with open(PRODUCT_FILE, 'r', encoding='utf-8') as f:
        products = json.load(f)

    print(f'\n📦 共 {len(products)} 筆產品準備上架\n')
    print('=' * 50)

    success = 0
    failed = 0
    results = []

    # 2. Loop through each product
    for i, product in enumerate(products):
        name = product.get('title', 'Unknown')
        print(f'\n[{i+1}/{len(products)}] 上架中: {name}')

        # 3. POST to create product
        result = api_call('/products.json', 'POST', {'product': product})

        if result['status'] in (200, 201):
            data = result['data']
            pid = data.get('product', data).get('id', 'N/A') if isinstance(data, dict) else 'N/A'
            print(f'  ✅ 成功! Product ID: {pid}')
            success += 1
            results.append({'name': name, 'status': 'success', 'id': pid})
        else:
            print(f'  ❌ 失敗! Status: {result["status"]}')
            print(f'     Error: {result["data"]}')
            failed += 1
            results.append({'name': name, 'status': 'failed', 'error': str(result['data'])})

        print(f'  Rate limit remaining: {result["remaining"]}')

        # 4. Pause between requests
        if i < len(products) - 1:
            time.sleep(DELAY_MS / 1000)

    # 5. Summary
    print('\n' + '=' * 50)
    print(f'\n📊 上架完成!')
    print(f'  ✅ 成功: {success}')
    print(f'  ❌ 失敗: {failed}')
    print(f'  📦 總計: {len(products)}\n')

    # 6. Save results log
    log_file = os.path.join(os.path.dirname(__file__), 'upload_log.json')
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f'📝 上架紀錄已存到: {log_file}\n')


if __name__ == '__main__':
    upload_products()