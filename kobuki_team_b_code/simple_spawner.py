"""Minimal robot spawner that avoids the gazebo_ros lxml dependency."""

from __future__ import annotations

import math
from typing import List, Optional

import rclpy
from gazebo_msgs.srv import SpawnEntity
from geometry_msgs.msg import Pose
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.task import Future
from std_msgs.msg import String


def _rpy_to_quaternion(roll: float, pitch: float, yaw: float) -> tuple[float, float, float, float]:
    """Convert Euler angles to a quaternion."""
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)
    w = cr * cp * cy + sr * sp * sy
    x = sr * cp * cy - cr * sp * sy
    y = cr * sp * cy + sr * cp * sy
    z = cr * cp * sy - sr * sp * cy
    return x, y, z, w


class KobukiSpawner(Node):
    """Subscribe to robot_description and spawn the entity once Gazebo is ready."""

    def __init__(self) -> None:
        super().__init__("kobuki_spawner")

        self.declare_parameter("entity_name", "kobuki")
        self.declare_parameter("description_topic", "robot_description")
        self.declare_parameter("robot_namespace", "")
        self.declare_parameter("reference_frame", "world")
        self.declare_parameter("spawn_service", "/spawn_entity")
        self.declare_parameter("initial_pose", [0.0, 0.0, 0.0, 0.0, 0.0, 0.0])

        self._entity_name = self.get_parameter("entity_name").value
        self._description_topic = self.get_parameter("description_topic").value
        self._robot_ns = self.get_parameter("robot_namespace").value
        self._reference_frame = self.get_parameter("reference_frame").value
        self._spawn_service = self.get_parameter("spawn_service").value
        self._initial_pose = list(self.get_parameter("initial_pose").value)

        self._description_xml: Optional[str] = None
        self._spawn_future = None
        self._completion_future: Future = Future()

        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, self._description_topic, self._on_description, qos)

        self._spawn_client = self.create_client(SpawnEntity, self._spawn_service)
        self._spawn_timer = self.create_timer(0.2, self._try_spawn)
        self._last_wait_log = self.get_clock().now()
        self.get_logger().info(
            f"Waiting for '{self._description_topic}' and {self._spawn_service} to spawn "
            f"'{self._entity_name}'."
        )

    @property
    def completion_future(self):
        return self._completion_future

    def _build_pose(self) -> Pose:
        pose = Pose()
        x, y, z, roll, pitch, yaw = (self._initial_pose + [0.0] * 6)[:6]
        pose.position.x = x
        pose.position.y = y
        pose.position.z = z
        qx, qy, qz, qw = _rpy_to_quaternion(roll, pitch, yaw)
        pose.orientation.x = qx
        pose.orientation.y = qy
        pose.orientation.z = qz
        pose.orientation.w = qw
        return pose

    def _on_description(self, msg: String) -> None:
        first_description = self._description_xml is None
        self._description_xml = msg.data
        if first_description:
            self.get_logger().info("Robot description received; ready to spawn.")

    def _try_spawn(self) -> None:
        if self._spawn_future is not None or self._description_xml is None:
            return

        if not self._spawn_client.wait_for_service(timeout_sec=0.0):
            now = self.get_clock().now()
            if (now - self._last_wait_log).nanoseconds > 5 * 1e9:
                self.get_logger().info(
                    f"Waiting for spawn service {self._spawn_service}...", throttle_duration_sec=5.0
                )
                self._last_wait_log = now
            return

        request = SpawnEntity.Request()
        request.name = self._entity_name
        request.xml = self._description_xml
        request.robot_namespace = self._robot_ns
        request.reference_frame = self._reference_frame
        request.initial_pose = self._build_pose()

        self.get_logger().info(
            f"Spawning '{self._entity_name}' via {self._spawn_service} in frame "
            f"'{self._reference_frame}'."
        )
        self._spawn_future = self._spawn_client.call_async(request)
        self._spawn_future.add_done_callback(self._on_spawn_response)

    def _on_spawn_response(self, future) -> None:
        try:
            response = future.result()
        except Exception as exc:  # pragma: no cover - service call failures are runtime issues
            self.get_logger().error(f"Spawn service call failed: {exc}")
            if not self._completion_future.done():
                self._completion_future.set_exception(exc)
            return

        if response.success:
            self.get_logger().info(f"Spawned '{self._entity_name}' successfully.")
        else:
            self.get_logger().error(
                f"Failed to spawn '{self._entity_name}': {response.status_message}"
            )
        if not self._completion_future.done():
            self._completion_future.set_result(response.success)


def main(args: Optional[List[str]] = None) -> None:
    rclpy.init(args=args)
    node = KobukiSpawner()
    try:
        rclpy.spin_until_future_complete(node, node.completion_future)
    except KeyboardInterrupt:  # pragma: no cover
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":  # pragma: no cover
    main()
