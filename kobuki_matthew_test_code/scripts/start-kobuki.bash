# This script should be called on the Jetson to start the docker container and run the software
# If the YOLO nets are not downloaded, then download them
if [[ ! (-a $(pwd)/../yolov4-tiny-ugrdv-416.cfg) ]]; then
    wget "http://ugrdv-yolo-data.s3.amazonaws.com/yolov4-tiny-ugrdv-416.cfg" -O $(pwd)/../yolov4-tiny-ugrdv-416.cfg
    wget "http://ugrdv-yolo-data.s3.amazonaws.com/yolov4-tiny-ugrdv-416_best.weights" -O $(pwd)/../yolov4-tiny-ugrdv-416_best.weights
fi

# Start docker container with folder mounted to /root/code
# You can mount to any folder in /root/* but please note that /root/ugrdv_kobuki is reserved
sudo docker run -it -v $(pwd)/../:/root/code --gpus all --privileged ugrdv-kobuki:latest /bin/bash -i /root/code/scripts/start-software.bash
