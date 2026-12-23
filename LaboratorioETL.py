import pandas as pd
import glob
import xml.etree.ElementTree as ET
from datetime import datetime

#Extraccion

def extract_csv (file_to_process):
    dataframe = pd.read_csv(file_to_process)
    return dataframe

def extract_json(file_to_process):
    dataframe = pd.read_json(file_to_process, lines=True)
    return dataframe

def extract_xml(file_to_process): 
    dataframe = pd.DataFrame(columns=["name", "height", "weight"]) 
    tree = ET.parse(file_to_process) 
    root = tree.getroot() 
    for person in root: 
        name = person.find("name").text 
        height = float(person.find("height").text) 
        weight = float(person.find("weight").text) 
        dataframe = pd.concat([dataframe, pd.DataFrame([{"name":name, "height":height, "weight":weight}])], ignore_index=True) 
    return dataframe 

def extract():
    extracted_data = pd.DataFrame(columns=['name','height','weight']) #Crea un datadrame vacio para mantener la informacion extraida

    #procesa todos los csv excepto el archivo destino
    for csvfile in glob.glob("*.csv"):
        if csvfile != target_file: #verifica que el archivo no sea el destino
            extracted_data = pd.concat([extracted_data, pd.DataFrame(extract_csv(csvfile))], ignore_index=True)

    #Procesa los archivos json
    for jsonfile in glob.glob("*.json"):
        extracted_data = pd.concat([extracted_data, pd.DataFrame(extract_json(jsonfile))], ignore_index=True)

    #Procesa los archivos xml
    for xmlfile in glob.glob("*.xml"):
        extracted_data = pd.concat([extracted_data, pd.DataFrame(extract_xml(xmlfile))], ignore_index=True)

    return extracted_data

#Transformacion

def transform(data):
    #Convertir pulgadas en metros y ponerlo con 2 decimales, 1 pulgada es .0254 mts
    data['height'] = round(data.height * .0254,2)

    #Convertir libras en kilogramos y dejarlo con 2 decimales, 1 libra son .0.45359237 kg
    data['weight'] = round(data.weight * .45359237,2)

    return data

#Carga y almacenamiento

def load_data(target_file, transformed_data):
    transformed_data.to_csv(target_file)

def log_progress(message):
    timestamp_format = '%Y-%m-%d-%H:%M:%S' #AÑO - MES - DIA - HORA - MINUTO - SEGUNDO
    now = datetime.now() #Obtener el datatime actual
    timestamp = now.strftime(timestamp_format)
    with open(log_file,'a') as f:
        f.write(timestamp + ',' + message + '\n')

#Inicio del proceso

log_file = "log_file.txt"
target_file = "transformed_data.csv"

# Log the initialization of the ETL process 
log_progress("ETL Job Started") 
 
# Log the beginning of the Extraction process 
log_progress("Extract phase Started") 
extracted_data = extract() 
 
# Log the completion of the Extraction process 
log_progress("Extract phase Ended") 
 
# Log the beginning of the Transformation process 
log_progress("Transform phase Started") 
transformed_data = transform(extracted_data) 
print("Transformed Data") 
print(transformed_data) 
 
# Log the completion of the Transformation process 
log_progress("Transform phase Ended") 
 
# Log the beginning of the Loading process 
log_progress("Load phase Started") 
load_data(target_file,transformed_data) 
 
# Log the completion of the Loading process 
log_progress("Load phase Ended") 
 
# Log the completion of the ETL process 
log_progress("ETL Job Ended") 
