"""
Bridge standard velocity commands into the Gazebo Kobuki model.

This node listens for `geometry_msgs/msg/Twist` messages on a configurable
input topic (default: `cmd_vel`) and republishes them on one or more output
topics. The default outputs cover both the simulated robot (`cmd_vel`) and the
topic used by the hardware driver (`mobile_base/commands/velocity`) so the same
drive commands work in either environment.

If your team defines a custom drive command, you can extend the behaviour by
editing `kobuki_team_b_code/custom_drive_adapter.py`. That module is imported at
runtime and can use the provided `publish_twist` helper to forward converted
`Twist` messages through this bridge.
"""

from __future__ import annotations

import importlib
from typing import Callable, Iterable, List

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile


class DriveBridge(Node):
    """Relay incoming Twist commands to the topics used by the simulator."""

    def __init__(self) -> None:
        super().__init__("drive_bridge")

        self.declare_parameter("input_topic", "cmd_vel")
        self.declare_parameter(
            "output_topics", ["cmd_vel", "mobile_base/commands/velocity"]
        )

        input_topic = (
            self.get_parameter("input_topic").get_parameter_value().string_value
        )
        output_topics = self._resolve_output_topics(
            self.get_parameter("output_topics")
        )

        if not output_topics:
            self.get_logger().warn(
                "No output topics configured; standard drive commands will be dropped."
            )

        qos = QoSProfile(depth=10)
        self._publishers = [
            self.create_publisher(Twist, topic, qos)
            for topic in output_topics
        ]

        self.create_subscription(Twist, input_topic, self._forward_cmd_vel, qos)
        outputs_str = ", ".join(output_topics)
        self.get_logger().info(
            f"DriveBridge relaying Twist commands from '{input_topic}' to [{outputs_str}]"
        )

        self._load_custom_adapter()

    def _resolve_output_topics(self, parameter: Parameter) -> List[str]:
        """Extract a list of output topics from the ROS parameter."""
        value = parameter.get_parameter_value()
        topics: Iterable[str]

        if value.string_value:
            topics = [value.string_value]
        else:
            topics = value.string_array_value

        return [topic for topic in topics if topic]

    def _forward_cmd_vel(self, msg: Twist) -> None:
        """Republish incoming Twist messages to all configured outputs."""
        for publisher in self._publishers:
            publisher.publish(msg)

    def publish_twist(self, twist: Twist) -> None:
        """Allow the custom adapter to forward converted commands."""
        self._forward_cmd_vel(twist)

    def _load_custom_adapter(self) -> None:
        """Optionally load the user-provided custom drive adapter."""
        try:
            adapter_module = importlib.import_module(
                "kobuki_team_b_code.custom_drive_adapter"
            )
        except ModuleNotFoundError:
            self.get_logger().debug(
                "No custom drive adapter found; only standard cmd_vel is handled."
            )
            return

        adapter_factory = getattr(adapter_module, "CustomDriveAdapter", None)
        if adapter_factory is None:
            self.get_logger().warn(
                "custom_drive_adapter.py is present but does not define "
                "CustomDriveAdapter. Skipping custom mapping."
            )
            return

        try:
            adapter_factory(node=self, publish_twist=self.publish_twist)
        except Exception as exc:  # pragma: no cover - defensive log path
            self.get_logger().error(
                "Failed to initialise CustomDriveAdapter: %s", exc, exc_info=True
            )


def main(args: List[str] | None = None) -> None:
    rclpy.init(args=args)
    node = DriveBridge()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
