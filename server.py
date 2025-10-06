
import paho.mqtt.client as mqtt
import json
import psutil
from configuration.config import MQTT_SERVER
from configuration.logger import logger
from ai_utils.inference import preform_prediction

message_flag = False

#call backs

def on_connect(client,userData,flags,rc):
    if(rc==0):
        logger.info("Connected Successfully")

        client.subscribe("FACADE-D2S-Topic",qos=1)

def on_message(client, userdata, message):
    try:
        message = json.loads(message.payload)
        logger.info(message)
        response =  preform_prediction(message["img_url"] , message["image_id"])
        logger.info(response)
        print('RAM memory % used:', psutil.virtual_memory()[2])
        
    except Exception as e:
        print(e)


def on_publish(client,userdata,result):
    logger.info("Data Published for Currents")


client = mqtt.Client(client_id="AI-Server")
client.on_message = on_message
client.on_publish = on_publish
client.on_connect = on_connect
client.connect(MQTT_SERVER,1883,60)
client.loop_forever()


   









