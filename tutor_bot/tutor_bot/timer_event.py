import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import openai
import os
import re

class TimerNode(Node):
    def __init__(self):
        super().__init__('timer_node')
        openai.api_key = os.getenv('OPENAI_API_KEY')  # Set your OpenAI API key via environment variable
        self.history_current = "chat_history_current.txt"  # Adjust path as needed
        self.chat_log = []
        self.load_history()
        self.publisher_ = self.create_publisher(String, '/chat/input', 10)
        self.chat_sub = self.create_subscription(String,'/chat/output',self.listener_callback,10)
        self.time_sub = self.create_subscription(String, '/current_time', self.current_time_callback, 10)
        self.start_counting_helps = False
        self.timer_period = 1.0  # seconds
        self.counter = 0
        self.total_help = 0
        self.limit = 120  # seconds
        self.no_reply_start_limit = 3

        if self.no_reply_start_limit * 60 >= self.limit:
            self.no_first_help = True
        else:
            self.no_first_help = False

        self.timer = self.create_timer(self.timer_period, self.timer_callback)
        self.get_logger().info('Timer node initialized')

    def load_history(self):
        """Loads previous chat history from file."""
        if os.path.exists(self.history_current):
            try:
                with open(self.history_current, "r") as file:
                    self.chat_log = file.read().splitlines()
                # self.get_logger().info(f"Loaded {len(self.chat_log)} previous messages.")
            except Exception as e:
                self.get_logger().error(f"Failed to load history: {e}")

    def current_time_callback(self, msg: String):
        minutes = re.search(r'Minutes:\s*(\d+)', msg.data)
        if minutes:
            minute = int(minutes.group(1))
            if minute >= self.no_reply_start_limit :
                self.start_counting_helps = True

    def timer_callback(self):
        self.counter += 1
        self.get_logger().info(f"Counter: {self.counter} seconds")

        if self.counter >= self.limit and self.total_help <  5:
            if not self.no_first_help :
                msg = String()
                self.total_help -=1
                msg.data = f"Clock (msg)| [EVENT]{self.counter} Seconds have elapsed"
                self.publisher_.publish(msg)
                self.get_logger().info(f'Publishing: "{msg.data}"')
            self.no_first_help = False
            self.counter = 0  

        if self.total_help == 5:
            msg = String()
            msg.data = "All the helps are used."
            self.publisher_.publish(msg)
            self.get_logger().info(f'Publishing: "{msg.data}"')
        
    def listener_callback(self, msg:String):
        try:
            self.load_history()
            history = '\n'.join(self.chat_log) + f'\nLatest output: {msg.data}'

            if not self.start_counting_helps :
                return
            # prompt = (
            #     " Human is a student learning about gears. "
            #     " Your job is to know whether any help is done or not. "
            #     "  ** During the first 3 minutes of the TASK, always answer 'no' regardless of what the human says. ** "
            #     " If the Task Manager helps by answering or doing tasks or motivating or asking a return question, that counts as help. "
            #     # " Human asking for help is not considered as help. "
            #     " Never consider human prompt as a help"
            #     " Task Manager asking how can it help is not considered as help"
            #     " General speaking or normal conversation is not considered as help, speaking about gears or the task or gears assembly is considered as help. "
            #     " In the latest output If Task Manager assigned any task then it is considered as help and emotional motivation to keep going or not giveup is considered as help and should lead to yes "
            #     " Beside based on only Task Managers reply and not based on Human's request. \n\n"

            #     "CHAT HISTORY:\n"
            #     f"{history}\n\n"

            #     "2. Output Format: "
            #     "  - Respond with one word only:\n"
            #     "    - 'yes' → if any form of task or emotional help or support occurred.\n"
            #     "    - 'no' if not."
            #     "  - Do not include any extra explanation, punctuation, or words."
            # )

            # response = openai.chat.completions.create(
            #     model="gpt-4o",
            #     messages=[{
            #         "role": "user",
            #         "content": prompt}],
            #     max_tokens=400,
            #     temperature=0.5
            # )

            # content = response.choices[0].message.content.strip().lower()


            # if content == "yes":

            if 'Task Manager:' in msg.data:
                self.counter = 0
                self.get_logger().info("Detected help → counter reset to 0.")
                # if "Four helps have been made. Your Quota for help has been exhausted. I can't help you anymore." in msg.data:
                #     self.get_logger().info("Total help not increades")
                #     return
                self.total_help +=1
                self.get_logger().info("Total Help Count Increased")
        

        except Exception as e:
            self.get_logger().error(f"Error in OpenAI call: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = TimerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.timer is not None:
            node.timer.destroy()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()