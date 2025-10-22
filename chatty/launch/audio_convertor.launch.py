from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():

    audio_pub = Node(
        package='chatty',
        executable='audio_publisher',
        name='audio_publisher',
        output='screen',
        parameters=[{
            'device_index': 9,      # adjust as needed
            'fs_device': 48000,
            'fs_target': 16000,
            # 'duration': 5.0
        }]
    )

    stt_converter = Node(
        package='chatty',
        executable='speech_to_text',
        name='whisper_subscriber',
        output='screen',
        parameters=[{
            'model_name': 'large-v3',
            'use_cuda': True
        }]
    )


    return LaunchDescription([
        audio_pub,
        stt_converter
    ])
