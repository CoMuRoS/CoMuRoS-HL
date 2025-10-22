#!/usr/bin/env python3

import time
import sys
import openai
from dataclasses import dataclass
from collections import deque
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from lerobot_replay_interfaces.srv import ReplayLerobot
import os
from ament_index_python.packages import get_package_share_directory


robot = 'lerobot2'  # Default robot name

class TaskManager(Node):
    """Handles ROS 2 communication, including subscribing and publishing task statuses."""

    instance = None  # Singleton instance



    def __init__(self):

        self.lerobot1_relative_position = "Fixed"
        self.lerobot1_relative_orientation = "Facing forward"
        self.lerobot1_carry_state = "Empty"
        self.lerobot1_arm_state = "Stowed"
        self.lerobot1_mode = "Idle"

        self.lerobot2_relative_position = "Fixed"
        self.lerobot2_relative_orientation = "Facing right"
        self.lerobot2_carry_state = "Empty"
        self.lerobot2_arm_state = "Stowed"
        self.lerobot2_mode = "Idle"




        if TaskManager.instance is None:
            node_name = robot + "_task_manager_args" if robot else "task_manager_args"
            super().__init__(node_name)
            self.task_complete = False  # Flag to track task status

            # Subscriber for task status messages
            self.status_subscriber = self.create_subscription(
                String, '/chat/task_status', self.status_callback, 10
            )

            self.status_subscriber_output = self.create_subscription(
                String, '/chat/output', self.status_callback_output, 10
            )

            # Publisher for task status updates
            self.task_status_publisher = self.create_publisher(
                String, '/chat/task_status', 10
            )

            self.robot_state_pub = self.create_publisher(String, '/robot_states', 10)
            self.robot_state_sub = self.create_subscription(String, '/robot_states', self.robot_state_callback,10)
            srv_name = robot+"_replay_episode_service"
            self.client1_ = self.create_client(ReplayLerobot, srv_name)


            TaskManager.instance = self  

    def robot_state_callback(self, msg):
        """Callback function to handle received messages and update robot state variables."""
        try:
            received_data = json.loads(msg.data)  # Convert string to JSON
            
            # Extract lerobot1 state if available
            if "lerobot1" in received_data:
                lerobot1_data = received_data["lerobot1"]
                self.lerobot1_relative_position = lerobot1_data.get("relative_position", "")
                self.lerobot1_relative_orientation = lerobot1_data.get("relative_orientation", "")
                self.lerobot1_carry_state = lerobot1_data.get("carry_state", "")
                self.lerobot1_arm_state = lerobot1_data.get("arm_state", "")
                self.lerobot1_mode = lerobot1_data.get("mode", "")

            # Extract lerobot2 state if available
            if "lerobot2" in received_data:
                lerobot2_data = received_data["lerobot2"]
                self.lerobot2_relative_position = lerobot2_data.get("relative_position", "")
                self.lerobot2_relative_orientation = lerobot2_data.get("relative_orientation", "")
                self.lerobot2_carry_state = lerobot2_data.get("carry_state", "")
                self.lerobot2_arm_state = lerobot2_data.get("arm_state", "")
                self.lerobot2_mode = lerobot2_data.get("mode", "")



            self.get_logger().info("Updated robot states")
            
        except json.JSONDecodeError as e:
            self.get_logger().error(f"Failed to parse JSON from message: {str(e)}")

    def status_callback(self, msg):
        """Callback to update task completion status."""
        print("in Status callback")
        print(f"Message data is {msg.data}")
        # global status_history  
        # status_history.append(msg.data)

        package_name = "lerobot_arm"
        directry = "config"
        package_path = get_package_share_directory(package_name)

        script_name = robot + "_task_status.txt"
        txt_file = os.path.join(package_path, directry, script_name)

        # Open the file in append mode ('a') to add new text without deleting old content
        with open(txt_file, "a") as file:
            file.write(msg.data + "\n")  # Concatenating newline in one step

        # print(f"Inside status_callback \nStatus History: {status_history}")
        if robot.lower() in msg.data.lower() and "stop" not in msg.data.lower():
            self.get_logger().info(f"Task completion confirmed: {msg.data}")
            self.task_complete = True  # Set flag to allow continuation

    def status_callback_output(self, msg):
        print(msg.data)

        package_name = "lerobot_arm"
        directry = "config"
        package_path = get_package_share_directory(package_name)

        script_name = robot + "_task_status.txt"
        txt_file = os.path.join(package_path, directry, script_name)
        
        if "Unknown" in msg.data:
            print("I am human")
            if "Plan" in msg.data or "Independent Tasks" in msg.data:
                print("over right")
                # Open the file in write mode ('w') to delete existing content and add new text
                with open(txt_file, "w") as file:
                    file.write("")
                self.get_logger().warn("Task Status file has been erased ...")


    def wait_for_completion(self):
        """Wait until a task completion message is received."""
        self.task_complete = False  # Reset before waiting
        print("Waiting for task completion...")
        while not self.task_complete:
            rclpy.spin_once(self, timeout_sec=0.1)  # Wait for a new message
            time.sleep(0.1)  # Small delay to prevent CPU overuse
        self.get_logger().info("Task completed successfully.")

    @staticmethod
    def get_task_manager():
        """Ensure a single instance of TaskManager exists."""
        if TaskManager.instance is None:
            if not rclpy.ok():
                rclpy.init()
            TaskManager.instance = TaskManager()
        return TaskManager.instance

# Define available actions
@dataclass
class TestOption:
    name: str
    id: int
    description: str
    example_code: str

option_list = [
    TestOption(
        name="Pick red object",
        id=0,
        description="This is used pick or show the red object or gear",
        example_code="pick_red_object()"
    ),
    TestOption(
        name="Pick yellow object",
        id=1,
        description="This is used pick or show the yellow object or gear",
        example_code="pick_yellow_object()"
    ),
    TestOption(
        name="Pick small yellow object",
        id=2,
        description="This is used pick or show the small yellow object or gear",
        example_code="pick_small_yellow_object()"
    )
]

def generate_python_code(user_prompt):
    """Generate Python code using OpenAI's GPT model based on available functions.No text just python code."""
    examples = "\n\n".join(
        [f"Function: {opt.name}\nDescription: {opt.description}\nExample Code:\n{opt.example_code}\n" for opt in option_list]
    )

    system_message = "You are a Python code generator for controlling a Lerobot Arm. Below are the available actions:\n\n" + examples

    try:
        response = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": system_message}, {"role": "user", "content": user_prompt}],
            max_tokens=500,
            temperature=0.0,
        )
        code = response.choices[0].message.content.strip()
        if "```python" in code:
            parts = code.split("```python")
            explanation = parts[0].strip()
            code = parts[1].split("```")[0].strip()
            return code, explanation
        return code, ""
    except Exception as e:
        print(f"Error generating Python code: {e}")
        return None, None

def execute_python_code(code):
    """Execute the generated Python code."""
    try:
        print("Executing the following Python code:")
        print(code)
        exec(code, globals())
    except SyntaxError as e:
        print(f"Syntax error in generated code: {e}")
    except Exception as e:
        print(f"Error executing Python code: {e}")


def tasks_completed():
    node = TaskManager.get_task_manager()
    msg = String()
    msg.data = f"{robot.capitalize()} (status) : TASKS COMPLETE"
    print(msg.data)
    node.task_status_publisher.publish(msg)


def pick_red_object():
    node = TaskManager.get_task_manager()
    pick_the_object("red gear")
    # node.wait_for_completion()
    time.sleep(2)
    print("The red object has been picked up successfully.")

def pick_yellow_object():
    node = TaskManager.get_task_manager()
    pick_the_object("yellow gear")
    # node.wait_for_completion()
    time.sleep(2)
    print("The yellow object has been picked up successfully.")

def pick_small_yellow_object():
    node = TaskManager.get_task_manager()
    pick_the_object("small yellow gear")
    # node.wait_for_completion()
    time.sleep(2)
    print("The small yellow object has been picked up successfully.")



def pick_the_object(object_name):
    node = TaskManager.get_task_manager()
    node.get_logger().info(f"Picking up the object: {object_name}")

    # Wait for the service to be available
    while not node.client1_.wait_for_service(timeout_sec=1.0):
        node.get_logger().info('⏳ Waiting for lerobot1_replay_episode_service...')

    # Create and populate ONE request object
    request = ReplayLerobot.Request()
    request.robot_type = "so101_follower"
    request.robot_port = "/dev/ttyACM1"
    request.robot_id = "follower_1"

    # Choose dataset repo_id based on object name
    if object_name == "red gear":
        request.repo_id = "SurajChess/so101-leftarm-redgear1"
    elif object_name == "yellow gear":
        request.repo_id = "SurajChess/so101-leftarm-yellowgear1"
    elif object_name == "small yellow gear":
        request.repo_id = "SurajChess/so101-leftarm-smallyellowgear1"
    else:
        node.get_logger().warn(f"Unknown object '{object_name}', no matching repo_id!")
        return

    request.replay_episode = 0

    # Send request
    node.get_logger().info("Sending replay request to service...")
    future = node.client1_.call_async(request)
    rclpy.spin_until_future_complete(node, future)

    # Handle response
    if future.result() is not None:
        result = future.result()
        print(f"Service response: success={result.success}, message='{result.message}'")
    else:
        print(f"Service call failed: {future.exception()}")


def main():

    if len(sys.argv) < 2:
        print("Usage: python3 filename.py 'user_prompt'")
        sys.exit(1)

    user_prompt = " ".join(sys.argv[2:]).lower()  
    global robot
    robot = sys.argv[1]
    print(f"Robot: {robot}")
    print(f"User prompt: {user_prompt}")

    robot=robot.strip()

    package_name = "lerobot_arm"
    directry = "config"
    package_path = get_package_share_directory(package_name)

    script_name = robot + '_task_status.txt'
    txt_file = os.path.join(package_path, directry, script_name)

    try:
        # Read old content
        with open(txt_file, "r") as file:
            history = file.read()
    
    except Exception as e:
        print(f"Error reading JSON file: {str(e)}")

    script_name = robot + '_robot_states.json'
    file_path = os.path.join(package_path, directry, script_name)


    data_str = "{}"  # Default empty JSON string
    try:
        with open(file_path, "r") as json_file:
            data = json.load(json_file)
            data_str = json.dumps(data, indent=4)  # Convert JSON object to formatted string
    except Exception as e:
        print(f"Error reading JSON file: {str(e)}")


    full_prompt = f"Recent task status history:\n{history}\n Current state of all robots:\n{data_str}\n Task to be performed: {user_prompt} "
    # " Refer to status history. If robot has completed find and goto successfully(check task status) only then pick directly else do find and goto object before pick."

    print("WARNING: Ensure there are no obstacles around the robot.")
    print(f"history \n{history}")
    print(f"Json String \n {data_str}")
    print(f"user prompt \n {user_prompt}")
    print(f"full prompt\n {full_prompt}")

    if user_prompt in ["stop", "exit", "done"]:
        print("Exiting the program. Goodbye!")
        sys.exit(0)

    generated_code, explanation = generate_python_code(full_prompt)


    if generated_code:
        print(f"\nStatus History: \n{history}")
        print(f"\nUser prompt: \n{user_prompt}")
        print("\nExplanation:")
        print(f"{explanation}\n")
        print("Generated Python Code:")
        print(generated_code)
        execute_python_code(generated_code)
        tasks_completed()
    else:
        print("Could not generate Python code for the given prompt.")

    time.sleep(1)


def main_():
    time.sleep(1)
    print(f"Waiting for the code to be exe...")
    time.sleep(3)
    for _ in range(1):  # Change range for more iterations
        pick_red_object()
        pick_yellow_object()
        pick_small_yellow_object()
        tasks_completed()

if __name__ == "__main__":
    main()
    # main_()