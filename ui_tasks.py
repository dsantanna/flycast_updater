"""Entrega limitada de tarefas para o loop da interface."""

import queue
import time


def drain_ui_queue(tasks, schedule, max_tasks=40, budget_ms=8, clock=time.perf_counter):
    deadline = clock() + budget_ms / 1000
    processed = 0
    while processed < max_tasks and clock() < deadline:
        try:
            delay, callback, args = tasks.get_nowait()
        except queue.Empty:
            break
        if callback is not None:
            schedule(delay, callback, *args)
        processed += 1
    return not tasks.empty()
