#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class EventSelector(Node):
    """
    Node that subscribes to event topics (untouched_piece, hand_speed, hand_movement, emotion),
    evaluates conditions in the order A > B > C > D, and publishes the selected event/action
    to '/event_selection'.
    """

    def __init__(self):
        super().__init__('event_selector')

        # --- Initialize state variables ---
        self.untouched_piece = ""
        self.hand_speed = ""
        self.hand_movement = ""
        self.emotion = ""

        # --- Publisher for selected decision ---
        self.selection_pub = self.create_publisher(String, '/event_selection', 10)

        # --- Create subscribers ---
        self.sub1 = self.create_subscription(String, '/untouched_piece', self.untouched_piece_callback, 10)
        self.sub2 = self.create_subscription(String, '/hand_speed', self.hand_speed_callback, 10)
        self.sub3 = self.create_subscription(String, '/hand_movement', self.hand_movement_callback, 10)
        self.sub4 = self.create_subscription(String, '/emotion', self.emotion_callback, 10)

        # --- Timer for periodic evaluation ---
        self.timer_period = 1.0  # seconds
        self.timer = self.create_timer(self.timer_period, self.evaluate_events)

        self.get_logger().info("EventSelector node initialized and evaluating event priorities.")

    # --- Callback functions ---
    def untouched_piece_callback(self, msg: String):
        self.untouched_piece = msg.data.strip()
        # self.get_logger().info(f"Updated untouched_piece: {self.untouched_piece}")

    def hand_speed_callback(self, msg: String):
        self.hand_speed = msg.data.strip()
        # self.get_logger().info(f"Updated hand_speed: {self.hand_speed}")

    def hand_movement_callback(self, msg: String):
        self.hand_movement = msg.data.strip()
        # self.get_logger().info(f"Updated hand_movement: {self.hand_movement}")

    def emotion_callback(self, msg: String):
        self.emotion = msg.data.strip()
        # self.get_logger().info(f"Updated emotion: {self.emotion}")

    # --- Decision logic following A → B → C → D ---
    def evaluate_events(self):
        prompt = ""
        # --- A. Untouched Gear ---
        if self.untouched_piece and self.untouched_piece.lower() != "none":
            prompt = f"Ask Lerobots to pick the untouched {self.untouched_piece}"
            self.get_logger().info(f"{prompt}")
        # --- B. Cumulative Hand Movement ---
        # elif self.hand_movement.lower() == "bad":
        #     prompt = (
        #         "Assign one of the lerobot to pick to one gear and other robot to pick the gear that mesh or join with it. "
        #     )
        #     self.get_logger().info(f"{prompt}")

        # --- C. Hand Speed ---
        elif self.hand_speed.lower() == "fast":
            prompt = "Reply the student to slow down and think carefully."
            self.get_logger().info(f"{prompt}")

        elif self.hand_speed.lower() == "slow":
            prompt = (
                "Assign one of the lerobot to pick to one gear and other robot to pick the gear that mesh or join with it."
            )
            self.get_logger().info(f"{prompt}")

        # --- D. Emotion ---
        elif self.emotion.lower() == "negative":
            prompt = "Reply with a short motivational message encouraging the student not to give up."
            self.get_logger().info(f"{prompt}")

        # # --- Else: No active condition ---
        else:
            prompt = "Excellent Work"

        # Publish only if there's a valid decision
        decision_msg = String()
        decision_msg.data = prompt
        try:
            self.selection_pub.publish(decision_msg)
            self.get_logger().info(f"Selected Event Action: {decision_msg.data}")
        except Exception as e:
            self.get_logger().error(f"Failed to publish decision: {e}")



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
