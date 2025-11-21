from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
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

    use_user_code_arg = DeclareLaunchArgument(
        "use_user_code",
        default_value="true",
        description="Set to false to skip loading kobuki_team_b_code/user_code/pipeline.py",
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
        [
            FindPackageShare("kobuki_team_b_code"),
            "robots",
            "kobuki_standalone.urdf.xacro",
        ]
    )

    robot_description = Command(
        [
            "python3 ",
            "-m ",
            "kobuki_team_b_code.robot_description_builder ",
            "--xacro-path ",
            kobuki_xacro,
            " --xacro-arg publish_odom_tf:=false",
            " --xacro-arg publish_wheel_tf:=true",
            " --xacro-arg use_laser:=false",
        ]
    )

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
        package="kobuki_team_b_code",
        executable="kobuki_spawner",
        name="spawn_kobuki",
        output="screen",
    )

    drive_bridge = Node(
        package="kobuki_team_b_code",
        executable="drive_bridge",
        name="drive_bridge",
        parameters=[{"output_topics": ["cmd_vel", "mobile_base/commands/velocity"]}],
    )

    user_pipeline = Node(
        condition=IfCondition(LaunchConfiguration("use_user_code")),
        package="kobuki_team_b_code",
        executable="user_pipeline",
        name="user_pipeline",
        output="screen",
        parameters=[{"use_sim_time": LaunchConfiguration("use_sim_time")}],
    )

    return LaunchDescription(
        [
            world_arg,
            use_sim_time_arg,
            use_user_code_arg,
            gazebo_launch,
            state_publisher,
            spawn_entity,
            drive_bridge,
            user_pipeline,
        ]
    )
