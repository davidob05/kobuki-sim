from launch import LaunchDescription
from launch.actions import ExecuteProcess, DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.substitutions import FindPackageShare
import os


def generate_launch_description():
    default_bag = os.path.join(
        FindPackageShare("kobuki_team_b_code"),
        "rosbag_dataset",
        "kobuki_dataset",
    )

    bag_path_arg = DeclareLaunchArgument(
        "bag_path",
        default_value=default_bag,
        description="Folder containing the rosbag2 dataset to play back.",
    )

    bag_play = ExecuteProcess(
        cmd=[
            "ros2",
            "bag",
            "play",
            LaunchConfiguration("bag_path"),
            "--clock",
        ],
        output="screen",
    )

    return LaunchDescription([
        bag_path_arg,
        bag_play,
    ])
