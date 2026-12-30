# Records where frame time goes, over a fixed number of frames

import cProfile
import io
import pstats
import time

class FrameProfiler:
    def __init__(self, frames: int, path: str = "profile_report.txt") -> None:
        self._frames: int = frames
        self._path: str = path
        self._profile: cProfile.Profile | None = None  # None = not recording
        self._times: list[float] = []   # milliseconds of work per frame
        self._started: float | None = None

    def start(self) -> None:
        self._profile = cProfile.Profile()
        self._times = []
        self._started = None

    def begin_frame(self) -> None:
        if self._profile:
            self._started = time.perf_counter()
            self._profile.enable()

    def end_frame(self, screen_size: tuple[int, int]) -> str | None:
        # Returns a message when the report has just been written
        # (_started is None if P was pressed partway through this frame)
        if not self._profile or self._started is None:
            return None
        self._profile.disable()
        self._times.append((time.perf_counter() - self._started) * 1000)
        self._started = None
        if len(self._times) < self._frames:
            return None
        self._write(screen_size)
        self._profile = None
        return f"Profile saved to {self._path}"

    def _write(self, screen_size: tuple[int, int]) -> None:
        output = io.StringIO()
        slow = sum(t > 1000 / 60 for t in self._times)
        output.write(f"\n===== {time.strftime('%H:%M:%S')}  window {screen_size[0]}x{screen_size[1]} =====\n")
        output.write(f"average {sum(self._times) / len(self._times):.1f} ms, worst {max(self._times):.1f} ms, "
                     f"{slow}/{len(self._times)} frames over 16.7 ms\n")
        stats = pstats.Stats(self._profile, stream=output).strip_dirs()
        stats.sort_stats("tottime").print_stats(20)     # slowest functions themselves
        stats.sort_stats("cumulative").print_stats(25)  # slowest including what they call
        with open(self._path, "a") as file:  # appends, so several runs can be compared
            file.write(output.getvalue())