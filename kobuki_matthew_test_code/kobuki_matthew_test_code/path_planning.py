import rclpy
from rclpy.node import Node
import numpy as np
from std_msgs.msg import Float32MultiArray
class LaneBuilder(Node):
    def __init__(self):
        super().__init__('lane_builder')
        self.subscriber = self.create_subscription(
            Float32MultiArray,  # from looking at the Yolo code it should publish a list of numpy arrays
            "/cone_detections", # TODO: will probably need to update the topics, they're just here as an example
            self.process_cone_info,
            1
        )
        self.driving_param_publisher = self.create_publisher(
            Float32MultiArray,
            "/driving_params",
            1
        )
    
    def process_cone_info(self, cone_array):
        # The previous approach to only using one cone didn't work the best... despite any amount of logic we'd use we'd eventually end up hitting a cone due to the nature of the algorithm
        # Therefore, I have decided to create an algorithm where it works with the closest cones to build a "centre" path using the closest pair of cones as a base for this.

        data = np.array(cone_array.data, dtype=float)
        if data.size == 0:
            driving_params_msg = Float32MultiArray()
            driving_params_msg.data = [0.0, 0.0]
            self.driving_param_publisher.publish(driving_params_msg)
            self.get_logger().warn('No cones detected, publishing stop command.')
            return # Means no cones were detected
        if data.size % 6 != 0:
            self.get_logger().warn(f'cone data length {data.size} is not divisible by 6.\nSomething has gone wrong with the amount of data we are getting.')
            return
        detections = data.reshape(-1, 6)
        bbox_x_values, bbox_y_values, bbox_widths, bbox_heights, cone_ids, confidences = detections.T

        bbox_x_values = bbox_x_values.astype(float)
        bbox_y_values = bbox_y_values.astype(float)
        bbox_widths   = bbox_widths.astype(float)
        bbox_heights  = bbox_heights.astype(float)
        cone_ids      = cone_ids.astype(int)
        IMAGE_WIDTH = 1280
        # centre coordinates for each detection
        bbox_centre_x_values = bbox_x_values + bbox_widths / 2.0
        bbox_centre_y_values = bbox_y_values + bbox_heights / 2.0
        #this just makes sure we only focus on cones closest to us (because closer cones have bigger bounding boxes :) 
        MIN_BBOX_WIDTH = 5.0
        valid_mask = bbox_widths > MIN_BBOX_WIDTH
        if not np.any(valid_mask):
            driving_params_msg = Float32MultiArray()
            driving_params_msg.data = [0.0, 0.0]
            self.driving_param_publisher.publish(driving_params_msg)
            self.get_logger().warn('Only tiny cones detected, stopping.')
            return
        #filters for cones we want to work with
        bbox_x_values        = bbox_x_values[valid_mask]
        bbox_y_values        = bbox_y_values[valid_mask]
        bbox_widths          = bbox_widths[valid_mask]
        bbox_heights         = bbox_heights[valid_mask]
        cone_ids             = cone_ids[valid_mask]
        bbox_centre_x_values = bbox_centre_x_values[valid_mask]
        bbox_centre_y_values = bbox_centre_y_values[valid_mask]
        confidences          = confidences[valid_mask]

        LEFT_CONE_ID = 0
        RIGHT_CONE_ID = 1
        ORANGE_CONE_ID = 2

        left_mask = cone_ids == LEFT_CONE_ID
        right_mask = cone_ids == RIGHT_CONE_ID

        left_indices = np.where(left_mask)[0]
        right_indices = np.where(right_mask)[0]

        def get_index_of_closest_cone(indices):
            if indices.size == 0:
                return None
            bottom_cones = bbox_y_values[indices] + bbox_heights[indices]
            return indices[int(np.argmax(bottom_cones))]

        # Closest single cones (used as fallback)
        left_index_closest = get_index_of_closest_cone(left_indices)
        right_index_closest = get_index_of_closest_cone(right_indices)

        IMG_WIDTH = 1280
        lane_centre_x = None
        representative_bbox_width = None
        TRACK_WIDTH_PX = 500  # TODO: tune

        # score based gat ecreator
        best_left_index = None
        best_right_index = None
        best_score = -1e9

        MAX_VERTICAL_DIFF_PX = 150.0   # cones must be  similar depth
        MIN_LANE_WIDTH_PX   = 200.0    # min sensible gap between left/right
        MAX_LANE_WIDTH_PX   = 900.0    # max sensible gap

        for li in left_indices:
            for ri in right_indices:
                left_centre_x  = bbox_centre_x_values[li]
                right_centre_x = bbox_centre_x_values[ri]

                # right must actually be to the right of left
                if right_centre_x <= left_centre_x:
                    continue

                lane_width_px = right_centre_x - left_centre_x
                if lane_width_px < MIN_LANE_WIDTH_PX or lane_width_px > MAX_LANE_WIDTH_PX:
                    # too narrow (likely same-side / one-behind-another) or unrealistically wide
                    continue

                dy = abs(bbox_centre_y_values[li] - bbox_centre_y_values[ri])
                if dy > MAX_VERTICAL_DIFF_PX:
                    # not at similar depth → not a real gate
                    continue

                bottom_left  = bbox_y_values[li] + bbox_heights[li]
                bottom_right = bbox_y_values[ri] + bbox_heights[ri]
                depth = min(bottom_left, bottom_right)

                # prefer pairs that are closer and well aligned
                score = depth - 0.5 * dy

                if score > best_score:
                    best_score = score
                    best_left_index = li
                    best_right_index = ri

        # Use best valid gate if we found one
        if best_left_index is not None and best_right_index is not None:
            left_centre_x  = bbox_centre_x_values[best_left_index]
            right_centre_x = bbox_centre_x_values[best_right_index]

            lane_centre_x = 0.5 * (left_centre_x + right_centre_x)
            representative_bbox_width = max(
                bbox_widths[best_left_index],
                bbox_widths[best_right_index]
            )

        elif left_index_closest is not None:
            # Only left cones visible 
            left_centre_x = bbox_centre_x_values[left_index_closest]
            lane_centre_x = left_centre_x + 0.5 * TRACK_WIDTH_PX
            representative_bbox_width = bbox_widths[left_index_closest]

        elif right_index_closest is not None:
            # Only right cones visible 
            right_centre_x = bbox_centre_x_values[right_index_closest]
            lane_centre_x = right_centre_x - 0.5 * TRACK_WIDTH_PX
            representative_bbox_width = bbox_widths[right_index_closest]
       # Fallbacks to my original algoritn
        i = int(confidences.argmax())  # Select highest-confidence cone
        x, y, w, h, cone_id, conf = detections[i]

        bounding_box_centre_x = x + w / 2.0
        bounding_box_centre_y = y + h / 2.0

        cone_id_str = str(int(cone_id))
        bbox_width = float(w)
        bbox_x = float(x)
        bbox_y = float(y)
        bbox_centre_x = float(bounding_box_centre_x)
        bbox_centre_y = float(bounding_box_centre_y)

        self.path_plan(
            cone_id_str,
            bbox_width,
            bbox_x,
            bbox_y,
            bbox_centre_x,
            bbox_centre_y
        )
    def path_plan_centerline(self, lane_centre_x, bbox_width, img_width):
            """
            lane_centre_x: x-position (in pixels) of the lane centre in the image.
            bbox_width:    approximate width of the closest cone's bbox (distance proxy).
            img_width:     image width in pixels.
            """
            velocity_base = 0.3

            img_centre_x = img_width / 2.0
            error_px = img_centre_x - lane_centre_x  # +ve: lane is to the left

            # distance / closeness estimate
            MAX_BBOX_WIDTH_CLOSE = 300.0  # TODO: tune (bbox width when cones are quite close)
            closeness = bbox_width / MAX_BBOX_WIDTH_CLOSE
            closeness = max(0.0, min(1.0, closeness))

            # stronger slowdown when close
            linear_v = velocity_base * (1.0 - closeness) ** 2

            # steering gain increases when close so we turn more aggressively near cones
            BASE_RADS_PER_PIXEL = 0.001
            EXTRA_GAIN = 0.004
            steer_gain = BASE_RADS_PER_PIXEL + EXTRA_GAIN * closeness

            angular_w = steer_gain * error_px

            # clamp steering
            W_MAX = 1.0
            if angular_w > W_MAX:
                angular_w = W_MAX
            elif angular_w < -W_MAX:
                angular_w = -W_MAX

            # safety: if we are roughly centred and cones are stupidly close, stop
            SAFE_LATERAL_MARGIN_PX = 80.0
            EMERGENCY_CLOSE = 0.9

            if closeness > EMERGENCY_CLOSE and abs(error_px) < SAFE_LATERAL_MARGIN_PX:
                linear_v = 0.0

            driving_params_msg = Float32MultiArray()
            driving_params_msg.data = [float(linear_v), float(angular_w)]
            self.driving_param_publisher.publish(driving_params_msg)

    def path_plan(self, cone_id, bbox_width, bbox_x, bbox_y, bbox_centre_x, bbox_centre_y):
            LEFT_ID = 0
            RIGHT_ID = 1
            ORANGE_ID = 2  # assumption

            rads_per_pixel = 0.001
            velocity_base = 0.3
            IMG_WIDTH = 1280  # TODO: ensure this is correct

            if cone_id == LEFT_ID:
                x_target = 0.25 * IMG_WIDTH
            elif cone_id == RIGHT_ID:
                x_target = 0.75 * IMG_WIDTH
            else:
                x_target = 0.50 * IMG_WIDTH

            error_px = x_target - bbox_centre_x
            angular_w = rads_per_pixel * error_px
            linear_v = velocity_base

            # better slowdown
            MAX_BBOX_WIDTH_CLOSE = 300.0
            closeness = bbox_width / MAX_BBOX_WIDTH_CLOSE
            closeness = max(0.0, min(1.0, closeness))
            linear_v = velocity_base * (1.0 - closeness) ** 2

            W_MAX = 1.0
            if angular_w > W_MAX:
                angular_w = W_MAX
            elif angular_w < -W_MAX:
                angular_w = -W_MAX

            driving_params_msg = Float32MultiArray()
            driving_params_msg.data = [float(linear_v), float(angular_w)]
            self.driving_param_publisher.publish(driving_params_msg)

def main(args=None):
        rclpy.init(args=args)
        lane_builder = LaneBuilder()
        rclpy.spin(lane_builder)
        lane_builder.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
