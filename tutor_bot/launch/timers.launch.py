from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    timer_ = Node(
        package='tutor_bot',
        executable='timer_event',
        name='timer_event',
        output='screen'
    )

    time = Node(
        package='chatty',
        executable='time_publisher',
        name='time_publisher',
        output='screen'
    )

    return LaunchDescription([
        timer_,
        time

    ])
