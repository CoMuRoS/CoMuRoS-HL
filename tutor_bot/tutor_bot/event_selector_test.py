#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class EventSelector(Node):
    def __init__(self):
        super().__init__('event_selector')


        self.sub1 = self.create_subscription(String, '/untouched_piece', self.untouched_piece_callback, 10)
        self.sub2 = self.create_subscription(String, '/hand_speed', self.hand_speed_callback, 10)
        self.sub3 = self.create_subscription(String, '/hand_movement', self.hand_movement_callback, 10)
        self.sub4 = self.create_subscription(String, '/emotion', self.emotion_callback, 10)

    # --- Callback functions ---
    def untouched_piece_callback(self, msg: String):
        self.untouched_piece = msg.data.strip()
        self.get_logger().info(f"Updated untouched_piece: {self.untouched_piece}")

    def hand_speed_callback(self, msg: String):
        self.hand_speed = msg.data.strip()
        self.get_logger().info(f"Updated hand_speed: {self.hand_speed}")

    def hand_movement_callback(self, msg: String):
        self.hand_movement = msg.data.strip()
        self.get_logger().info(f"Updated hand_movement: {self.hand_movement}")

    def emotion_callback(self, msg: String):
        self.emotion = msg.data.strip()
        self.get_logger().info(f"Updated emotion: {self.emotion}")


def main(args=None):
    rclpy.init(args=args)
    node = EventSelector()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("EventSelector node stopped by user.")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
