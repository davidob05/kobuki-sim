# Kobuki Simulation Workspace

ROS 2 Humble workspace for running a simulated Kobuki around cone tracks in Gazebo. It bundles:
- Curated cone tracks generated from `scripts/create_manual_tracks.py`.
- Launch files to start Gazebo, spawn the robot, and bridge `/cmd_vel`.
- An auto-loaded “teammate” stack in `kobuki_matthew_test_code` (controller, lane planner, YOLO stub).

## Prerequisites
- Ubuntu 22.04 with ROS 2 Humble desktop (Gazebo, `colcon`, `rclpy`, `gazebo_ros`).
- `rosdep` initialized (`sudo rosdep init` once; `rosdep update` per workspace).
- Build tools and Gazebo plugins:
  ```bash
  sudo apt update
  sudo apt install python3-colcon-common-extensions python3-rosdep \
       ros-humble-gazebo-ros ros-humble-joint-state-publisher-gui
  ```

## Install dependencies
From the repo root:
```bash
rosdep install --from-paths . --ignore-src --rosdistro humble -r -y
```

## Build and run
Quick path (rebuilds, generates worlds if missing, and launches Gazebo):
```bash
./setup/start_sim.bash 5    # use any track id; defaults to 1 if omitted
```
The script:
1. Generates worlds (`scripts/create_manual_tracks.py`) into `worlds/track_*.world` if none exist yet.
2. Runs `colcon build --symlink-install` for this package plus `kobuki_matthew_test_code` (and `ugrdv_kobuki_msgs` if present).
3. Launches `launch/sim_playback.launch.py` with the requested world.

Manual launch (after `colcon build` and `source install/setup.bash`):
```bash
ros2 launch kobuki_team_b_code sim_playback.launch.py \
  world:=$(pwd)/worlds/track_5.world use_user_code:=true
```
- `use_user_code:=false` skips loading the bundled teammate nodes.
- Override `use_sim_time` if you need to disable simulated clock.
- `ROS_LOG_DIR=$(pwd)/log/latest` in front of the command keeps logs per run.

## Worlds
- Tracks are defined in `scripts/create_manual_tracks.py` (currently 1–6). `start_sim.bash` generates them if missing; regenerate manually if you change the script:
  ```bash
  python3 scripts/create_manual_tracks.py --output-dir worlds
  ```

## How the launch works
- `sim_playback.launch.py` starts Gazebo with the selected world, publishes the URDF via `robot_description_builder`, spawns the robot (`kobuki_spawner`), and bridges `/cmd_vel` to both the sim and the hardware topic via `drive_bridge`.
- `drive_bridge` parameters: `input_topic` (default `cmd_vel`), `output_topics` (default `["cmd_vel", "mobile_base/commands/velocity"]`).
- If `use_user_code:=true`, `user_pipeline` starts and auto-loads bundled teammates from `kobuki_matthew_test_code`: `KobukiController`, `LaneBuilder` (cone-based lane follower), and `YoloCam` stub. There is no default user hook file in this repo.

## Custom drive mapping
- `kobuki_team_b_code/custom_drive_adapter.py` is optional; if you add it, `drive_bridge` will import it to convert your custom commands into `Twist` before relaying.

## Bundled teammate stack (optional)
- Lives in `kobuki_matthew_test_code`. Auto-started by `user_pipeline` unless you pass `use_user_code:=false`.
- `LaneBuilder` processes `/cone_detections` (Float32MultiArray of detections) and publishes `/driving_params` (linear, angular).
- `KobukiController` converts `/driving_params` to `/cmd_vel` and `/ugrdv_kobuki/drive_command`.
- `path_planning.py` contains heuristics for lap counting (orange cones), lane-centering, and safety margins; set `laps_to_run` parameter to change how many laps before stopping.
- `YoloCam` is a placeholder camera/detector publisher; replace or extend as needed.

## Other nodes and tools
- `kobuki_team_b_code/simple_spawner.py` (`kobuki_spawner`): spawns the robot entity when `robot_description` is published.
- `kobuki_team_b_code/drive_bridge.py`: relays `/cmd_vel` to sim and hardware topics; loads `custom_drive_adapter` if present.

## Topics of interest
- Command: `/cmd_vel` (bridged to `mobile_base/commands/velocity`).
- Kobuki driver (hardware shim) topics: `/ugrdv_kobuki/drive_command`, odom, wheel states, battery (published by `kobuki/ugrdv_kobuki_ros` if running hardware driver).
- Detection input expected by `LaneBuilder`: `/cone_detections` as Float32MultiArray of `[x, y, w, h, class_id, confidence]`.

## Tips
- Rebuild after editing Python/launch/URDF: `colcon build --symlink-install && source install/setup.bash`.
- Inspect launch args: `ros2 launch kobuki_team_b_code sim_playback.launch.py --show-arguments`.
- Use `rviz2` and `gazebo` GUI to debug TF, collisions, and sensor views.

## Troubleshooting
- Gazebo not launching: confirm `gazebo_ros` installed and sourced Humble setup.
- Robot not moving: check `/cmd_vel` is published; verify `drive_bridge` is running (`ros2 node list`).
- Worlds missing: regenerate with `python3 scripts/create_manual_tracks.py --output-dir worlds`.
