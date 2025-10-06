import cv2
import numpy as np
from detectron2.utils.visualizer import Visualizer, MetadataCatalog
import urllib.request as ur
from azure.storage.blob import ContainerClient
from configuration.config import PREDICTOR  , BLOB_CONFIG , db
from bson import ObjectId
import os 
from PIL import Image
import random


def preform_prediction(img_url , image_id):

    req = ur.urlopen(img_url)
    arr = np.asarray(bytearray(req.read()), dtype=np.uint8)
    img = cv2.imdecode(arr, -1)
    outputs = PREDICTOR(img)
    instances = outputs["instances"]
  
    v = Visualizer(img[:, :, ::-1], MetadataCatalog.get("crack_detection"), scale=1.2)
    v = v.draw_instance_predictions(outputs["instances"].to("cpu"))

    # Get the visualized image
    output_image = v.get_image()[:, :, ::-1]

    # # Save the visualized image
    output_image_path = f"temp_files/{image_id}.jpg"  # Replace with your desired output path
    cv2.imwrite(output_image_path, output_image)
    
    predictions = []
    classes = {
                0:"GU-Shattered",
                1:"Gasket short",
                2:"Glass-Fracture",
                3:"Glass-Shell",
                4:"Mech-Corrosion",
                5:"Mech-Missing",
                6:"Mech-NFE",
                7:"Steelwork-Corrosion",
                8:"Stonework-Fracture"
            }
    for x in range(0,len(instances)):
        information = instances[x].get_fields()
        boxes = list(information['pred_boxes'])[0].cpu().numpy().tolist()
        scores = information['scores'].cpu().numpy().tolist()
        pred_classes = information['pred_classes'].cpu().numpy().tolist()
        predictions.append({"boxes":boxes,"scores":scores,"pred_classes":classes[pred_classes[0]],"status":True })

    # upload to azure blob storage
    container_client = ContainerClient.from_connection_string(BLOB_CONFIG['azure_storage_connectionstring'] ,BLOB_CONFIG['detection-images_container_name'] )
    blob_client = None
    thumbnail_url = create_thumbnail(output_image_path,container_client,image_id)
    with open(output_image_path, mode="rb") as data:
        blob_client = container_client.upload_blob(name=f"{image_id}_PRED.jpg", data=data, overwrite=True)
    os.remove(output_image_path)
    return {"url":blob_client.url , "prediction":predictions , "thumbnailUrl":thumbnail_url}


def draw_boxes(img, boxes_info):
    
    line_width = 3

    #Annotation load from file
    
    # Draw each box on the image with label, ID, and confidence
    for box_info in boxes_info:
        xmin, ymin, xmax, ymax, confidence, label = box_info
      
        meta_data = f"{label} {int(confidence*100)}"
        
        img = plot_one_box([int(xmin), int(ymin), int(xmax), int(ymax)], img , label = meta_data)

    
    return img

def plot_one_box(x, img, color=None, label=None, line_thickness=None):
    # Plots one bounding box on image img
    tl = line_thickness or round(0.002 * (img.shape[0] + img.shape[1]) / 2) + 1  # line/font thickness
    color = color or [random.randint(0, 255) for _ in range(3)]
    c1, c2 = (int(x[0]), int(x[1])), (int(x[2]), int(x[3]))
    cv2.rectangle(img, c1, c2, color, thickness=tl, lineType=cv2.LINE_AA)

    if label:
        tf = max(tl - 1, 1)  # font thickness
        t_size = cv2.getTextSize(label, 0, fontScale=tl / 5, thickness=tf)[0]
        c2 = c1[0] + t_size[0], c1[1] - t_size[1] - 3
        cv2.rectangle(img, c1, c2, color, -1, cv2.LINE_AA)  # filled
        cv2.putText(img, label, (c1[0], c1[1] - 2), 0, tl / 5, [225, 255, 255], thickness=tf, lineType=cv2.LINE_AA)

    return img  

def edit_prediction(prediciton_data):
    req = ur.urlopen(prediciton_data['rawImageUrl'])
    arr = np.asarray(bytearray(req.read()), dtype=np.uint8)
    img = cv2.imdecode(arr, -1) # 'Load it as it is'
    for pred in prediciton_data['predictions']:
        if(pred['status']==True):
            boxes = pred['boxes']
            boxes.append(pred['scores'][0])
            boxes.append(pred['pred_classes'][0])
            img = draw_boxes(img, [boxes])
    
    image_id = prediciton_data['rawImageUrl'].replace("https://facadeai.blob.core.windows.net/detection-images/","")
    image_id = image_id.replace("_RAW.jpg","")
    output_image_path = f"temp_files/{image_id}.jpg"  # Replace with your desired output path
    cv2.imwrite(output_image_path, img)  
    container_client = ContainerClient.from_connection_string(BLOB_CONFIG['azure_storage_connectionstring'] ,BLOB_CONFIG['detection-images_container_name'] )
    blob_client = None
    thumbnail_url = create_thumbnail(output_image_path,container_client,image_id)
    with open(output_image_path, mode="rb") as data:
        blob_client = container_client.upload_blob(name=f"{prediciton_data['image_id']}_PRED.jpg", data=data, overwrite=True)
    os.remove(output_image_path)
    result = db['images'].update_one({"_id": ObjectId(prediciton_data['image_id'])}, {"$set": {
        "predictions": prediciton_data['predictions'],
        "predictedImageUrl":blob_client.url,
        "thumbnailUrl":thumbnail_url
    }})

    return {"url":blob_client.url}


def create_thumbnail(image_path,container_client,image_id):
    blob_client = None
    output_image_path = f"temp_files/{image_id}.jpeg"
    
    with Image.open(image_path) as img:
        img.save(output_image_path, 'JPEG', quality=10)

    with open(output_image_path, mode="rb") as data:
        blob_client = container_client.upload_blob(name=f"{image_id}_THUMBNAIL.jpeg", data=data, overwrite=True)
    
    os.remove(output_image_path)
    return blob_client.url