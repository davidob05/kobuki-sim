# Kobuki Rosbag Playback (Quick Start)

To try the recorded ZED2 data inside Gazebo, build the workspace with `colcon build`, source `install/setup.bash`, and then run:

```bash
ros2 launch kobuki_team_b_code sim_playback.launch.py
```

This launch script opens Gazebo, spawns the Kobuki, and replays the bundled rosbag. Use it to exercise your perception nodes without touching the real robot.
