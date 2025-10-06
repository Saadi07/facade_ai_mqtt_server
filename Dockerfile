FROM python:3.10.13-bullseye

RUN apt-get update -y

# gcc compiler and opencv prerequisites
RUN apt-get -y install nano git build-essential libglib2.0-0 libsm6 libxext6 libxrender-dev sudo cmake ninja-build

# Detectron2 prerequisites
RUN pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
RUN pip3 install cython
RUN pip3 install -U 'git+https://github.com/cocodataset/cocoapi.git#subdirectory=PythonAPI'
RUN pip3 install -U 'git+https://github.com/facebookresearch/fvcore'

RUN git clone https://github.com/facebookresearch/detectron2 detectron2_repo 
RUN pip3 install -e detectron2_repo

WORKDIR /app
COPY . .
RUN pip3 install -r requirements.txt
EXPOSE 8000
CMD ["gunicorn","-w","1","-k","uvicorn.workers.UvicornWorker","--bind","0.0.0.0:8000","app:app"]