#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_msgs.msg import Int32
import socket
import threading


class ESP32SwitchPublisher(Node):
    def __init__(self):
        super().__init__('esp32_switch_publisher')

        # === ROS2 Publisher ===
        self.publisher_ = self.create_publisher(String, '/speaking_switch_state', 10)
        self.face_pub = self.create_publisher(Int32, '/face_mode', 10)

        # === TCP Client Config ===
        self.esp32_ip = "192.168.0.189"   # 🔹 Replace with ESP32 IP
        self.port = 5000

        self.get_logger().info(f"Connecting to ESP32 at {self.esp32_ip}:{self.port} ...")

        try:
            self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client.connect((self.esp32_ip, self.port))
            self.get_logger().info("Connected to ESP32!")
        except Exception as e:
            self.get_logger().error(f"Could not connect to ESP32: {e}")
            return

        # === Run listener in background thread ===
        self.listener_thread = threading.Thread(target=self.listen_esp32, daemon=True)
        self.listener_thread.start()

    def listen_esp32(self):
        while rclpy.ok():
            try:
                data = self.client.recv(1024)
                if not data:
                    continue
                msg_str = data.decode().strip()
                self.get_logger().info(f"Received from ESP32: {msg_str}")

                ros_msg = String()
                ros_msg.data = msg_str
                self.publisher_.publish(ros_msg)

                if msg_str == "PRESSED":
                    face_msg = Int32()
                    face_msg.data = -1  # speaking mode
                    self.face_pub.publish(face_msg)
                elif msg_str == "RELEASED":
                    face_msg = Int32()
                    face_msg.data = 0  # watching mode
                    self.face_pub.publish(face_msg)
                    
            except Exception as e:
                self.get_logger().error(f"Connection error: {e}")
                break

        self.client.close()


def main(args=None):
    rclpy.init(args=args)
    node = ESP32SwitchPublisher()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
