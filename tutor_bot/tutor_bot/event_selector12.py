#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
import json
from std_msgs.msg import String
import random
from ament_index_python.packages import get_package_share_directory
import os

class EventSelector(Node):
    """
    Node that subscribes to event topics (untouched_piece, hand_speed, emotion),
    evaluates conditions in the order A > B > C > D, and publishes the selected event/action
    to '/event_selection'.
    """

    def __init__(self):
        super().__init__('event_selector')


        self.declare_parameter("student", 0)
        self.student = self.get_parameter("student").get_parameter_value().integer_value

        package_name = "chatty"
        directry = "data"
        package_path = get_package_share_directory(package_name)
        script_name_student = f"chat_history_student_{self.student}.txt"
        self.file_path_student = os.path.join(package_path, directry, script_name_student)


        # --- Initialize state variables ---
        self.untouched_pieces = ["green", "red", "brown", "small yellow", "grey", "yellow"]
        self.hand_speed = ""
        self.emotion = ""

        # List of gear pairs (for two-robot assignment)
        self.items = [["red", "green"], ["yellow", "grey"], ["small yellow", "brown"]]

        # Keep track of last chosen indices (for items and for untouched_pieces)
        self.last_index = -1    # for self.items (pairs)
        self.last_index_s = -1  # for self.untouched_pieces (single gear selections)

        # Mapping and state for matching untouched pieces
        self.gear_data = {
            'red' : False,
            'green' : False,
            'grey' : False,
            'yellow' : False,
            'small yellow' : False,
            'brown' : False
        }

        self.pair = {
            'red' : 'green',
            'green' : 'red',
            'grey' : 'yellow',
            'yellow' : 'grey',
            'small yellow' : 'brown',
            'brown' : 'small yellow'
        }

        # Preselect one pair and one single gear at startup (safe picks)
        self.gear1, self.gear2 = self._pick_pair_avoiding_last()
        self.gear = self._pick_single_avoiding_last()

        # --- Publisher for selected decision ---
        self.selection_pub = self.create_publisher(String, '/event_selection', 10)

        # --- Create subscribers ---
        self.sub1 = self.create_subscription(String, '/untouched_piece', self.untouched_piece_callback, 10)
        self.sub2 = self.create_subscription(String, '/hand_speed', self.hand_speed_callback, 10)
        self.sub4 = self.create_subscription(String, '/emotion', self.emotion_callback, 10)
        self.sub5 = self.create_subscription(String, '/chat/input', self.chat_input_callback, 10)

        # --- Timer for periodic evaluation ---
        self.timer_period = 1.0  # seconds
        self.timer = self.create_timer(self.timer_period, self.evaluate_events)

        self.get_logger().info("EventSelector node initialized and evaluating event priorities.")

    # --- Helper pick functions that handle edge cases ---
    def _pick_index_avoiding_last(self, list_len, last_index):
        """Return an index in [0, list_len-1], avoiding last_index when possible."""
        if list_len <= 0:
            raise ValueError("List length must be > 0 to pick an index.")
        if list_len == 1:
            return 0
        # more than 1 element: try to avoid last_index
        possible = [i for i in range(list_len) if i != last_index]
        return random.choice(possible)

    def _pick_pair_avoiding_last(self):
        """Pick a pair from self.items and update last_index."""
        if len(self.items) == 0:
            return None, None
        new_index = self._pick_index_avoiding_last(len(self.items), self.last_index)
        self.last_index = new_index
        return self.items[new_index][0], self.items[new_index][1]

    def _pick_single_avoiding_last(self):
        """Pick a single gear from self.untouched_pieces and update last_index_s.
           Uses current self.untouched_pieces contents (which may be updated by callback)."""
        if len(self.untouched_pieces) == 0:
            return None
        new_index = self._pick_index_avoiding_last(len(self.untouched_pieces), self.last_index_s)
        self.last_index_s = new_index
        return self.untouched_pieces[new_index]

    # --- Callbacks to update state ---
    def untouched_piece_callback(self, msg: String):
        try:
            # Expect JSON mapping gear->boolean
            data = json.loads(msg.data)
            # update gear_data and untouched_pieces list
            self.gear_data = data
        except Exception as e:
            self.get_logger().error(f"Failed to parse gear data: {e}")
            return

        # Rebuild untouched_pieces list from gear_data True entries
        self.untouched_pieces = [gear for gear, state in self.gear_data.items() if state is True]

    def hand_speed_callback(self, msg: String):
        self.hand_speed = msg.data.strip()

    def emotion_callback(self, msg: String):
        self.emotion = msg.data.strip()

    def chat_input_callback(self, msg:String):
        # On the trigger message, re-pick pair and single gear, avoiding immediate repeats
        if "Seconds have elapsed" in msg.data:

            # with open('data.txt', "a") as file:
            #     file.write(f"\n Hand Speed: {self.hand_speed}\n Untouched gears: {self.gear_data} \n")  

            try:
                self.gear1, self.gear2 = self._pick_pair_avoiding_last()
            except Exception as e:
                self.get_logger().error(f"Failed to pick pair: {e}")
                self.gear1, self.gear2 = None, None

            # Pick a new single gear from untouched_pieces (this must be a single string)
            try:
                # ensure untouched_pieces is not empty before picking
                if self.untouched_pieces:
                    self.gear = self._pick_single_avoiding_last()
                else:
                    self.gear = None
            except Exception as e:
                self.get_logger().error(f"Failed to pick single gear: {e}")
                self.gear = None

    # --- Decision logic following A → B → C → D ---
    def evaluate_events(self):
        prompt = ""

        # --- C. Hand Speed ---
        if self.hand_speed and self.hand_speed.lower() == "high":
            prompt = "Reply the student to slow down and think carefully."
            self.get_logger().info(f"{prompt}")

        elif self.hand_speed and self.hand_speed.lower() == "low":
            # Assign the pair picked earlier to both robots
            if self.gear1 is not None and self.gear2 is not None:
                prompt = f"Assign task to both robots, Lerobot1 pick {self.gear1} and Lerobot2 pick {self.gear2}"
            else:
                prompt = "Assign task to both robots, but no valid pair is currently available."
            self.get_logger().info(f"{prompt}")

        elif self.untouched_pieces:
            # Look for matching pairs within untouched_pieces (both present)
            matched_pairs = []
            visited = set()
            for gear in self.untouched_pieces:
                pair_gear = self.pair.get(gear)
                if pair_gear and pair_gear in self.untouched_pieces:
                    if gear not in visited and pair_gear not in visited:
                        matched_pairs.append((gear, pair_gear))
                        visited.update([gear, pair_gear])

            if matched_pairs:
                prompt = "Pick the pair :\n"
                pair_strings = [f"   {g1} gear and {g2} gear\n" for g1, g2 in matched_pairs]
                pair_choice = random.choice(pair_strings)
                prompt = prompt + pair_choice
                self.get_logger().info(prompt)
            else:
                # No matched pair found; pick a single untouched gear (self.gear) if available
                # if self.gear:
                #     prompt = f"Ask appropriate Lerobot to pick ONLY {self.gear} object"
                # else:
                #     # fallback: pick any untouched piece
                #     fallback = self.untouched_pieces[0] if self.untouched_pieces else "no piece"
                #     prompt = f"Ask appropriate Lerobot to pick ONLY {fallback} object"

                random_gear = random.choice(self.untouched_pieces)
                prompt = f"Ask appropriate Lerobot to pick ONLY {random_gear} object"
                self.get_logger().info(prompt)

        else:
            prompt = "Excellent Work"

        decision_msg = String()
        decision_msg.data = f"{prompt} |||| \n Hand Speed: {self.hand_speed}\n Untouched gears: {self.gear_data} \n" 
        try:
            self.selection_pub.publish(decision_msg)
            self.get_logger().info(f"Selected Event Action: {decision_msg.data}")
        except Exception as e:
            self.get_logger().error(f"Failed to publish decision: {e}")

        # Clear untouched_pieces for next evaluation cycle (if that's intended)
        self.untouched_pieces = []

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
