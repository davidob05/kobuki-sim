# This script will be run inside of the docker container on the Jetson
# It will build & launch the software
source /root/ugrdv_kobuki/install/setup.bash

# Enter the code directory
pushd /root/code

# Build the software
colcon build
source ./install/setup.bash

# Check if zed_wrapper has been built, if not build it
if [[ $(ls /root/ugrdv_kobuki/install/ | grep "zed" | wc -l) == 0 ]]; then
    pushd /root/ugrdv_kobuki
    colcon build --packages-up-to zed_wrapper
    source /root/ugrdv_kobuki/install/setup.bash
    popd
fi

# Launch the software
ros2 launch kobuki_example kobuki_example.launch.py
# ros2 run kobuki_example kobuki_example
