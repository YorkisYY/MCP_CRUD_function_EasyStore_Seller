# EasyStore MCP Server

透過 Claude Desktop 直接管理 EasyStore 商品的 MCP Server。

支援單品上架、套裝拆賣（多規格）、商品分類、搜尋、更新、刪除等操作。

## 安裝

```bash
pip install mcp python-dotenv
```

## 設定

1. 複製 `.env.example` 為 `.env`，填入你的 EasyStore 資訊：

```
EASYSTORE_SHOP=你的店名.easy.co
EASYSTORE_ACCESS_TOKEN=你的_access_token
```

2. 在 Claude Desktop 的 `claude_desktop_config.json` 加入：

```json
{
  "mcpServers": {
    "easystore": {
      "command": "python",
      "args": ["C:\\你的路徑\\easystore_server.py"]
    }
  }
}
```

3. 重啟 Claude Desktop。

## 功能（10 個 Tools）

### 商品建立

| Tool | 說明 |
|---|---|
| `create_product` | 建立單筆商品，支援單品或多規格模式 |
| `bulk_create_products` | 批量上架，支援單品和多規格混合 |

### 商品查詢

| Tool | 說明 |
|---|---|
| `search_products` | 用關鍵字搜尋商品名稱 |
| `get_product` | 用 product_id 查看單一商品完整資訊 |
| `list_products` | 分頁列出所有商品 |

### 商品更新 / 刪除

| Tool | 說明 |
|---|---|
| `update_product` | 更新商品的 title、描述、variant 價格/庫存、分類 |
| `delete_product` | 刪除商品 |

### 分類管理

| Tool | 說明 |
|---|---|
| `list_collections` | 列出所有商品分類和 ID |
| `assign_collection` | 把商品加到指定分類 |

### 輔助工具

| Tool | 說明 |
|---|---|
| `extract_products` | 從文字描述提取結構化商品 JSON，自動建議分類 |

## 使用範例

在 Claude Desktop 中直接用自然語言操作：

**上架單品：**
> 「上架一件旗袍，名稱：墨花雙層雪紡旗袍，價格 790，庫存 5，分類到旗袍和新品推薦」

**上架套裝（多規格）：**
> 「上架一個馬面裙套裝，包含：肚兜 $350 庫存10、瓔珞 $350 庫存10、馬面裙 $1000 庫存5，分類到馬面裙」

**搜尋商品：**
> 「搜尋所有絕版商品」

**更新商品：**
> 「把商品 15919829 的標題改成 XXX」

**批量上架：**
> 「幫我把這段文字裡的商品資料整理出來然後上架」（配合 extract_products）

## 商品資料格式

### 單品

```json
{
  "title": "墨花雙層雪紡旗袍",
  "body_html": "<p>雙層雪紡，衣長120 胸圍90-100</p>",
  "price": "790",
  "sku": "MH-001",
  "inventory_quantity": 5,
  "collections": ["旗袍", "新品推薦"]
}
```

### 套裝拆賣 / 多規格

```json
{
  "title": "織金緹花馬面裙套裝",
  "body_html": "<p>含肚兜、瓔珞、馬面裙</p>",
  "variants": [
    {"sku": "龍鳳印花彈力棉肚兜", "price": "350", "inventory_quantity": 10},
    {"sku": "綠色三層造型瓔珞", "price": "350", "inventory_quantity": 10},
    {"sku": "織金緹花金蔥馬面裙", "price": "1000", "inventory_quantity": 5}
  ],
  "collections": ["馬面裙", "新品推薦"]
}
```

### 尺寸規格

```json
{
  "title": "鐵灰色仿花羅旗袍洋裝",
  "body_html": "<p>透氣仿花羅材質</p>",
  "variants": [
    {"sku": "L", "price": "390", "inventory_quantity": 4},
    {"sku": "XL", "price": "690", "inventory_quantity": 5}
  ],
  "collections": ["旗袍"]
}
```

## 已知限制

- **多規格的前台標籤**：透過 API 建立多規格商品時，規格標籤會固定顯示為 "sku"（EasyStore API 限制，無法透過 API 修改）。需到 EasyStore 後台手動改成「大小」或「款式」。
- **分類 ID 寫死**：`easystore_config.py` 中的 `COLLECTION_MAP` 是特定商店的分類 ID。其他商店需要先用 `list_collections` 查到自己的 ID 後修改。

## 檔案結構

```
easystore_server.py   # MCP Server 主程式（10 個 tools）
easystore_api.py      # API 底層呼叫、共用邏輯（含 retry）
easystore_config.py   # 設定（從 .env 讀取）
.env                  # API 金鑰（不進 git）
.env.example          # .env 範本
upload.py             # 獨立的批量上架腳本
products.json         # 商品資料範本
```
