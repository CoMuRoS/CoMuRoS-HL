import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import openai
import os

class TimerNode(Node):
    def __init__(self):
        super().__init__('timer_node')
        openai.api_key = os.getenv('OPENAI_API_KEY')  # Set your OpenAI API key via environment variable
        self.history_current = "chat_history_current.txt"  # Adjust path as needed
        self.chat_log = []
        self.load_history()
        self.publisher_ = self.create_publisher(String, '/chat/input', 10)
        self.subscription = self.create_subscription(String,'/chat/output',self.listener_callback,10)
        self.timer_period = 1.0  # seconds
        self.counter = 0
        self.limit = 240  # 4 minutes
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

    def timer_callback(self):
        self.counter += 1
        self.get_logger().info(f"Counter: {self.counter} seconds")

        if self.counter >= self.limit:
            msg = String()
            msg.data = f"Tutorbot (msg)|{self.counter} Seconds have elapsed"
            self.publisher_.publish(msg)
            self.get_logger().info(f'Publishing: "{msg.data}"')
            self.counter = 0  # auto-reset after publish

    def listener_callback(self, msg):
        try:
            self.load_history()
            history = '\n'.join(self.chat_log) + f'\nLatest output: {msg.data}'
            # prompt = f"Human is a student learning about gears. If the exactly last conversation in this chat history has human asking related to gears or help regarding anything else ? Answer with 'yes' or 'no' only. History:\n{history}"
            
            
            prompt = f"""
            [INSTRUCTIONS]
            Human is a student learning about gears.
            If the exactly last conversation in this chat history has human asking related to gears or help regarding anything else ?
            In first three minutes of conversation only, answer with 'no' irrespective of what human says.



            Refer CHAT HISTORY with time stamps below:
            --------------------
            {history}
            --------------------

            [OUTPUT FORMAT]
            Respond with exactly one word:
            - "yes" → if the human is asking for help.
            - "no" → if not.

            Do not include any extra explanation, punctuation, or words.
            """

            response = openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=600,
                temperature=0.5,
            )
            content = response.choices[0].message.content.strip().lower()
            if 'yes' in content:
                self.counter = 0
                self.get_logger().info('Detected task manager helping human, counter reset to 0.')

        except Exception as e:
            self.get_logger().error(f'Error in OpenAI call: {str(e)}')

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