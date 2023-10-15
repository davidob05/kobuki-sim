"""
This is an example ROS2 node using the ugrdv kobuki ROS2 API. It's purpose is to demonstrate the full-stack functionality of the platform, including:
- Receiving camera images
- Processing camera images on the GPU
- Sending drive commands

It will follow the nearest cone to the centre of the camera frame.
"""

import rclpy
from rclpy.node import Node

from ultralytics import YOLO
import numpy as np
from cv_bridge import CvBridge

from ugrdv_kobuki_msgs.msg import DriveCommand
from sensor_msgs.msg import Image

ANGULAR_VELOCITY_MULTIPLIER = 0.00001
CONSTANT_LINEAR_VELOCITY = 0.2

class YOLOv8:
    """
    The class for inferencing a YOLOv8 model
    """
    def __init__(self):
        self.yolo_net = YOLO('/home/aidan/Downloads/best.pt')

        # Dry-run to initialise network
        self.predict([np.zeros((416, 416, 3), dtype=np.uint8)])

    def predict(self, frames: list[np.array]) -> list[np.array]:
        """
        Inferences the YOLO network on batched image(s), note both the images MUST have the same dimensions

        :frames: A n long list of [h x w x 3] tensors, where n is the number of frames to detect frames in, h is the height of each frame
                w is the width of each frame and there are 3 colour channels
        :return: An [n x m x 6] list of n cone detections from m frames where each 6 element detection vector is a bounding box of the format
                [x, y, w, h, class_id, confidence]
        """ 
        frame_predictions = self.yolo_net.predict(frames, verbose=False)

        final_boxes = [np.array([]) for _ in range(len(frame_predictions))]

        for frame_idx, frame_pred in enumerate(frame_predictions):
            # We need to convert from [x1, y1, x2, y2] to [x, y, w, h]
            boxes = frame_pred.boxes.xyxy.cpu().detach().numpy()
            boxes[:, 2] -= boxes[:, 0]
            boxes[:, 3] -= boxes[:, 1]
            class_ids = frame_pred.boxes.cls.cpu().detach().numpy()
            confidences = frame_pred.boxes.conf.cpu().detach().numpy()
            class_ids = np.int32(class_ids)

            # Stack these correctly so we get x, y, w, h, class_id, conf
            final_boxes[frame_idx] = np.hstack((boxes, class_ids.reshape(-1, 1), confidences.reshape(-1, 1)))

        return final_boxes

class ExampleKobukiNode(Node):
    def __init__(self):
        super().__init__('kobuki_example_node')
        
        # Publishers and Subscribers
        self.camera_subscription = self.create_subscription(Image, '/zed2/zed_node/left/image_rect_color', self.camera_frame_callback, 1)
        self.drive_command_publisher = self.create_publisher(DriveCommand, '/ugrdv_kobuki/drive_command', 1)

        # CV Bridge
        self.bridge = CvBridge()

        # Initialise YOLO and perform a dry run to prep the network
        self.yolo_model = YOLOv8()

    def camera_frame_callback(self, msg: Image) -> None:
        # Convert from a ROS message to an OpenCV object
        right_numpy = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        bounding_boxes = self.yolo_model.predict([right_numpy])[0]

        if len(bounding_boxes) == 0:
            return

        # Calculate the ordering of distances of bounding box centres from the centre vertical line of the image
        closest_box = bounding_boxes[np.argsort(np.abs((msg.width//2) - bounding_boxes[:, 0]))][0]

        # Map the distance to a angular velocity (closer to centre line = slower angular velocity)
        angular_velocity = ANGULAR_VELOCITY_MULTIPLIER * ((msg.width//2) - closest_box[0])

        drive_command = DriveCommand()
        drive_command.header.frame_id = 'ugrdv_kobuki_wheel_base'
        drive_command.header.stamp.sec = 0
        drive_command.header.stamp.nanosec = 0
        drive_command.angularvel = angular_velocity
        drive_command.linearvel = CONSTANT_LINEAR_VELOCITY

        self.drive_command_publisher.publish(drive_command)


def main(args=None):
    rclpy.init(args=args)
    kobuki_example_node = ExampleKobukiNode()
    rclpy.spin(kobuki_example_node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
