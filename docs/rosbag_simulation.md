# Kobuki Rosbag Playback (Quick Start)

Build the workspace with `colcon build` and source `install/setup.bash`, then launch:

```bash
ros2 launch kobuki_team_b_code sim_playback.launch.py
```

The launch file brings up Gazebo with the Kobuki URDF and spawns the robot. Rosbag playback is **disabled** by default; enable it with `play_bag:=true` when you want the simulated `/clock` and sensor topics from the recorded dataset.

The launch also starts the `kobuki_team_b_code.drive_bridge` node. It relays standard `cmd_vel` velocity commands to the Gazebo diff-drive plugin **and** to the hardware driver topic (`mobile_base/commands/velocity`), so you can use the same drive commands in simulation and on the real base. Publish a `geometry_msgs/msg/Twist` on `/cmd_vel` and the simulated Kobuki will move.

Edit `kobuki_team_b_code/custom_drive_adapter.py`. Its `CustomDriveAdapter` class is instantiated by `drive_bridge` at runtime, giving you a ready-made place to subscribe to your own message type and convert it into a `Twist` via the provided `publish_twist` helper.

## Rosbag placement
- Drop the rosbag dataset in `rosbag_dataset/<bag_name>/`.
- This repository ignores `*.db3` bag files, so you can copy them straight in without polluting git metadata.
- Maintain the standard rosbag2 layout: a folder containing `metadata.yaml` and one or more `.db3` files (for example `rosbag_dataset/kobuki_dataset/metadata.yaml` + `kobuki_dataset_0.db3`).
- Point the launch file at a different bag with `bag_path:=rosbag_dataset/<bag_name>`.

## Useful launch overrides
- `play_bag`: set to `true` to start `ros2 bag play` alongside Gazebo (default `false`).
- `bag_rate`: slow down or speed up playback (e.g. `bag_rate:=0.5` for half-speed debugging).
- `world`: choose a different Gazebo world file.
- `use_sim_time`: set to `false` if you want to keep system time.

## Rosbag Location
- Last week, Aaron gave us all a sample rosbag, there is a link to access it on the UGRDV Whatsapp groupchat. 
- Follow the instructions of the message and place the rosbag in the correct location outlined above.
- We can hopefully make new rosbags if we get some sort of working code, with different track layouts.

## Seeded cone worlds
- Run `python3 scripts/generate_seeded_cone_world.py --seed 1337 --output worlds/my_track.world` to create a deterministic closed-loop track (with seed-specific bends/doglegs but no self-crossings) bordered by blue (left) and yellow (right) cones, plus an orange gate at start/finish.
- Adjust `--pairs`, `--spacing`, or `--track-width` to reshape the course; the script remembers your seed so future runs reproduce the same layout.
- Launch Gazebo with the generated file via `ros2 launch kobuki_team_b_code sim_playback.launch.py world:=/absolute/path/to/worlds/my_track.world`.

## Curated cone worlds
- Run `python3 scripts/create_manual_tracks.py --output-dir worlds` to generate five hand-tuned layouts (`worlds/track_1.world` ... `worlds/track_5.world`). These tracks were authored manually so the cone placement feels more deliberate than the seeded generator.
- Track lineup:
  - `track_1.world`: standard loop/oval for baseline testing.
  - `track_2.world`: pronounced hairpin that forces tight turnaround.
  - `track_3.world`: alternating left/right switchbacks.
  - `track_4.world`: classic dogleg with an offset straight.
  - `track_5.world`: wide horseshoe shape for long entry/exit arcs.
- Use whichever track you like by pointing the launch file (or Gazebo directly) at `worlds/track_<n>.world`.
