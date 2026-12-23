import network, time, json, dht, machine, ubinascii
from machine import Pin
from umqtt.simple import MQTTClient

STUDENT_ID = "YOUR_STUDENT_ID"
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "mqtt.clearsky.idv.tw"  
MQTT_PORT = 1883
MQTT_USER = "YOUR_MQTT_USER"
MQTT_PASS = "YOUR_MQTT_PASSWORD"
CLIENT_ID = STUDENT_ID.encode()         
TOPIC = (STUDENT_ID + "/aita/esp32/dht11").encode()

DHT_PIN = 4
GREEN_LED = 18
BLUE_LED = 19
RED_LED = 21
BUZZER_PIN = 22
INTERVAL = 10                          

sensor = dht.DHT11(Pin(DHT_PIN))
green = Pin(GREEN_LED, Pin.OUT)
blue = Pin(BLUE_LED, Pin.OUT)
red = Pin(RED_LED, Pin.OUT)
buzzer = Pin(BUZZER_PIN, Pin.OUT)
buzzer.value(1)

def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    if not wlan.isconnected():
        raise RuntimeError("Wi-Fi connect failed")
    print("Wi-Fi IP:", wlan.ifconfig()[0])

def mqtt_connect():
    c = MQTTClient(CLIENT_ID, MQTT_BROKER, port=MQTT_PORT,
                   user=MQTT_USER, password=MQTT_PASS, keepalive=60)
    c.connect()
    print("MQTT connected:", MQTT_BROKER)
    return c

def main():
    wifi_connect()
    client = mqtt_connect()
    while True:
        try:
            sensor.measure()
            t = sensor.temperature()
            h = sensor.humidity()
            if t is None or h is None:
                print("Sensor data error")
                time.sleep(2)
                continue
            if h >= 70:
                status = "HIGH"
                green.off()
                blue.off()
                red.on()
                buzzer.value(0)
                
            elif h >= 50:
                status = "WARNING"
                green.off()
                blue.on()
                red.off()
                buzzer.value(1)
                
            else:
                status = "NORMAL"
                green.on()
                blue.off()
                red.off()
                buzzer.value(1)
                
        except OSError as e:
            print("DHT11 read error:", e)
            time.sleep(2)
            continue

        payload = json.dumps({
            "temp": t,
            "hum": h,
            "status": status
        })
        
        try:
            client.publish(TOPIC, payload)
            print("Published:", payload)
        except OSError as e:
            print("MQTT error, reconnecting:", e)
            try:
                client.disconnect()
            except Exception:
                pass
            time.sleep(5)
            try:
                wifi_connect()
                client = mqtt_connect()
            except Exception as e2:
                print("Reconnect failed:", e2)

        time.sleep(INTERVAL)
if __name__=="__main__":
    main()