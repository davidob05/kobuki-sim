# Kobuki Rosbag Playback (Quick Start)

Build the workspace with `colcon build` and source `install/setup.bash`, then launch:

```bash
ros2 launch kobuki_team_b_code sim_playback.launch.py
```

The launch file brings up Gazebo with the Kobuki URDF, spawns the robot, and replays the bundled ZED2 rosbag with `/clock` enabled. Playback loops by default, so you can keep testing without restarting the simulator.

## Rosbag placement
- Drop your rosbag2 dataset in `rosbag_dataset/<bag_name>/`.
- This repository ignores `*.db3` bag files, so you can copy them straight in without polluting git metadata.
- Maintain the standard rosbag2 layout: a folder containing `metadata.yaml` and one or more `.db3` files (for example `rosbag_dataset/kobuki_dataset/metadata.yaml` + `kobuki_dataset_0.db3`).
- Point the launch file at a different bag with `bag_path:=rosbag_dataset/<bag_name>`.

## Useful launch overrides
- `bag_rate`: slow down or speed up playback (e.g. `bag_rate:=0.5` for half-speed debugging).
- `world`: choose a different Gazebo world file.
- `use_sim_time`: set to `false` if you want to keep system time.
