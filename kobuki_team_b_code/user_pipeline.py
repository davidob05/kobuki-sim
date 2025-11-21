"""
ROS2 node that loads user perception/planning/control code from a single place.

Edit only `kobuki_team_b_code/user_code/pipeline.py` to wire your stack; this
loader will import its `setup` function and hand it a Node plus a Twist helper.
"""

from __future__ import annotations

import importlib
import traceback
from typing import Callable, Optional

import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSProfile
from rclpy.logging import get_logger


class UserPipeline(Node):
    """Run user-provided pipeline code with minimal boilerplate."""

    def __init__(self) -> None:
        super().__init__("user_pipeline")
        self._cmd_pub = self.create_publisher(Twist, "cmd_vel", QoSProfile(depth=10))
        self._wire_user_code()

    def publish_twist(self, twist: Twist) -> None:
        """Publish a Twist to /cmd_vel, matching what DriveBridge expects."""
        self._cmd_pub.publish(twist)

    def _wire_user_code(self) -> None:
        """Import and invoke the user's setup() if present."""
        module_name = "kobuki_team_b_code.user_code.pipeline"
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError:
            self.get_logger().warning(
                f"No user pipeline found at {module_name}; skipping optional user hook."
            )
            return
        except Exception:
            self.get_logger().error(
                f"Failed to import {module_name}:\n{traceback.format_exc()}"
            )
            return

        setup: Optional[Callable[[Node, Callable[[Twist], None]], None]] = getattr(
            module, "setup", None
        )
        if setup is None:
            self.get_logger().warning(
                f"{module_name} is missing a setup(node, publish_twist) function; skipping."
            )
            return

        try:
            setup(node=self, publish_twist=self.publish_twist)
            self.get_logger().info(f"User pipeline wired up from {module_name}")
        except Exception:
            self.get_logger().error(
                f"Error while running {module_name}.setup():\n{traceback.format_exc()}"
            )


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)

    logger = get_logger("user_pipeline.bootstrap")
    nodes = [UserPipeline()]

    def _enable_sim_time(node: Node) -> None:
        try:
            node.set_parameters(
                [
                    node._parameter_overrides.create_parameter(  # type: ignore[attr-defined]
                        "use_sim_time", True
                    )
                ]
            )
            return
        except Exception:
            pass

        try:
            from rclpy.parameter import Parameter

            node.set_parameters([Parameter("use_sim_time", Parameter.Type.BOOL, True)])
        except Exception:
            logger.warning(
                f"Could not set use_sim_time on {node.get_name()}; timing may drift in sim"
            )

    # Auto-load teammate nodes (controller/path planning/vision) from the copied
    # kobuki_matthew_test_code package so they run in sim.
    try:
        from kobuki_matthew_test_code.controller import KobukiController

        ctrl = KobukiController()
        _enable_sim_time(ctrl)
        nodes.append(ctrl)
        logger.info("Started kobuki_matthew_test_code.controller.KobukiController")
    except Exception:  # pragma: no cover - defensive
        logger.warning(f"Could not start KobukiController:\n{traceback.format_exc()}")

    try:
        from kobuki_matthew_test_code.path_planning import LaneBuilder

        planner = LaneBuilder()
        _enable_sim_time(planner)
        nodes.append(planner)
        logger.info("Started kobuki_matthew_test_code.path_planning.LaneBuilder")
    except Exception:  # pragma: no cover - defensive
        logger.warning(f"Could not start LaneBuilder:\n{traceback.format_exc()}")

    try:
        from kobuki_matthew_test_code.yolo_cam import YoloCam

        yolo = YoloCam()
        _enable_sim_time(yolo)
        nodes.append(yolo)
        logger.info("Started kobuki_matthew_test_code.yolo_cam.YoloCam")
    except Exception:  # pragma: no cover - defensive
        logger.warning(f"Could not start YoloCam:\n{traceback.format_exc()}")

    executor = MultiThreadedExecutor()
    for n in nodes:
        executor.add_node(n)

    try:
        executor.spin()
    finally:
        for n in nodes:
            n.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":  # pragma: no cover - CLI entry
    main()
