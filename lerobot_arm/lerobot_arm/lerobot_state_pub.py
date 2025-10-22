#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json
import os
import sys
from ament_index_python.packages import get_package_share_directory

class JsonWriterNode(Node):
    def __init__(self, name):
        node_name = name + '_status'
        
        super().__init__(node_name)
        
        # Subscriber
        self.subscription = self.create_subscription(
            String,
            '/robot_states',
            self.listener_callback,
            10
        )
        self._name = name
        self.get_logger().info("JSON Writer Node started.")
    
    def listener_callback(self, msg):

        package_name = "lerobot_arm"
        directry = "config"
        package_path = get_package_share_directory(package_name)

        script_name = self._name + "_robot_states.json"
        file_path = os.path.join(package_path, directry, script_name)

        data = {"message": msg.data}

        
        try:
            with open(file_path, "w") as json_file:
                json.dump(data, json_file, indent=4)
            self.get_logger().info(f"Received data and wrote to {file_path}: {data}")
        except Exception as e:
            self.get_logger().error(f"Failed to write to {file_path}: {str(e)}")

def main(args=None):

    name = 'lerobot1'
    if len(sys.argv) > 1:
        name = sys.argv[1]

    rclpy.init(args=args)
    node = JsonWriterNode(name)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Keyboard interrupt detected. Shutting down.")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()