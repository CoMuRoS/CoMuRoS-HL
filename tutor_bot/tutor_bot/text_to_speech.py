#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String, Int32
import edge_tts
from pydub import AudioSegment
import os
import tempfile
import re
import threading
import subprocess
import asyncio

class TTSSpeaker(Node):
    def __init__(self):
        super().__init__("tts_speaker")
        # Declare parameters for voice selection
        self.declare_parameter("voice_name", "en-CA-ClaraNeural")  # Male voice to differ from female
        # Subscribe to /chat/output topic
        self.sub = self.create_subscription(String, "/chat/output", self.chat_output_callback, 10)
        # Publisher for /face_mode topic
        self.face_mode_pub = self.create_publisher(Int32, "/face_mode", 10)
        self.get_logger().info("TTS Speaker node started. Listening for Task Manager messages on /chat/output.")
        # Lock to ensure thread-safe TTS operations
        self.tts_lock = threading.Lock()
        # Timer for continuous publishing
        self.face_mode_timer = None
        self.is_speaking = False

    def publish_face_mode(self):
        """Publish -1 to /face_mode while speaking."""
        if self.is_speaking:
            face_mode_msg = Int32()
            face_mode_msg.data = -1
            self.face_mode_pub.publish(face_mode_msg)
            self.get_logger().debug("Published -1 to /face_mode")

    def chat_output_callback(self, msg):
        """Callback for /chat/output topic."""
        if "Task Manager:" in msg.data:
            match = re.search(r"Task Manager:\s*(.+)", msg.data)
            if match:
                text = match.group(1).strip()
                self.get_logger().info(f"Extracted Task Manager text: {text}")
                threading.Thread(target=lambda: asyncio.run(self.speak_text(text))).start()
            else:
                self.get_logger().warn("Failed to extract Task Manager text from message.")
        else:
            self.get_logger().debug("Ignoring non-Task Manager message.")

    async def speak_text(self, text):
        """Convert text to speech with Edge TTS and play it without effects."""
        with self.tts_lock:
            try:
                self.get_logger().info(f"Generating speech for: {text}")
                # Get voice parameter
                voice_name = self.get_parameter("voice_name").value
                # Create temporary files for MP3 and WAV
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_mp3, \
                     tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
                    temp_mp3_filename = temp_mp3.name
                    temp_wav_filename = temp_wav.name
                    # Generate speech with Edge TTS (no pitch or rate modifications)
                    communicate = edge_tts.Communicate(text, voice_name)
                    await communicate.save(temp_mp3_filename)
                    self.get_logger().info(f"Generated MP3 file: {temp_mp3_filename}")
                    # Convert MP3 to WAV for aplay compatibility
                    audio = AudioSegment.from_mp3(temp_mp3_filename)
                    audio.export(temp_wav_filename, format="wav")
                    self.get_logger().info(f"Converted to WAV: {temp_wav_filename}")
                    # Start publishing -1 to /face_mode at 10 Hz
                    self.is_speaking = True
                    self.face_mode_timer = self.create_timer(0.1, self.publish_face_mode)
                    # Play the audio using aplay
                    subprocess.run(["aplay", "-D", "default", "--quiet", temp_wav_filename], check=True)
                    # Stop publishing
                    self.is_speaking = False
                    if self.face_mode_timer:
                        self.face_mode_timer.cancel()
                        self.face_mode_timer = None
                    self.get_logger().info("Finished speaking.")
                    # Clean up temporary files
                    os.remove(temp_mp3_filename)
                    os.remove(temp_wav_filename)
            except Exception as e:
                self.get_logger().error(f"TTS or playback error: {str(e)}")
                # Ensure timer is stopped on error
                self.is_speaking = False
                if self.face_mode_timer:
                    self.face_mode_timer.cancel()
                    self.face_mode_timer = None

def main(args=None):
    if not rclpy.ok():
        rclpy.init(args=args)
    node = TTSSpeaker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.face_mode_timer:
            node.face_mode_timer.cancel()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == "__main__":
    main()