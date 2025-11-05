#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
import cv2
import threading
import os
from ament_index_python.packages import get_package_share_directory


class FacialExpression(Node):
    def __init__(self):
        super().__init__('facial_expression')

        # --- Locate package data directory ---
        package_name = "tutor_bot"        # ← change if your package name differs
        data_dir = "videos"               # folder inside share/<pkg>/
        package_path = get_package_share_directory(package_name)
        self.video_dir = os.path.join(package_path, data_dir)

        # --- Map expression modes to video paths ---
        self.video_map = {
            0: os.path.join(self.video_dir, "watching.mp4"),
            1: os.path.join(self.video_dir, "listening2.mp4"),
            -1: os.path.join(self.video_dir, "speaking.mp4"),
        }

        # --- Default mode: start with watching ---
        self.current_mode = 0
        self.cap = None
        self.lock = threading.Lock()
        self.running = True

        # --- ROS 2 subscriber ---
        self.sub = self.create_subscription(
            Int32, '/face_mode', self.mode_callback, 10
        )

        # --- ROS 2 parameter for monitor index ---
        self.declare_parameter("monitor_index", 1)
        self.monitor_index = (
            self.get_parameter("monitor_index").get_parameter_value().integer_value
        )

        # --- Start display thread ---
        self.thread = threading.Thread(target=self.video_loop, daemon=True)
        self.thread.start()

        self.get_logger().info(
            f"FacialExpression node started — default mode: watching (0)\nVideos at {self.video_dir}"
        )

    def open_video(self, mode):
        """Safely open the correct video based on mode."""
        video_path = self.video_map.get(mode)
        if video_path and os.path.exists(video_path):
            self.cap = cv2.VideoCapture(video_path)
            if not self.cap.isOpened():
                self.get_logger().error(f"Failed to open video: {video_path}")
                self.cap = None
            else:
                self.get_logger().info(f"Playing: {os.path.basename(video_path)}")
        else:
            self.get_logger().warn(f"Video not found for mode {mode}: {video_path}")
            self.cap = None

    def mode_callback(self, msg):
        """Switch videos according to the received Int32 mode."""
        new_mode = msg.data

        # Ignore duplicate messages
        if new_mode == self.current_mode:
            return

        with self.lock:
            self.get_logger().info(f"Facial expression changed → {new_mode}")
            self.current_mode = new_mode

            # Release previous video and open new one
            if self.cap is not None:
                self.cap.release()
            self.open_video(self.current_mode)

    def video_loop(self):
        import numpy as np
        from screeninfo import get_monitors  # ← supports multi-monitor setups

        window_name = "Facial Expression"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

        # --- Detect monitors ---
        monitors = get_monitors()
        if not monitors:
            self.get_logger().warn("No monitors detected, defaulting to 1920x1080")
            screen_w, screen_h = 1920, 1080
            offset_x, offset_y = 0, 0
        else:
            idx = min(self.monitor_index, len(monitors) - 1)
            mon = monitors[idx]
            screen_w, screen_h = mon.width, mon.height
            offset_x, offset_y = mon.x, mon.y
            self.get_logger().info(
                f"Using monitor {idx}: {screen_w}x{screen_h} at ({offset_x}, {offset_y})"
            )

        # Move and set fullscreen on the selected monitor
        cv2.moveWindow(window_name, offset_x, offset_y)
        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

        # --- Open default video ---
        with self.lock:
            self.open_video(self.current_mode)

        while self.running:
            frame = None
            with self.lock:
                if self.cap is not None:
                    ret, frame = self.cap.read()
                    if not ret:
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue

            if frame is not None:
                # --- Resize to fill screen (COVER mode) ---
                h, w = frame.shape[:2]
                scale = max(screen_w / w, screen_h / h)
                new_w, new_h = int(w * scale), int(h * scale)
                resized = cv2.resize(frame, (new_w, new_h))

                # Crop center region to screen size
                x_start = max((new_w - screen_w) // 2, 0)
                y_start = max((new_h - screen_h) // 2, 0)
                cropped = resized[y_start:y_start + screen_h, x_start:x_start + screen_w]

                cv2.imshow(window_name, cropped)

            key = cv2.waitKey(30) & 0xFF
            if key == 27:  # ESC key
                cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
                cv2.resizeWindow(window_name, 640, 480)
                self.running = False
                break

        cv2.destroyAllWindows()

    def destroy_node(self):
        self.running = False
        if self.cap is not None:
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = FacialExpression()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
