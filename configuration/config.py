from dotenv import load_dotenv
import os
from detectron2.engine import DefaultPredictor
from detectron2.data import MetadataCatalog
from detectron2 import model_zoo
from detectron2.config import get_cfg
import yaml
from pathlib import Path
from ultralytics import YOLO
import pymongo
import sys
from configuration.logger import logger

load_dotenv()



def load_blob_config():
    dir_root = "./configuration/blob_config.yaml"
    with open(dir_root,"r") as yamlfile:
        return yaml.load(yamlfile, Loader=yaml.FullLoader)

def load_predictor():

    # Define your custom class names
    class_names = ['GU-Shattered','Gasket short', 'Glass-Fracture', 'Glass-Shell', 'Mech-Corrosion', 'Mech-Missing', 'Mech-NFE', 'Steelwork-Corrosion','Stonework-Fracture']

    # Create metadata for your custom classes
    metadata = MetadataCatalog.get("crack_detection")
    metadata.thing_classes = class_names

    MetadataCatalog.get("crack_detection").set(thing_classes=class_names)
    cfg = get_cfg()
    cfg.merge_from_file(model_zoo.get_config_file("COCO-Detection/faster_rcnn_X_101_32x8d_FPN_3x.yaml"))
    cfg.MODEL.DEVICE = 'cpu' # cpu
    cfg.MODEL.ROI_HEADS.NUM_CLASSES = 9
    cfg.MODEL.WEIGHTS = "./vision_models/model_final.pth"
    cfg.MODEL.ROI_HEADS.SCORE_THRESH_TEST = 0.5   # set the testing threshold for this model
    predictor = DefaultPredictor(cfg)
    return cfg , predictor


CFG , PREDICTOR = load_predictor()
BLOB_CONFIG = load_blob_config()
MONGODB_URI = os.environ.get("MONGODB_URI")
MQTT_SERVER =  os.environ.get("MQTT_SERVER")


try:
    myclient = pymongo.MongoClient(MONGODB_URI, maxPoolSize=20)
    db = myclient["Facade_DB"]

    try:
        db = myclient["Facade_DB"]
        record = db['db_connections'].find_one({'user_id':"AI-Model"})
        if(record==None):
            column = db["db_connections"]
            document = {"user_id": "Backend", "Connected": True}
            column.insert_one(document)
    except:
        pass
    
    server_info = myclient.server_info()
    logger.info("Database connected")
   
except Exception as e:
    logger.error(f"Cannot connect to database : {e}")
    sys.exit("Exiting the code as database is not available")