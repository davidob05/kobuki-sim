import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32MultiArray

# Optional hardware message deps (skip in sim if unavailable)
try:
    from ugrdv_kobuki_msgs.msg import DriveCommand
    from ugrdv_kobuki_msgs.srv import EnableDrive
except ImportError:
    DriveCommand = None  # type: ignore[assignment]
    EnableDrive = None  # type: ignore[assignment]

class KobukiController(Node):
    def __init__(self):
        super().__init__('kobuki_controller')
        self.subscriber = self.create_subscription(
            Float32MultiArray,  
            "/driving_params",
            self.kobuki_drive,
            1
        )
        self.drive_command_publisher = self.create_publisher(
            DriveCommand if DriveCommand is not None else Twist,
            '/ugrdv_kobuki/drive_command',
            1
        )
        # Publish Twist directly for sim bridge.
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        if EnableDrive is not None:
            client = self.create_client(EnableDrive, "ugrdv_kobuki/enable_drive")
            attempts = 0
            while not client.wait_for_service(timeout_sec=1.0):
                attempts += 1
                self.get_logger().warn('Cannot find drive-train service, waiting')
                if attempts >= 3:
                    self.get_logger().warn('Drive-train service unavailable; continuing (sim mode).')
                    client = None
                    break
            if client is not None:
                request = EnableDrive.Request()
                request.enable = True
                future = client.call_async(request)
                rclpy.spin_until_future_complete(self, future)
                if future.result() is None:
                    self.get_logger().warn('Drive-train service call failed')
        self.last_cmd_time = self.get_clock().now()
        self.timeout_seconds = 0.5
        """ self.create_timer(0.1, self.watchdog)

    def watchdog(self):
        now = self.get_clock().now
        dt = float((now - self.last_cmd_time).nanoseconds / 1e9 )# calculates downtime
        if dt > self.timeout_seconds:
            drive_command = DriveCommand()
            drive_command.linearvel = 0.0
            drive_command.angularvel = 0.0
            self.drive_command_publisher.publish(drive_command)

            """
    def kobuki_drive(self, params):
        if len(params.data) < 2:
            self.get_logger().warn("Recieved driving params with fewer than 2 parameters...")
            return
        linear_v = params.data[0]
        angular_w = params.data[1]
        self.last_cmd_time = self.get_clock().now()
        if DriveCommand is not None:
            drive_command = DriveCommand()
            drive_command.linearvel = linear_v
            drive_command.angularvel = angular_w
            self.drive_command_publisher.publish(drive_command)
        twist = Twist()
        twist.linear.x = linear_v
        twist.angular.z = angular_w
        self.cmd_vel_pub.publish(twist)
       

def main(args=None) -> None:
    rclpy.init(args=args)
    kobuki_controller = KobukiController()
    rclpy.spin(kobuki_controller)
    kobuki_controller.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
