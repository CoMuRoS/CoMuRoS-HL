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

    face = Node(
        package='tutor_bot',
        executable='facial_expression',
        name='facial_expression',
        output='screen'
    )

    esp32 = Node(
        package='tutor_bot',
        executable='esp32_switch_publisher',
        name='esp32_switch_publisher',
        output='screen'
    )

    tts = Node(
        package='tutor_bot',
        executable='text_to_speech',
        name='tts_speaker',
        output='screen'
    )

    return LaunchDescription([
        # timer_,
        # face,
        # esp32,
        tts
    ])
