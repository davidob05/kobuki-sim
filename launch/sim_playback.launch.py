import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = get_package_share_directory("kobuki_team_b_code")
    default_bag = os.path.join(package_share, "rosbag_dataset", "kobuki_dataset")

    play_bag_arg = DeclareLaunchArgument(
        "play_bag",
        default_value="false",
        description="If true, play back the rosbag dataset alongside Gazebo.",
    )

    bag_path_arg = DeclareLaunchArgument(
        "bag_path",
        default_value=default_bag,
        description="Folder containing the rosbag2 dataset to play back.",
    )

    bag_rate_arg = DeclareLaunchArgument(
        "bag_rate",
        default_value="1.0",
        description="Playback speed multiplier for rosbag2.",
    )

    world_arg = DeclareLaunchArgument(
        "world",
        default_value=PathJoinSubstitution(
            [FindPackageShare("gazebo_ros"), "worlds", "empty.world"]
        ),
        description="Gazebo world to load.",
    )

    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true",
        description="Set to true to use Gazebo /clock in ROS nodes.",
    )

    bag_play = ExecuteProcess(
        cmd=[
            "ros2",
            "bag",
            "play",
            LaunchConfiguration("bag_path"),
            "--clock",
            "--loop",
            "--rate",
            LaunchConfiguration("bag_rate"),
        ],
        output="screen",
        condition=IfCondition(LaunchConfiguration("play_bag")),
    )

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare("gazebo_ros"), "launch", "gazebo.launch.py"]
            )
        ),
        launch_arguments={"world": LaunchConfiguration("world")}.items(),
    )

    kobuki_xacro = PathJoinSubstitution(
        [FindPackageShare("kobuki_description"), "robots", "kobuki_standalone.urdf.xacro"]
    )

    robot_description = Command([
        "python3",
        "-m",
        "kobuki_team_b_code.robot_description_builder",
        "--xacro-path",
        kobuki_xacro,
        "--xacro-arg",
        "publish_odom_tf:=false",
        "--xacro-arg",
        "publish_wheel_tf:=true",
        "--xacro-arg",
        "use_laser:=false",
    ])

    state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="kobuki_state_publisher",
        parameters=[
            {"use_sim_time": LaunchConfiguration("use_sim_time")},
            {"robot_description": robot_description},
        ],
    )

    spawn_entity = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        name="spawn_kobuki",
        arguments=[
            "-entity",
            "kobuki",
            "-topic",
            "robot_description",
        ],
        output="screen",
    )

    drive_bridge = Node(
        package="kobuki_team_b_code",
        executable="drive_bridge",
        name="drive_bridge",
        parameters=[{"output_topics": ["cmd_vel", "mobile_base/commands/velocity"]}],
    )

    return LaunchDescription(
        [
            play_bag_arg,
            bag_path_arg,
            world_arg,
            use_sim_time_arg,
            bag_rate_arg,
            gazebo_launch,
            state_publisher,
            spawn_entity,
            drive_bridge,
            bag_play,
        ]
    )
