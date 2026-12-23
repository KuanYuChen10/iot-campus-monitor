# 智慧校園實驗室出入口靠近與環境異常監測通報系統

元智大學 115-1 EEB611A「智慧物聯網高階實務」期末專題。

## 專題簡介

實驗室與研討室的使用情形和室內環境，管理者平常看不到。本專題用 Raspberry Pi 5 結合兩種感測器，做到：

- **出入口靠近偵測**：超音波感測器偵測有人走近入口，記錄事件並累計次數。
- **環境異常通報**：DHT11 量測溫度與濕度，超過門檻時透過 LINE 通知管理者，並建議處置（開冷氣、開除濕）。
- **即時儀表板**：Node-RED Dashboard 顯示溫度、濕度、距離與累計靠近次數。
- **資料留存**：事件與環境資料寫入 SQLite，方便事後查詢。

## 整合的技術類別

| 類別 | 本專題的做法 |
|---|---|
| 感測與致動 | DHT11 溫濕度、HC-SR04 超音波 |
| 邊緣運算 | Raspberry Pi 5 上以 Node-RED 做門檻判斷、連續確認、冷卻機制 |
| 網路通訊 | MQTT（Mosquitto）、HTTPS（LINE Messaging API） |
| 資料管理 | SQLite 儲存感測紀錄與靠近事件 |
| 人機互動與視覺化 | Node-RED Dashboard 2.0、LINE 即時通知 |

## 系統架構

![系統架構](docs/architecture.png)

資料流程：

1. `code/mqtt_publisher.py` 讀取感測器，把資料發佈到本機 Mosquitto：
   - `campus/dht11`：每 2 秒一筆，格式 `{"temp": 21.8, "hum": 83}`
   - `campus/ultrasonic`：每 0.5 秒一筆，格式 `{"distance": 200.0}`（單位公分）
2. Node-RED 訂閱這兩個主題，進行判斷：
   - 溫度或濕度超標 → 標記為異常、依冷卻時間決定是否發 LINE
   - 距離連續小於門檻 → 記為一次靠近事件、寫入資料庫、發 LINE
3. 結果顯示在 Dashboard，並寫入 SQLite（`sensor_log`、`approach_log`）。

Node-RED 的實際流程畫面：

![Node-RED 流程](docs/node_red_flow.png)

## 硬體需求

- Raspberry Pi 5
- DHT11 溫濕度感測器
- HC-SR04 超音波感測器（3.3V～5V 版本，Echo 可直接接 3.3V 的 GPIO，不需分壓）
- 杜邦線

### 接線

![接線圖](docs/wiring_diagram.png)

| 感測器 | 感測器腳位 | Raspberry Pi |
|---|---|---|
| DHT11 | DATA | GPIO23（Pin 16） |
| HC-SR04 | Trig | GPIO5（Pin 29） |
| HC-SR04 | Echo | GPIO6（Pin 31） |
| 兩者 | VCC | 3.3V |
| 兩者 | GND | GND |

實體照片：

![接線實體照片](docs/wiring_photo.jpg)

## 軟體需求

- Raspberry Pi OS（Python 3）
- Mosquitto MQTT broker
- Node-RED，及以下額外節點：
  - `@flowfuse/node-red-dashboard`（Dashboard 2.0，開發時使用 1.33.0）
  - `node-red-node-sqlite`（開發時使用 3.0.0）
- Python 套件：見 `requirements.txt`
- LINE Messaging API 的 Channel（需要 Channel access token 與你自己的 User ID）

## 安裝與設定

以下步驟為開發時的環境與做法，各套件版本不同時，指令可能需要調整。

### 1. 安裝 Mosquitto

```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients
sudo systemctl enable --now mosquitto
```

### 2. 安裝 Python 環境

```bash
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
```

`--system-site-packages` 讓虛擬環境可以使用系統已內建的 `gpiozero`。如果執行時出現缺少函式庫的錯誤，依錯誤訊息補裝即可。

### 3. 安裝 Node-RED 與額外節點

依 Node-RED 官方文件在 Raspberry Pi 上安裝後，到「管理調色盤」安裝 `@flowfuse/node-red-dashboard` 與 `node-red-node-sqlite`。

### 4. 匯入流程並設定 LINE（重要）

1. 在 Node-RED 選單選「匯入」，選擇 `node-red/flows.json`。
2. **這份流程檔裡的 LINE 金鑰是佔位符，必須換成你自己的**：雙擊 `Flow 1` 分頁標籤，開啟「環境變數」，設定：

   | 名稱 | 內容 |
   |---|---|
   | `LINE_TOKEN` | 你的 LINE Channel access token（長期） |
   | `LINE_USER_ID` | 要接收通知的 LINE User ID |

3. 資料庫路徑：雙擊任一個 SQLite 節點旁的資料庫設定，把路徑 `/home/rpi5-14/workspace/unit11/campus.db` 改成你自己的路徑（資料夾要先存在）。
4. 按「部署」。
5. 在流程中依序按一次 `建表 sensor_log` 與 `建表 approach_log` 兩個 inject 按鈕，建立資料表。

> 請不要把填入真實 token 的流程匯出後上傳到公開倉庫。本倉庫的 `.gitignore` 已排除 `.env`、`*.db` 等檔案。

## 操作方式

1. 啟動感測器程式（保持執行）：

   ```bash
   source venv/bin/activate
   python code/mqtt_publisher.py
   ```

2. 開啟 Dashboard：`http://<樹莓派 IP>:1880/dashboard/page1`
3. 把手靠近超音波感測器，距離會下降；連續小於門檻後，累計靠近次數加 1，並收到 LINE 通知。
4. 對 DHT11 呼氣讓濕度上升，或加熱讓溫度上升，超過門檻後儀表轉紅，並收到 LINE 異常通知。
5. 驗證資料庫：在 Node-RED 按 `查詢 sensor_log` 或 `查詢 approach_log`，結果會顯示在 debug 視窗。
6. 結束時在終端機按 `Ctrl+C`。

可用 `mosquitto_sub -t "campus/#" -v` 檢查 MQTT 資料有沒有送出。

## 參數設定

這些參數寫在 Node-RED 的 function 節點中，可依場地調整。

| 參數 | 數值 | 說明 | 所在節點 |
|---|---|---|---|
| `TEMP_LIMIT` | 28 °C | 溫度高於此值視為異常 | 判斷超標 |
| `HUM_LIMIT` | 85 % | 濕度高於此值視為異常 | 判斷超標 |
| `COOLDOWN` | 600000 ms（10 分鐘） | 同一種異常在此時間內只通知一次，溫度與濕度各自計時 | 判斷超標 |
| `NEAR_LIMIT` | 80 cm | 距離小於此值視為靠近 | 判斷靠近 |
| `LEAVE_LIMIT` | 100 cm | 距離大於此值視為已離開（遲滯，避免來回觸發） | 判斷靠近 |
| `CONFIRM_COUNT` | 2 | 需連續幾筆小於門檻才算靠近，濾掉單筆雜訊 | 判斷靠近 |
| `MIN_GAP` | 5000 ms | 兩次靠近事件的最短間隔 | 判斷靠近 |
| `NOTIFY_GAP` | 60000 ms | 兩次靠近 LINE 通知的最短間隔，節省每月訊息額度 | 判斷靠近 |

## 成果展示

Dashboard 顯示溫度、濕度、距離與累計靠近次數，超標時儀表轉紅：

![Dashboard 濕度超標](docs/tests/test1_dashboard.png)

LINE 通知範例：

![LINE 通知](docs/tests/test4_line.jpg)

## 測試與驗證

四項測試使用同一組最終門檻。

| 測試 | 目的 | 結果 |
|---|---|---|
| 1. 環境異常通知 | 濕度超過門檻時是否通報 | 對感測器呼氣使濕度升到 86% 以上，儀表轉紅，12:01:08 收到 LINE「濕度過高」；濕度 85% 判為正常、86% 判為異常，邊界行為符合設計 |
| 2. 靠近事件 | 靠近是否正確記錄、計數與通知 | 清空資料表後靠近 5 次，資料庫新增 5 筆、Dashboard 顯示 5，準確率 5/5，誤判 0 次；60 秒內只發 1 則 LINE |
| 3. 冷卻機制 | 持續超標時是否避免洗版 | 14:33:59–14:36:05 共 49 筆資料、47 筆標記為異常，這段期間只發出 1 則 LINE（14:34:21） |
| 4. 溫度異常 | 溫度超標通知與獨立冷卻 | 溫度 29.6 °C 時 15:14:13 收到「溫度過高、建議開冷氣」 |

### 測試過程中修正的問題

- **單筆雜訊被當成靠近**：超音波偶爾出現單筆異常小的讀數。加入「需連續 2 筆小於門檻」（`CONFIRM_COUNT`）後，測試 2 沒有再出現誤判。
- **溫度通知被濕度冷卻擋住**：原本溫度與濕度共用同一個冷卻時間，濕度先通知後，溫度異常在 10 分鐘內發不出去。改成兩者各自計時後，溫度超標立即通知（測試 4 的修正前後紀錄）。

測試截圖在 `docs/tests/`：

| 測試 | 檔案 |
|---|---|
| 1 | `test1_dashboard.png`、`test1_line.jpg` |
| 2 | `test2_dashboard.png`、`test2_db.png`、`test2_line.jpg` |
| 3 | `test3_debug.png`、`test3_db.png`、`test3_line.jpg` |
| 4 | `test4_dashboard.png`、`test4_debug.png`、`test4_line.jpg` |

## 專案結構

```
.
├── README.md
├── requirements.txt
├── .gitignore
├── code/
│   └── mqtt_publisher.py      # 讀感測器並發佈 MQTT
├── node-red/
│   └── flows.json             # Node-RED 流程（LINE 金鑰為佔位符）
└── docs/
    ├── architecture.png       # 系統架構圖
    ├── node_red_flow.png      # Node-RED 流程畫面
    ├── wiring_diagram.png     # 接線圖
    ├── wiring_photo.jpg       # 接線實體照片
    └── tests/                 # 測試截圖
```

## 已知限制

- DHT11 精度有限，剛啟動時偶爾第一筆讀值異常。
- 濕度門檻 85% 在潮濕的環境中容易觸發，部署時應依現場環境調整。
- LINE 免費方案有每月推播額度，因此設計了冷卻與通知間隔，測試完請停止感測器程式。
- 靠近次數的 Dashboard 數字在資料表被清空後，要等到下一次靠近事件才會更新。
- 目前只在單一樹莓派上本機運作，未接雲端。

## 資安說明

- 本倉庫**不包含** LINE Channel access token、Channel secret、User ID 等機密資訊。
- `node-red/flows.json` 內的 `LINE_TOKEN`、`LINE_USER_ID` 都是佔位符，使用前需自行填入。
- 資料庫檔案不上傳。

## 參考資料

1. LINE Developers, "Messaging API reference: Send push message," <https://developers.line.biz/en/reference/messaging-api/#send-push-message>
2. Node-RED, "Node-RED Documentation," <https://nodered.org/docs/>
3. FlowFuse, "Node-RED Dashboard 2.0," <https://dashboard.flowfuse.com/>
4. Eclipse Mosquitto, "Eclipse Mosquitto: An open source MQTT broker," <https://mosquitto.org/>
5. Eclipse Paho, "Paho MQTT Python Client," <https://eclipse.dev/paho/files/paho.mqtt.python/html/>
6. gpiozero, "DistanceSensor (HC-SR04)," <https://gpiozero.readthedocs.io/en/stable/api_input.html#distancesensor-hc-sr04>
