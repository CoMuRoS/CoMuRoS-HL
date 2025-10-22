from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import RegisterEventHandler
from launch.event_handlers import OnProcessStart

def generate_launch_description():

    pkg = 'lerobot_arm'

    lerobot1_llm = Node(
        package=pkg,
        executable="lerobot1_llm",
        name="lerobot1_llm",
        arguments=["lerobot1"],
        output="screen"
    )

    lerobot2_llm = Node(
        package=pkg,
        executable="lerobot2_llm",
        name="lerobot2_llm",
        arguments=["lerobot2"],
        output="screen"
    )


    lerobot1_state_pub = Node(
        package=pkg,
        executable='lerobot_state_pub',
        name='lerobot1_state_pub',
        arguments=["lerobot1"],
        output="screen"
    )

    lerobot2_state_pub = Node(
        package=pkg,
        executable='lerobot_state_pub',
        name='lerobot2_state_pub',
        arguments=["lerobot2"],
        output="screen"
    )

    # lerobot1_server = Node(
    #     package=pkg,
    #     executable='lerobot_server',
    #     name='lerobot1_server',
    #     arguments=["lerobot1"],
    #     output="screen"
    # )
    # lerobot2_server = Node(
    #     package=pkg,
    #     executable='lerobot_server',
    #     name='lerobot2_server',
    #     arguments=["lerobot2"],
    #     output="screen"
    # )

    return LaunchDescription([
        # lerobot1_server,
        # lerobot2_server,

        # Start state publishers only after servers are running
        # RegisterEventHandler(
        #     OnProcessStart(
        #         target_action=lerobot2_server,
        #         on_start=[lerobot1_state_pub, lerobot2_state_pub],
        #     )
        # ),

        # Start LLMs only after state publishers are running
        # RegisterEventHandler(
        #     OnProcessStart(
        #         target_action=lerobot2_state_pub,
        #         on_start=[lerobot1_llm, lerobot2_llm],
        #     )
        # ),

        # lerobot1_server,
        # lerobot2_server,
        # lerobot1_state_pub,
        # lerobot2_state_pub,
        lerobot1_llm,
        lerobot2_llm
        
    ])
