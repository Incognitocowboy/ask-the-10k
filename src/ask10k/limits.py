"""A site-wide cap on questions per hour, shared by every visitor.

The per-visit cap in the app resets when someone reloads the page; this one
doesn't, so a bot or a reload loop can't run up the API bill.
"""

import threading
import time


class HourlyLimit:
    def __init__(self, per_hour, clock=time.monotonic):
        self.per_hour = per_hour
        self.clock = clock
        self.lock = threading.Lock()  # visitors are served on separate threads
        self.window_start = clock()
        self.used = 0

    def try_use(self):
        """Take one question from this hour's allowance. False if none are left."""
        with self.lock:
            if self.clock() - self.window_start >= 3600:
                self.window_start, self.used = self.clock(), 0
            if self.used >= self.per_hour:
                return False
            self.used += 1
            return True

    def refund(self):
        """Give a question back (e.g. when Claude couldn't be reached)."""
        with self.lock:
            self.used = max(0, self.used - 1)
