"""
This is an example ROS2 node using the UGRDV Kobuki ROS2 API. Its purpose is to demonstrate the full-stack functionality of the platform, including:
- Receiving camera images
- Processing camera images on the GPU
- Sending drive commands

It will follow the cone nearest to the centre of the camera frame.

One important thing to note is, if you do type annotations (you should try to!), avoid using `list[int] or tuple[int, int]` type annotations
 as the Koubki runs python3.6 which will crash when trying to parse these type annotations. 
You can still use type hints such as the following:
 - `def function(...) -> float`
 - etc...

"""

# ROS2 includes
import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

# Various OpenCV and numpy imports required to process images
import cv2
import numpy as np
from cv_bridge import CvBridge

# Messages and services required to communicate with the camera and the Kobuki
from ugrdv_kobuki_msgs.msg import DriveCommand
from ugrdv_kobuki_msgs.srv import EnableDrive
from sensor_msgs.msg import Image

# General imports
import os

# Constants for how fast the Kobuki should rotate and move laterally
ANGULAR_VELOCITY_MULTIPLIER = 0.001
CONSTANT_LINEAR_VELOCITY = 0.0

# Variables for controlling how strict we are with YOLO detections
YOLO_CONF_THESHOLD = 0.5
NMS_THRESHOLD = 0.5


class YOLOv4:
    """
    A class for instantiating and inferencing a YOLOv4 model, provided so you don't have to worry about messing about with the OpenCV DNN framework
    Feel free to use it, or use something else if you would prefer :) 
    """
    def __init__(self):
        # This is a little bit counter-intuitive, this allows us to dynamically load the models instead of hardcoding paths
        models_dir = os.path.join(get_package_share_directory('kobuki_example'), 'models')
        self.yolo_net = cv2.dnn.readNet(os.path.join(models_dir, "yolov4-tiny-ugrdv-416_best.weights"), os.path.join(models_dir, "yolov4-tiny-ugrdv-416.cfg"))
        self.yolo_net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
        self.yolo_net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)

        # Dry-run to initialise network
        self.predict([np.zeros((416, 416, 3), dtype=np.uint8)])

    def predict(self, frames):
        """
        Inferences the YOLO network on batched image(s), note both the images MUST have the same dimensions

        :frames: A n long list of [h x w x 3] tensors, where n is the number of frames to detect frames in, h is the height of each frame
                w is the width of each frame and there are 3 colour channels
        :return: An [n x m x 6] list of n cone detections from m frames where each 6 element detection vector is a bounding box of the format
                [x, y, w, h, class_id, confidence]
        """ 
        # YOLO inference
        blob: np.array = cv2.dnn.blobFromImages(frames, 1.0, (416, 416), (0,0,0), swapRB=True, crop=False)

        # Set the image at the network input and scale the image to range [0, 1] from [0, 255]
        self.yolo_net.setInput(blob, "", 1/255)
        frame_predictions: tuple = self.yolo_net.forward(self.yolo_net.getUnconnectedOutLayersNames()[-1])

        # Inference with only 1 frame leads to a shape of (2048, 9) we want (1, 2048, 9) to keep our code the same
        if len(frames) == 1:
            frame_predictions = [frame_predictions]
        final_boxes = [np.array([]) for _ in range(len(frame_predictions))]

        for frame_idx, frame_pred in enumerate(frame_predictions):
            bounding_boxes: list = []
            classes: list = []
            confidences: list = []

            # Filter yolo detections based on confidence
            accepted_boxes: np.array = frame_pred[np.max(frame_pred[:, 5:], axis=1) > YOLO_CONF_THESHOLD]
            for box in accepted_boxes:
                centre_x: float = box[0] * frames[0].shape[1]
                centre_y: float = box[1] * frames[0].shape[0]
                width   : float = box[2] * frames[0].shape[1]
                height  : float = box[3] * frames[0].shape[0]
                x: float = centre_x - width / 2
                y: float = centre_y - height / 2

                classes.append(np.argmax(box[5:]))
                confidences.append(np.max(box[5:]))
                bounding_boxes.append(np.array([x, y, width, height]))

            bounding_boxes: np.array = np.array(bounding_boxes)
            classes: np.array = np.array(classes)
            confidences: np.array = np.array(confidences)

            # Perform NMS suppression to get final bounding boxes
            valid_indices: np.array = cv2.dnn.NMSBoxes(tuple(bounding_boxes), confidences, YOLO_CONF_THESHOLD, NMS_THRESHOLD)

            # Construct an array of bounding boxes, where each bounding box is comprised of the following structure:
            #   [x, y, w, h, class, conf]
            if len(valid_indices) > 0:
                n_boxes = valid_indices.shape[0]
                frame_boxes: np.array = np.zeros((n_boxes, 6))
                frame_boxes[:, 0:4] = np.reshape(bounding_boxes[valid_indices], (n_boxes, 4))
                frame_boxes[:, 4] = np.reshape(classes[valid_indices], (n_boxes))
                frame_boxes[:, 5] = np.reshape(confidences[valid_indices], (n_boxes))
                final_boxes[frame_idx] = frame_boxes

        return final_boxes


class ExampleKobukiNode(Node):
    def __init__(self) -> None:
        """
        The initialisation function of the node, this does a bunch of stuff and it should all be commented but it roughly boils down to:
        1. Instantiate subscriptions and publishers required for the function of the node
        2. Enable the Kobuki drive-train 
        """

        super().__init__('kobuki_example_node')

        # Create subscriptions to the left camera frame topic
        self.camera_subscription = self.create_subscription(Image, '/zed2/zed_node/left/image_rect_color', self.camera_frame_callback, 1)
        self.drive_command_publisher = self.create_publisher(DriveCommand, '/ugrdv_kobuki/drive_command', 1)

        # Initalise a CV Bridge - this will enable us to turn ros2 Image messages into numpy arrays 
        self.bridge = CvBridge()

        # Initialise YOLO and perform a dry run to prepare the network
        self.yolo_model = YOLOv4()

        # Enable the drivetrain - this will tell the ugrdv_kobuki_ros package that we want to be able to move the car
        client = self.create_client(EnableDrive, "ugrdv_kobuki/enable_drive")
        while not client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn('Cannot find drive-train service, waiting')
        request = EnableDrive.Request()
        request.enable = True

        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        if future.result() is None:
            self.get_logger().warn('Drive-train service call failed')


    def camera_frame_callback(self, msg: Image) -> None:
        """
        This function will be called when we receive a camera frame

        :param msg: The message received on the image frame topic
        """

        # Convert from a ROS message to an OpenCV object
        right_numpy = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        bounding_boxes = self.yolo_model.predict([right_numpy])[0]

        # If we don't have any bounding boxes (i.e. cones) we don't want to take any action
        if len(bounding_boxes) == 0:
            return

        # Calculate the ordering of distances of bounding box centres from the centre vertical line of the image
        closest_box = bounding_boxes[np.argsort(np.abs((msg.width//2) - bounding_boxes[:, 0]))][0]

        # Map the distance to a angular velocity (closer to centre line = slower angular velocity)
        angular_velocity = ANGULAR_VELOCITY_MULTIPLIER * ((msg.width//2) - closest_box[0])
        
        # Construct a DriveCommand message, this will have a constant forward velocity and a angular velocity specified by the YOLO detections
        drive_command = DriveCommand()
        drive_command.header.frame_id = ''
        drive_command.header.stamp.sec = 0
        drive_command.header.stamp.nanosec = 0
        drive_command.angularvel = angular_velocity
        drive_command.linearvel = CONSTANT_LINEAR_VELOCITY

        # Actually publish the message to the topic, the kobuki should now drive
        self.drive_command_publisher.publish(drive_command)


def main(args=None) -> None:
    """
    The entrypoint of the program, this will create the ROS2 node, tell the ROS2 runtime to 'spin' it
    and then shutdown gracefully when the node quits
    """
    rclpy.init(args=args)
    kobuki_example_node = ExampleKobukiNode()
    rclpy.spin(kobuki_example_node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
