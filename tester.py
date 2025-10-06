
import paho.mqtt.client as mqtt
import json

message_flag = False

#call backs

def on_connect(client,userData,flags,rc):
    if(rc==0):
        print("Connected Successfully")

def on_message(client, userdata, message):
    try:
        message = message.payload
        print(message)
        
    except Exception as e:
        print(e)


def on_publish(client,userdata,result):
    print("Data Published for Currents")


client = mqtt.Client(client_id="tester")
client.on_message = on_message
client.on_publish = on_publish
client.on_connect = on_connect
client.connect("20.68.128.61",1883,60)
client.publish("FACADE-D2S-Topic",json.dumps({"img_url":"https://facadeai.blob.core.windows.net/detection-images/00031b24-31a1-4b70-b9c1-e893b2c86e24_RAW.jpg","image_id":"00031b24-31a1-4b70-b9c1-e893b2c86e24"}),qos=1)



   



