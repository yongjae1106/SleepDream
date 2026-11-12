import time

import config

running = False
stack = []
frame_time = 0.0


def change_mode(mode):
    if stack:
        stack.pop().finish()
    stack.append(mode)
    mode.init()


def push_mode(mode):
    if stack:
        stack[-1].pause()
    stack.append(mode)
    mode.init()


def pop_mode():
    if stack:
        stack.pop().finish()
    if stack:
        stack[-1].resume()
    else:
        quit()


def quit():
    global running
    running = False


def run(start_mode):
    global running, stack, frame_time
    running = True
    stack = [start_mode]

    frame_time = 0.0
    current_time = time.time()
    try:
        start_mode.init()
        while running:
            stack[-1].handle_events()
            if not running:
                break
            stack[-1].update()
            stack[-1].render()
            now = time.time()
            frame_time = min(now - current_time, config.MAX_FRAME_TIME)
            current_time = now
    finally:
        while stack:
            stack.pop().finish()
        running = False
