from lerobot1_argument import pick_brown_object, pick_green_object, pick_grey_object, tasks_completed
import time

def main():
    time.sleep(1)
    print(f"Waiting for the code to be exe...")
    time.sleep(5)
    loop = 5
    for _ in range(loop):  
        pick_green_object()
        pick_grey_object()
        pick_brown_object()
    tasks_completed()

if __name__ == "__main__":
    main()