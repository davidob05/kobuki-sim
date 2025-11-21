# Kobuki Simulation Workspace

This repository packages a ROS 2 Humble workspace that brings up Gazebo with a Kobuki base, curated cone worlds, and a simple drive bridge so your team can focus on perception and path-planning logic.

## Prerequisites
- Ubuntu 22.04 with [ROS 2 Humble](https://docs.ros.org/en/humble/Installation.html) desktop installed (provides `rclpy`, Gazebo, `colcon`, etc.).
- `rosdep` initialised (`sudo rosdep init` once per machine, `rosdep update` per workspace).
- Common build tools:
  ```bash
  sudo apt update
  sudo apt install python3-colcon-common-extensions python3-rosdep \
       ros-humble-gazebo-ros ros-humble-joint-state-publisher-gui
  ```
  Any other dependencies are resolved automatically through `rosdep`.

## Setup (run from the repository root)
1. Install missing ROS packages and Gazebo plugins:
   ```bash
   rosdep install --from-paths . --ignore-src --rosdistro humble -r -y
   ```
2. Build and source the workspace (repeat whenever you change Python or launch files):
   ```bash
   colcon build --symlink-install
   source install/setup.bash
   ```
3. (One-time) generate the curated cone worlds shipped with the simulator:
   ```bash
   python3 scripts/create_manual_tracks.py --output-dir worlds
   ```

## Running the Simulator
1. Quick start: from the repo root, launch Gazebo via the helper script (defaults to `track_1.world`):
   ```bash
   ./setup/start_sim.bash 5
   ```
   Replace `5` with any generated track number; omit it to use `track_1.world`.
2. Manual launch alternative:
   ```bash
   ros2 launch kobuki_team_b_code sim_playback.launch.py \
       world:=$(pwd)/worlds/track_5.world
   ```
   Add `ROS_LOG_DIR=$(pwd)/log/latest` in front if you want per-run logs. Pass `use_user_code:=false` if you want to disable the user pipeline for debugging.
- The Kobuki listens on `/cmd_vel` (mirrored to `mobile_base/commands/velocity`), so point your controller there once you bring up your perception/path-planning stack.

## Where to Plug In Custom Logic
- Drop your perception/plan/control code into `kobuki_team_b_code/user_code/pipeline.py` (or import helpers from that directory). The `user_pipeline` node is started automatically by `sim_playback.launch.py` and calls your `setup(node, publish_twist)` so you can create subscriptions/timers and publish `Twist` to `/cmd_vel` via the helper.
- Prefer publishing on `/cmd_vel`; the `drive_bridge` node relays it to all required topics.
- If your team uses a non-standard drive command elsewhere, you can still edit `kobuki_team_b_code/custom_drive_adapter.py` to map it into a `Twist`, but most teams can stick to `user_code/pipeline.py`.
- Perception/path-planning nodes can subscribe to the simulated sensors spawned automatically by `kobuki_standalone.urdf.xacro`.

## Troubleshooting
- `ros2 launch kobuki_team_b_code sim_playback.launch.py --show-arguments` displays the available launch parameters (`world`, `use_sim_time`).
- Use `ros2 topic list`, `ros2 node list`, and `ros2 topic echo /rosout` to confirm nodes are alive.
- If the robot jitters without moving, ensure you have rebuilt after URDF changes (`colcon build && source install/setup.bash`) so Gazebo loads the latest model.
