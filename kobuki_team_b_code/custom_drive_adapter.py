"""
Custom drive adapter template.

Populate `CustomDriveAdapter` with your own subscriptions and conversion logic
to translate non-standard drive commands into `geometry_msgs/msg/Twist`
messages. The DriveBridge node will import this module at launch time and pass
in a helper you can call once you have constructed a `Twist`.
"""

from __future__ import annotations

from typing import Callable

from geometry_msgs.msg import Twist
from rclpy.node import Node

try:
    from ugrdv_kobuki_msgs.msg import DriveCommand
except ImportError:  # pragma: no cover - optional dependency
    DriveCommand = None


class CustomDriveAdapter:
    """Wires custom drive messages into the standard Twist pipeline.

    Parameters
    ----------
    node:
        The running DriveBridge node. Use it to create subscriptions or timers.
    publish_twist:
        Callback that forwards a populated `Twist` to the simulator.
    """

    def __init__(self, node: Node, publish_twist: Callable[[Twist], None]) -> None:
        self._node = node
        self._publish_twist = publish_twist

        if DriveCommand is None:
            node.get_logger().error(
                "ugrdv_kobuki_msgs not available; cannot bridge DriveCommand to Twist."
            )
            return

        self._subscription = node.create_subscription(
            DriveCommand,
            "/ugrdv_kobuki/drive_command",
            self._on_drive_command,
            10,
        )
        node.get_logger().info(
            "CustomDriveAdapter: relaying /ugrdv_kobuki/drive_command "
            "linearvel/angularvel -> /cmd_vel Twist."
        )

    def _on_drive_command(self, msg: DriveCommand) -> None:
        twist = Twist()
        twist.linear.x = msg.linearvel
        twist.angular.z = msg.angularvel
        self._publish_twist(twist)
