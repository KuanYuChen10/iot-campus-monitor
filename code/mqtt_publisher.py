# 匯入 time 模組，用來計時與暫停
import time
# 匯入 json 模組，用來把資料轉成 JSON 文字
import json
# 匯入 board 模組，用名稱（例如 D23）指定樹莓派腳位
import board
# 匯入 adafruit_dht 模組，用來讀取 DHT11
import adafruit_dht
# 從 gpiozero 匯入 DistanceSensor，用來讀超音波距離
from gpiozero import DistanceSensor
# 匯入 paho 的 mqtt 模組並簡稱 mqtt，用來發送 MQTT 訊息
import paho.mqtt.client as mqtt

# MQTT broker 的位址，broker 就在這台樹莓派上，所以用 localhost
BROKER = "localhost"
# MQTT broker 的連接埠，預設是 1883
PORT = 1883
# 溫濕度資料要發佈到的主題（topic）
TOPIC_DHT = "campus/dht11"
# 超音波距離資料要發佈到的主題
TOPIC_ULTRA = "campus/ultrasonic"

# 建立 DHT11 物件 dht，資料線接在 GPIO23
dht = adafruit_dht.DHT11(board.D23)
# 建立超音波物件 ultra，Echo 接 GPIO6、Trig 接 GPIO5，最大量測 2 公尺
ultra = DistanceSensor(echo=6, trigger=5, max_distance=2)

# 建立 MQTT 客戶端 client（paho 2.x 需要指定回呼 API 版本）
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
# 連線到 broker
client.connect(BROKER, PORT)
# 啟動背景執行緒，負責處理 MQTT 的網路收發
client.loop_start()

# 記錄上一次讀 DHT11 的時間，設 0 讓第一輪就會去讀
last_dht_time = 0

# 外層 try：讓 Ctrl+C 結束時可以乾淨收尾
try:
    # 無限迴圈，讓程式一直重複量測與發送
    while True:
        # 讀超音波距離（單位公尺）乘 100 換成公分，並四捨五入到小數 1 位
        distance_cm = round(ultra.distance * 100, 1)
        # 把距離包成字典，方便轉成 JSON
        payload_ultra = {"distance": distance_cm}
        # 把字典轉成 JSON 文字，發佈到超音波主題
        client.publish(TOPIC_ULTRA, json.dumps(payload_ultra))
        # 在終端機印出剛發送的距離，方便確認
        print(f"[超音波] {payload_ultra}")

        # 取得現在的時間（秒）
        now = time.time()
        # 如果距離上次讀 DHT11 已經超過 2 秒，才再讀一次
        if now - last_dht_time >= 2:
            # 更新上一次讀 DHT11 的時間
            last_dht_time = now
            # 內層 try：DHT11 偶爾會讀取失敗，避免程式當掉
            try:
                # 讀取溫度（攝氏）
                temperature = dht.temperature
                # 讀取相對濕度（%）
                humidity = dht.humidity
                # 把溫濕度包成字典
                payload_dht = {"temp": temperature, "hum": humidity}
                # 把字典轉成 JSON 文字，發佈到溫濕度主題
                client.publish(TOPIC_DHT, json.dumps(payload_dht))
                # 在終端機印出剛發送的溫濕度
                print(f"[DHT11] {payload_dht}")
            # 如果這次讀取出錯，就跳到這裡
            except RuntimeError as error:
                # 印出錯誤原因，略過這一輪，下次再讀
                print(f"DHT11 讀取失敗，略過：{error.args[0]}")

        # 暫停 0.5 秒，控制超音波的發送頻率
        time.sleep(0.5)
# 按下 Ctrl+C 時會跳到這裡
except KeyboardInterrupt:
    # 印出結束訊息
    print("結束程式")
# 不論如何結束，最後都會執行這裡
finally:
    # 停止 MQTT 背景執行緒
    client.loop_stop()
    # 中斷與 broker 的連線
    client.disconnect()
    # 釋放 DHT11 佔用的資源
    dht.exit()
    # 釋放超音波佔用的資源
    ultra.close()
