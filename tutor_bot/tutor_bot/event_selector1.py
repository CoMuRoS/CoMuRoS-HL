#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
import json
from std_msgs.msg import String
import random

class EventSelector(Node):
    """
    Node that subscribes to event topics (untouched_piece, hand_speed, hand_movement, emotion),
    evaluates conditions in the order A > B > C > D, and publishes the selected event/action
    to '/event_selection'.
    """

    def __init__(self):
        super().__init__('event_selector')

        # --- Initialize state variables ---
        # self.untouched_piece_state = ""
        self.untouched_pieces = []
        # self.untouched_piece = ""
        self.hand_speed = ""
        # self.hand_movement = ""
        self.emotion = ""
                # List of gear pairs
        self.gears = [["green", "red"], ["brown", "small yellow"], ["grey", "yellow"]]

        # Store the last picked pair index
        self.last_index = None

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

        # pairs = [['red', 'green'], ['yellow', 'grey'], ['small yellow', 'brown']]
        # chosen_pair1 = random.choice(pairs)
        # pairs.pop(chosen_pair1)
        # chosen_pair2 = random.choice(pairs)
        # pairs.pop(chosen_pair2)
        # chosen_pair3 = random.choice(pairs)


        # --- Publisher for selected decision ---
        self.selection_pub = self.create_publisher(String, '/event_selection', 10)

        # --- Create subscribers ---
        self.sub1 = self.create_subscription(String, '/untouched_piece', self.untouched_piece_callback, 10)
        self.sub2 = self.create_subscription(String, '/hand_speed', self.hand_speed_callback, 10)
        # self.sub3 = self.create_subscription(String, '/hand_movement', self.hand_movement_callback, 10)
        self.sub4 = self.create_subscription(String, '/emotion', self.emotion_callback, 10)

        # --- Timer for periodic evaluation ---
        self.timer_period = 1.0  # seconds
        self.timer = self.create_timer(self.timer_period, self.evaluate_events)

        self.get_logger().info("EventSelector node initialized and evaluating event priorities.")

    # --- Callback functions ---
    # def untouched_piece_callback(self, msg: String):
    #     self.gear_data = msg.data
            
        # parts = msg.data.split(":", 1)
        # self.untouched_piece_state = parts[0].strip() if len(parts) > 0 else ""
        # piece_key = parts[1].strip() if len(parts) > 1 else ""
        # self.untouched_piece = self.objects.get(piece_key, piece_key)
        # self.get_logger().info(f"Updated untouched_piece: {self.gear_data}")

    def untouched_piece_callback(self, msg: String):
        try:
            # Convert the incoming JSON-style string to a Python dict
            # Example expected message: '{"red": false, "green": true, "grey": false, ...}'
            self.gear_data = json.loads(msg.data)
        except Exception as e:
            self.get_logger().error(f"Failed to parse gear data: {e}")
            return
        
        self.untouched_pieces = []
        # Find the key (gear) whose value is True
        for gear, state in self.gear_data.items():
            if state is True:
                self.untouched_pieces.append(gear)
                # break  # stop after finding the first True entry

        # if self.untouched_piece:
        #     self.get_logger().info(f"Untouched gear detected: {self.untouched_piece}")
        # else:
        #     self.get_logger().info("No untouched gear detected.")


    def hand_speed_callback(self, msg: String):
        self.hand_speed = msg.data.strip()
        # self.get_logger().info(f"Updated hand_speed: {self.hand_speed}")

    # def hand_movement_callback(self, msg: String):
    #     self.hand_movement = msg.data.strip()
    #     # self.get_logger().info(f"Updated hand_movement: {self.hand_movement}")

    def emotion_callback(self, msg: String):
        self.emotion = msg.data.strip()
        # self.get_logger().info(f"Updated emotion: {self.emotion}")
   

    def pick_gears(self):
        import numpy as np
        from pathlib import Path

        # File to store last index
        last_index_file = Path('/tmp/last_index.npy')

        # Load last index if file exists
        if last_index_file.exists():
            try:
                self.last_index = int(np.load(last_index_file))
            except Exception:
                self.last_index = None

        # Choose a new index different from last_index
        possible_indices = [i for i in range(len(self.gears)) if i != self.last_index]
        if not possible_indices:
            possible_indices = list(range(len(self.gears)))  # fallback

        new_index = random.choice(possible_indices)
        self.last_index = new_index

        # Save the last index for persistence
        try:
            np.save(last_index_file, np.array(self.last_index))
        except Exception as e:
            self.get_logger().error(f"Failed to save last_index: {e}")

        gear1, gear2 = self.gears[new_index]
        pair_pick_str = f"Assign task to both robots, Lerobot1 pick {gear1} and Lerobot2 pick {gear2}"
        return pair_pick_str

    
    # --- Decision logic following A → B → C → D ---
    def evaluate_events(self):
        prompt = ""


        # --- B. Cumulative Hand Movement ---
        # elif self.hand_movement.lower() == "bad":
        #     prompt = (
        #         "Assign one of the lerobot to pick to one gear and other robot to pick the gear that mesh or join with it. "
        #     )
        #     self.get_logger().info(f"{prompt}")



        # --- C. Hand Speed ---
        if self.hand_speed.lower() == "high":
            prompt = "Reply the student to slow down and think carefully."
            self.get_logger().info(f"{prompt}")



        elif self.hand_speed.lower() == "low":
            # prompt = "Both Lerobot1 and Lerobot2 pick any pair of gears or pieces that mesh or join as per assembly instructions."
            # prompt = "Both LeRobot1 and LeRobot2, choose any one pair of gears or components and show them."

            # prompt = "LeRobot1 and LeRobot2, pick any PAIR of gears that join CORRECTLY according to assembly data **which has not been picked before**"
            # prompt = "Refer the sections Task specific Assembly Data and section Chat History and Time: to allocate LeRobot1 and LeRobot2, to pick any unexplored PAIR of gears. Use Assembly data to find a valid pair which hasn't been picked recently as per history. Both Lerobots robots should work together to pick a VALID PAIR that meshes."
            prompt=self.pick_gears()
            self.get_logger().info(f"{prompt}")



        # --- A. Untouched Gear ---
        # if self.untouched_piece_state and self.untouched_piece_state.lower() != "good":

        elif self.untouched_pieces:
            matched_pairs = []
            visited = set()  # to avoid duplicates like (red, green) and (green, red)

            for gear in self.untouched_pieces:
                pair_gear = self.pair.get(gear)
                if pair_gear and pair_gear in self.untouched_pieces:
                    # only add if this pair hasn't been processed already
                    if gear not in visited and pair_gear not in visited:
                        matched_pairs.append((gear, pair_gear))
                        visited.update([gear, pair_gear])

            # self.get_logger().info(f"Untouched gears {self.untouched_pieces}")
            if matched_pairs:
                prompt = f"Pick the pair :\n"
                pair = []
                for g1, g2 in matched_pairs:
                    pair.append(f"   {g1} gear and {g2} gear \n")
                pair_ = random.choice(pair)
                prompt = prompt  + pair_
                self.get_logger().info(prompt)

            else:
                random_gear = random.choice(self.untouched_pieces)
                prompt = f"Ask appropriate Lerobot to pick ONLY {random_gear} object"
                # prompt = f"Ask appropriate Lerobot to pick one of the untouched gear from the following: {self.untouched_pieces}"
                self.get_logger().info(prompt)



        # --- D. Emotion ---
        # elif self.emotion.lower() == "negative":
        #     prompt = "Reply with a short motivational message encouraging the student not to give up."
        #     self.get_logger().info(f"{prompt}")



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
