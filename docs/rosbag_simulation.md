# Kobuki Rosbag Playback (Quick Start)

Build the workspace with `colcon build` and source `install/setup.bash`, then launch:

```bash
ros2 launch kobuki_team_b_code sim_playback.launch.py
```

The launch file brings up Gazebo with the Kobuki URDF, spawns the robot, and replays the bundled ZED2 rosbag with `/clock` enabled. Playback loops by default, so you can keep testing without restarting the simulator.

The launch also starts the `kobuki_team_b_code.drive_bridge` node. It relays standard `cmd_vel` velocity commands to the Gazebo diff-drive plugin **and** to the hardware driver topic (`mobile_base/commands/velocity`), so you can use the same drive commands in simulation and on the real base. Publish a `geometry_msgs/msg/Twist` on `/cmd_vel` and the simulated Kobuki will move.

Edit `kobuki_team_b_code/custom_drive_adapter.py`. Its `CustomDriveAdapter` class is instantiated by `drive_bridge` at runtime, giving you a ready-made place to subscribe to your own message type and convert it into a `Twist` via the provided `publish_twist` helper.

## Rosbag placement
- Drop the rosbag dataset in `rosbag_dataset/<bag_name>/`.
- This repository ignores `*.db3` bag files, so you can copy them straight in without polluting git metadata.
- Maintain the standard rosbag2 layout: a folder containing `metadata.yaml` and one or more `.db3` files (for example `rosbag_dataset/kobuki_dataset/metadata.yaml` + `kobuki_dataset_0.db3`).
- Point the launch file at a different bag with `bag_path:=rosbag_dataset/<bag_name>`.

## Useful launch overrides
- `bag_rate`: slow down or speed up playback (e.g. `bag_rate:=0.5` for half-speed debugging).
- `world`: choose a different Gazebo world file.
- `use_sim_time`: set to `false` if you want to keep system time.

## Rosbag Location
- Last week, Aaron gave us all a sample rosbag, there is a link to access it on the UGRDV Whatsapp groupchat. 
- Follow the instructions of the message and place the rosbag in the correct location outlined above.
- We can hopefully make new rosbags if we get some sort of working code, with different track layouts.
