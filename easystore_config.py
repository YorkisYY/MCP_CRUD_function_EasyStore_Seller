"""EasyStore 設定和常數"""
import os
from dotenv import load_dotenv

load_dotenv()

SHOP = os.getenv('EASYSTORE_SHOP', '')
ACCESS_TOKEN = os.getenv('EASYSTORE_ACCESS_TOKEN', '')
API_BASE = f'https://{SHOP}/api/3.0'
DELAY_MS = 500

if not SHOP or not ACCESS_TOKEN:
    raise RuntimeError('請在 .env 檔案中設定 EASYSTORE_SHOP 和 EASYSTORE_ACCESS_TOKEN')

# Collection name → ID mapping
COLLECTION_MAP = {
    '首頁推薦': 4621922,
    '人氣推薦': 4621924,
    '新品推薦': 4621923,
    '馬面裙': 4623221,
    '旗袍': 4624241,
    '大尺碼旗袍': 4624242,
    '禮服·洋裝': 4624244,
    '秀禾服': 4625784,
    '其他配件': 4625785,
}
