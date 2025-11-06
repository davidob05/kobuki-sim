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

        node.get_logger().info(
            "CustomDriveAdapter loaded. Edit "
            "kobuki_team_b_code/custom_drive_adapter.py to map your custom "
            "drive commands into geometry_msgs/Twist."
        )

        # Example skeleton: replace with your own message type and conversion.
        #
        # from my_msgs.msg import FancyDriveCommand
        # self._subscription = node.create_subscription(
        #     FancyDriveCommand,
        #     "fancy_drive_cmd",
        #     self._on_custom_command,
        #     10,
        # )

    # def _on_custom_command(self, msg: FancyDriveCommand) -> None:
    #     twist = Twist()
    #     twist.linear.x = msg.speed
    #     twist.angular.z = msg.steering
    #     self._publish_twist(twist)
