#!/usr/bin/env python3

import time
import json
import rclpy
import subprocess
from rclpy.node import Node
from std_msgs.msg import String
import threading
import os
import sys
from ament_index_python.packages import get_package_share_directory

class LerobotLLM(Node):
    def __init__(self, name): 
        node_name = name + '_task_manager'
        topic_name = name + '_task_status'
        super().__init__(node_name)
        self._name = name

        self.get_logger().info('Task Manager Subscriber node has started.')

        self.declare_parameter('use_sim', False)
        self.use_sim = self.get_parameter('use_sim').value

        # Subscription to task manager JSON topic
        self.subscription1 = self.create_subscription(String, '/task_manager/tasks_json', self.callback, 10)
        self.subscription2 = self.create_subscription(String, '/chat/output', self.callback_status, 10 )

        self.node_status = self.create_publisher(String, '/chat/task_status', 10)
        self.robot_state_pub = self.create_publisher(String, '/robot_states', 10)
        self.lerobot_state_publ = self.create_publisher(String, topic_name, 10)
        # self.task_json_pub = self.create_publisher(String, '/task_manager/tasks_json', 10)

        self.get_logger().info('Chat Output Subscriber node has started.')

        # Subscription to chat history (use a different topic to avoid duplication)
        self.subscription3 = self.create_subscription( String, '/chat/history',  self.callback_history, 10 )
        self.chat_status_sub = self.create_subscription(String, '/chat/task_status', self.callback_chat_status, 10)
        self.initialise_empty()

        # self.interrupt_timer = self.create_timer(0.5, self.interrupt_timer_callback)
        self.timer1 = self.create_timer(0.5, self.timer_callback1)


        self.interrupt = False
        self.task_inprogress = False
        self.task_complete_ = False
        self.interrupt_msg = ""
        self.in_progress_msg = ""  
        self.task_comp_msg = ""
        self.check_for_task_complete = False
        self.lerobot_task_old = None
        self.subprocess_instance = None
        # self.msg_data = ""

        self.interrupt_sub = self.create_subscription(String, '/task_manager/tasks_json', self.interrupt_callback, 10)

        self.get_logger().info('Chat History Subscriber node has started.')

    def callback_chat_status(self, msg):
        # if self.check_for_task_complete:
        #     self.check_for_task_complete = False

        if f"{self._name.capitalize()} (status) : TASKS COMPLETE" ==  msg.data:
            print("Task Complete")
            self.lerobot_tasks_completed()


    def timer_callback1(self):
        # print("Timer Callback")
        msg = String()

        if self.interrupt:
            # print("Interrupted")
            
            msg.data = self.interrupt_msg
            self.lerobot_state_publ.publish(msg)
            # self.get_logger().info('Publishing: "%s"' % msg.data)


        if self.task_inprogress :
            # print("In Progress")
           
            msg.data = self.in_progress_msg
            self.lerobot_state_publ.publish(msg)
            # self.get_logger().info('Publishing: "%s"' % msg.data)

        if self.task_complete_ :
            # print("Task Complete")
            
            msg.data = self.task_comp_msg
            self.lerobot_state_publ.publish(msg)
            # self.get_logger().info('Publishing: "%s"' % msg.data)



    def lerobot_tasks_interrupted(self):
        # node = TaskManager.get_task_manager()
        self.task_complete_ = False
        self.task_inprogress = False
        self.interrupt = True
        self.interrupt_msg = f"{self._name.capitalize()} (status) : {self.lerobot_tasks} : INTERRUPTED"
        print(self.interrupt_msg)

    def lerobot_tasks_inprogress(self):
        # node = TaskManager.get_task_manager()
        self.task_complete_ = False
        self.interrupt = False
        self.task_inprogress = True
        self.in_progress_msg = f"{self._name.capitalize()} (status) : {self.lerobot_tasks} : IN PROGRESS"
        print(self.in_progress_msg)


    def lerobot_tasks_completed(self):
        # node = TaskManager.get_task_manager()
        self.task_inprogress = False
        self.interrupt = False
        self.task_complete_ = True
        self.task_comp_msg = f"{self._name.capitalize()} (status) : {self.lerobot_tasks} : TASKS COMPLETE"


        # # Make a copy so you don't change the original data structure
        # modified_tasks = dict(self.msg_data)

        # # Clear only the 'lerobot' field
        # if 'lerobot' in modified_tasks:
        #     modified_tasks['lerobot'] = []

        # json_msg = json.dumps(modified_tasks)

        # self.task_json_pub.publish(json_msg)

        print(self.task_comp_msg)

    def initialise_empty(self):
        print("Initialising Base Robot States")
        updated_data = {

            "lerobot1": {
                "relative_position": "Fixed",
                "relative_orientation": "Facing forward",
                "carry_state": "Empty",
                "arm_state": "Stowed",
                "mode": "Idle"
            },

            "lerobot2": {
                "relative_position": "Fixed",
                "relative_orientation": "Facing right",
                "carry_state": "Empty",
                "arm_state": "Stowed",
                "mode": "Idle"
            }
            
        }
        
        # Convert to string and publish
        msg = String()
        msg.data = json.dumps(updated_data)
        # msg.data = "Hello World"
        self.robot_state_pub.publish(msg)
        self.get_logger().info(f"Published modified data: {msg.data}")


    def interrupt_callback(self, msg):
        try:
            data = json.loads(msg.data)  # Parse JSON
            robot_tasks = data.get("robot_tasks", {})
            updated_tasks = {}

            for key, value in robot_tasks.items():
                # Convert heading to lowercase and replace spaces with underscores
                new_key = key.lower().replace(" ", "_")
                updated_tasks[new_key] = value

            # Build new JSON
            new_json = {
                "robot_tasks": updated_tasks,
                "sequence": data.get("sequence", "")
            }

            print("New JSON:")
            print(new_json)
            print("\n\n\n Interrput callback")
            print(data)
            print("\n\n\n")
            # Extract the lerobot task correctly
            lerobot_task = new_json.get("robot_tasks", {}).get("x_arm", "").strip()

            if "stop" in lerobot_task.strip().lower():
                # publish new task topic as lerobot task interrupted
                print("Received STOP command. Terminating subprocess.")
                if self.subprocess_instance:
                    self.subprocess_instance.terminate()
                    self.subprocess_instance.wait()  # Ensure the process fully stops
                    self.subprocess_instance = None  # Reset the process instance
                    subprocess.run("pkill -f 'gnome-terminal'", shell=True)

                mssg = String()
                mssg.data = f"{self._name.capitalze()} (status) : STOP TASKS COMPLETE"
                self.node_status.publish(mssg)

                self.lerobot_tasks_interrupted()
                
            # else:
            #     self.interrupt = False
        except json.JSONDecodeError:
            self.get_logger().error("Failed to decode JSON message.")


    # def wait_for_subprocess_and_complete(self, lerobot_task):
    #     print("Waiting for subprocess in background thread...")
    #     if self.subprocess_instance:
    #         self.subprocess_instance.wait()
    #     # Optional delay so the timer catches "IN PROGRESS"
    #     time.sleep(1) 
    #     self.lerobot_tasks_completed(lerobot_task)

    def remove_apostrophes(self, text):
        return text.replace("'", "")

    def callback(self, msg):
        # print("callback")
        
        try:

            data = json.loads(msg.data)  # Parse JSON
            print(data)
            robot_tasks = data.get("robot_tasks", {})
            updated_tasks = {}

            for key, value in robot_tasks.items():
                # Convert heading to lowercase and replace spaces with underscores
                new_key = key.lower().replace(" ", "_")
                updated_tasks[new_key] = value

            # Build new JSON
            new_json = {
                "robot_tasks": updated_tasks,
                "sequence": data.get("sequence", "")
            }

            print("New JSON:")
            print(new_json)


            # Extract the lerobot task correctly
            lerobot_task = new_json.get("robot_tasks", {}).get(self._name, "").strip()
            print(f"Extracted {self._name} task: {lerobot_task}")
            if not lerobot_task:
                lerobot_task = f"No {self._name} task found."
                self.get_logger().info(f'{self._name} task: {lerobot_task}')
                return
            
            self.lerobot_tasks = lerobot_task

            # Log the extracted task
            self.get_logger().info(f'{self._name} task: {self.lerobot_tasks}') 

            # if not self.lerobot_task_old == None:
            # if self.lerobot_task_old == lerobot_task or self.task_inprogress: # dont give again on going task
            #     return
            
            self.get_logger().info("task is in progress ...")
            self.lerobot_tasks_inprogress()

            # Execute the Python script with the extracted task
            self.get_logger().info("Executing script with the extracted task...")
            self.execute_script(lerobot_task)

            self.lerobot_task_old = lerobot_task
            print("callback end")


            # threading.Thread(
            #     target=self.wait_for_subprocess_and_complete,
            #     args=(lerobot_task,),
            #     daemon=True
            # ).start()


            # # Wait until the subprocess finishes
            # print("Waiting for subprocess to finish...")
            # while self.subprocess_instance:
            #     print("Waiting inside for subprocess to finish...")
            #     self.subprocess_instance.wait()

            # self.lerobot_tasks_completed(lerobot_task)

        except json.JSONDecodeError:
            self.get_logger().error("Failed to decode JSON message.")

    def execute_script(self, user_prompt):
        print("Tassk is executing ...")
        user_prompt = self.remove_apostrophes(user_prompt)

        package_name = "lerobot_arm"
        package_path = get_package_share_directory(package_name)

        script_name = "lerobot2_argument.py"
        script_path = os.path.join(package_path, "llm_argument", script_name)

        try:
            print("New terminal Opened")

            if self.use_sim:
                script_name = "lerobot2_argument.py"
                script_path = os.path.join(package_path, "llm_argument", script_name)
                self.command = f"gnome-terminal -- bash -c 'python3 {script_path}  \'{self._name}'\   \"{user_prompt}\"; read -p \"Press Enter to exit...\"'"
            else :
                script_name = "lerobot2_argument.py"
                script_path = os.path.join(package_path, "llm_argument", script_name)
                self.command = f"gnome-terminal -- bash -c 'python3 {script_path} \'{self._name}'\  \"{user_prompt}\"; read -p \"Press Enter to exit...\"'"

            self.subprocess_instance = subprocess.Popen(self.command, shell=True)

            # script_path = "/home/bhavi/turtlebot3_ws/src/Murogai/lerobot/lerobot/llm_argument/llm_lerobot_argument.py"
            # self.subprocess_instance = subprocess.Popen(
            #     ["python3", script_path, user_prompt],
            #     stdout=subprocess.PIPE,
            #     stderr=subprocess.PIPE
            # )

            
            
            self.get_logger().info(f'Executed {script_name} with user prompt: {user_prompt}')
            # self.check_for_task_complete = True
            # if /chat/task_status == "complete":
            #   self.lerobot_tasks_completed(user_prompt)

        except Exception as e:
            self.get_logger().error(f"Failed to execute {script_name}: {str(e)}")


    def callback_status(self, msg):
        try:
            data2 = msg.data
            self.get_logger().info(f'Latest Chat: {data2}')

            package_name = "lerobot_arm"
            package_path = get_package_share_directory(package_name)

            script_name = self._name + '_task_status.txt'
            script_path = os.path.join(package_path, "config", script_name)

            if "Unknown" in msg.data:
                print("I an human")
                if "Plan" in msg.data or "Independent Tasks" in msg.data:
                    print("over right")
                    # Open the file in write mode ('w') to delete existing content and add new text
                    with open(script_path, "w") as file:
                        file.write("")
                    self.get_logger().warn("Task Status file has been erased ...")


        except Exception as e:
            self.get_logger().error(f"Failed to process chat output: {str(e)}")

    def callback_history(self, msg):
        try:
            data3 = msg.data
            self.get_logger().info(f'Chat history: {data3}')
        except Exception as e:
            self.get_logger().error(f"Failed to process chat history: {str(e)}")

def clear_files(name='lerobot1'):

    package_name = "lerobot_arm"
    package_path = get_package_share_directory(package_name)

    script_name = name + '_task_status.txt'
    print(script_name)
    script_path = os.path.join(package_path, "config", script_name)
    open(script_path, 'w').close() 

    script_name = name + '_robot_states.json'
    print(script_name)
    script_path = os.path.join(package_path, "config", script_name)
    open(script_path, 'w').close()  


    # print("cleaning the files completed")

def main(args=None):

    name = 'lerobot2'
    if len(sys.argv) > 1:
        name = sys.argv[1]

    clear_files(name)
    rclpy.init(args=args)
    node = LerobotLLM(name)
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":  # Fixed main guard
    main()