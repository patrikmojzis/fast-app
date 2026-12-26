import logging
import time
from types import TracebackType
from typing import Self


class Stopwatch:
    """
    A simple stopwatch utility for timing code execution.
    Can be used as a context manager with the 'with' statement.

    Example usage:
        # Basic usage
        sw = Stopwatch()
        # Some code to time
        sw.stop()

        # Or as a context manager
        with Stopwatch() as sw:
            # Code to time
            time.sleep(1)
    """

    def __init__(
        self, log: bool = True, *, logger: logging.Logger | None = None
    ) -> None:
        self.start_time = time.time()
        self.end_time: float | None = None
        self.log = log
        self.logger = logger

    def stop(self) -> float:
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        print(f"Time taken: {elapsed:.2f}s")

        if self.log:
            target = self.logger if self.logger is not None else logging
            target.info(f"Time taken: {elapsed:.2f}s")

        return elapsed

    def __enter__(self) -> Self:
        # Reset timer when entering context
        self.start_time = time.time()
        self.end_time = None
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        # Call stop when exiting the context
        self.stop()
