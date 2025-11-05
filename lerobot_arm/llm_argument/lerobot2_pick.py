from lerobot2_argument import pick_red_object, pick_yellow_object, pick_small_yellow_object, tasks_completed
import time

def main():
    time.sleep(1)
    print(f"Waiting for the code to be exe...")
    time.sleep(5)
    loop = 5
    for _ in range(loop):  
        pick_red_object()
        pick_yellow_object()
        pick_small_yellow_object()
    tasks_completed()

if __name__ == "__main__":
    main()