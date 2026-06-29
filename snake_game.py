import json
import random
from pathlib import Path
import tkinter as tk

try:
    import winsound
except ImportError:
    winsound = None


CELL_SIZE = 20
GRID_WIDTH = 30
GRID_HEIGHT = 20
UPDATE_DELAY_MS = 120
WINDOW_PADDING = 14
HIGH_SCORE_FILE = Path(__file__).with_name("high_score.json")

STATUS_MENU = "menu"
STATUS_RUNNING = "running"
STATUS_PAUSED = "paused"
STATUS_GAME_OVER = "game_over"


class SnakeGame:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("贪吃蛇")
        self.root.resizable(False, False)
        self.root.configure(bg="#101820")

        self.job_id: str | None = None
        self.direction = (1, 0)
        self.next_direction = self.direction
        self.status = STATUS_MENU
        self.score = 0
        self.high_score = self.load_high_score()
        self.snake: list[tuple[int, int]] = []
        self.food = (0, 0)

        self.score_var = tk.StringVar()
        self.high_score_var = tk.StringVar()
        self.status_var = tk.StringVar()

        self.build_layout()
        self.bind_keys()
        self.reset_board()
        self.set_status(STATUS_MENU)
        self.draw()

    def build_layout(self) -> None:
        header = tk.Frame(self.root, bg="#101820", padx=WINDOW_PADDING, pady=10)
        header.pack(fill="x")

        label_font = ("Microsoft YaHei UI", 11, "bold")
        value_font = ("Microsoft YaHei UI", 11)

        score_frame = tk.Frame(header, bg="#17212b", padx=12, pady=8)
        score_frame.pack(side="left", padx=(0, 10))
        tk.Label(score_frame, text="当前分数", fg="#8ecae6", bg="#17212b", font=label_font).pack(anchor="w")
        tk.Label(score_frame, textvariable=self.score_var, fg="#f1faee", bg="#17212b", font=value_font).pack(anchor="w")

        high_score_frame = tk.Frame(header, bg="#17212b", padx=12, pady=8)
        high_score_frame.pack(side="left", padx=(0, 10))
        tk.Label(high_score_frame, text="最高分", fg="#ffd166", bg="#17212b", font=label_font).pack(anchor="w")
        tk.Label(high_score_frame, textvariable=self.high_score_var, fg="#f1faee", bg="#17212b", font=value_font).pack(anchor="w")

        status_frame = tk.Frame(header, bg="#17212b", padx=12, pady=8)
        status_frame.pack(side="right")
        tk.Label(status_frame, text="游戏状态", fg="#ffafcc", bg="#17212b", font=label_font).pack(anchor="e")
        tk.Label(status_frame, textvariable=self.status_var, fg="#f1faee", bg="#17212b", font=value_font).pack(anchor="e")

        self.canvas = tk.Canvas(
            self.root,
            width=GRID_WIDTH * CELL_SIZE,
            height=GRID_HEIGHT * CELL_SIZE,
            bg="#0b1320",
            highlightthickness=0,
        )
        self.canvas.pack(padx=WINDOW_PADDING, pady=(0, WINDOW_PADDING))

    def bind_keys(self) -> None:
        self.root.bind("<KeyPress-Up>", lambda _: self.change_direction((0, -1)))
        self.root.bind("<KeyPress-Down>", lambda _: self.change_direction((0, 1)))
        self.root.bind("<KeyPress-Left>", lambda _: self.change_direction((-1, 0)))
        self.root.bind("<KeyPress-Right>", lambda _: self.change_direction((1, 0)))
        self.root.bind("<space>", lambda _: self.handle_space())
        self.root.bind("<KeyPress-p>", lambda _: self.toggle_pause())
        self.root.bind("<KeyPress-P>", lambda _: self.toggle_pause())
        self.root.bind("<Escape>", lambda _: self.toggle_pause())

    def reset_board(self) -> None:
        center_x = GRID_WIDTH // 2
        center_y = GRID_HEIGHT // 2
        self.snake = [
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
        ]
        self.direction = (1, 0)
        self.next_direction = self.direction
        self.score = 0
        self.food = self.spawn_food()
        self.update_scoreboard()

    def handle_space(self) -> None:
        if self.status == STATUS_RUNNING:
            return

        if self.status == STATUS_GAME_OVER:
            self.cancel_scheduled_tick()
            self.reset_board()

        self.start_game()

    def start_game(self) -> None:
        self.set_status(STATUS_RUNNING)
        self.play_sound("start")
        self.schedule_tick()
        self.draw()

    def toggle_pause(self) -> None:
        if self.status == STATUS_RUNNING:
            self.cancel_scheduled_tick()
            self.set_status(STATUS_PAUSED)
            self.play_sound("pause")
            self.draw()
        elif self.status == STATUS_PAUSED:
            self.set_status(STATUS_RUNNING)
            self.play_sound("pause")
            self.schedule_tick()
            self.draw()

    def change_direction(self, new_direction: tuple[int, int]) -> None:
        if self.status == STATUS_GAME_OVER:
            return

        opposite = (-self.direction[0], -self.direction[1])
        if new_direction != opposite:
            self.next_direction = new_direction
            if self.status == STATUS_MENU:
                self.status_var.set("已选择方向，按空格开始")

    def schedule_tick(self) -> None:
        self.cancel_scheduled_tick()
        self.job_id = self.root.after(UPDATE_DELAY_MS, self.tick)

    def cancel_scheduled_tick(self) -> None:
        if self.job_id is not None:
            self.root.after_cancel(self.job_id)
            self.job_id = None

    def tick(self) -> None:
        if self.status != STATUS_RUNNING:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        hit_wall = not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT)
        hit_self = new_head in self.snake[:-1]
        if hit_wall or hit_self:
            self.game_over()
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.play_sound("eat")
            self.update_high_score_if_needed()
            self.food = self.spawn_food()
        else:
            self.snake.pop()

        self.update_scoreboard()
        self.draw()
        self.schedule_tick()

    def game_over(self) -> None:
        self.cancel_scheduled_tick()
        self.update_high_score_if_needed(save=True)
        self.set_status(STATUS_GAME_OVER)
        self.play_sound("game_over")
        self.draw()

    def spawn_food(self) -> tuple[int, int]:
        empty_cells = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if (x, y) not in self.snake
        ]
        return random.choice(empty_cells)

    def load_high_score(self) -> int:
        try:
            data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
            value = int(data.get("high_score", 0))
            return max(value, 0)
        except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError, TypeError):
            return 0

    def save_high_score(self) -> None:
        payload = {"high_score": self.high_score}
        try:
            HIGH_SCORE_FILE.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def update_high_score_if_needed(self, save: bool = False) -> None:
        if self.score > self.high_score:
            self.high_score = self.score
            save = True
        self.update_scoreboard()
        if save:
            self.save_high_score()

    def update_scoreboard(self) -> None:
        self.score_var.set(str(self.score))
        self.high_score_var.set(str(self.high_score))

    def set_status(self, status: str) -> None:
        self.status = status
        status_text = {
            STATUS_MENU: "等待开始",
            STATUS_RUNNING: "游戏进行中",
            STATUS_PAUSED: "已暂停",
            STATUS_GAME_OVER: "游戏结束",
        }
        self.status_var.set(status_text[status])

    def draw(self) -> None:
        self.canvas.delete("all")
        self.draw_background()
        self.draw_food()
        self.draw_snake()

        if self.status == STATUS_MENU:
            self.draw_overlay(
                title="贪吃蛇",
                subtitle="方向键控制移动",
                hint="按空格开始游戏\n按 P 或 Esc 暂停",
            )
        elif self.status == STATUS_PAUSED:
            self.draw_overlay(
                title="已暂停",
                subtitle=f"当前分数 {self.score}",
                hint="按 P 或 Esc 继续",
            )
        elif self.status == STATUS_GAME_OVER:
            self.draw_overlay(
                title="游戏结束",
                subtitle=f"本局得分 {self.score}",
                hint="按空格重新开始",
            )

    def draw_background(self) -> None:
        self.canvas.create_rectangle(
            0,
            0,
            GRID_WIDTH * CELL_SIZE,
            GRID_HEIGHT * CELL_SIZE,
            fill="#0b1320",
            outline="",
        )
        for x in range(0, GRID_WIDTH * CELL_SIZE, CELL_SIZE):
            self.canvas.create_line(x, 0, x, GRID_HEIGHT * CELL_SIZE, fill="#152238")
        for y in range(0, GRID_HEIGHT * CELL_SIZE, CELL_SIZE):
            self.canvas.create_line(0, y, GRID_WIDTH * CELL_SIZE, y, fill="#152238")

    def draw_food(self) -> None:
        x1, y1, x2, y2 = self.cell_bounds(self.food)
        self.canvas.create_oval(x1 + 3, y1 + 3, x2 - 3, y2 - 3, fill="#ff6b6b", outline="")
        self.canvas.create_oval(x1 + 7, y1 + 6, x1 + 10, y1 + 9, fill="#ffd6d6", outline="")

    def draw_snake(self) -> None:
        for index, segment in enumerate(self.snake):
            x1, y1, x2, y2 = self.cell_bounds(segment)
            if index == 0:
                self.canvas.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill="#80ed99", outline="")
                self.canvas.create_rectangle(x1 + 4, y1 + 4, x2 - 4, y2 - 4, fill="#57cc99", outline="")
                self.draw_eyes(x1, y1)
            else:
                self.canvas.create_rectangle(x1 + 2, y1 + 2, x2 - 2, y2 - 2, fill="#2d6a4f", outline="")

    def draw_eyes(self, x1: int, y1: int) -> None:
        dx, dy = self.direction
        if dx > 0:
            eye_positions = [(x1 + 13, y1 + 6), (x1 + 13, y1 + 14)]
        elif dx < 0:
            eye_positions = [(x1 + 7, y1 + 6), (x1 + 7, y1 + 14)]
        elif dy < 0:
            eye_positions = [(x1 + 6, y1 + 7), (x1 + 14, y1 + 7)]
        else:
            eye_positions = [(x1 + 6, y1 + 13), (x1 + 14, y1 + 13)]

        for ex, ey in eye_positions:
            self.canvas.create_oval(ex - 2, ey - 2, ex + 2, ey + 2, fill="#081c15", outline="")

    def draw_overlay(self, title: str, subtitle: str, hint: str) -> None:
        width = GRID_WIDTH * CELL_SIZE
        height = GRID_HEIGHT * CELL_SIZE
        self.canvas.create_rectangle(0, 0, width, height, fill="#05070d", outline="", stipple="gray50")
        self.canvas.create_rectangle(110, 110, width - 110, height - 110, fill="#14213d", outline="#8ecae6", width=2)
        self.canvas.create_text(
            width / 2,
            165,
            text=title,
            fill="#f1faee",
            font=("Microsoft YaHei UI", 24, "bold"),
        )
        self.canvas.create_text(
            width / 2,
            210,
            text=subtitle,
            fill="#8ecae6",
            font=("Microsoft YaHei UI", 13),
        )
        self.canvas.create_text(
            width / 2,
            275,
            text=hint,
            fill="#ffd166",
            font=("Microsoft YaHei UI", 14),
            justify="center",
        )

    def play_sound(self, event_name: str) -> None:
        if winsound is None:
            return

        sound_map = {
            "start": (880, 70),
            "pause": (660, 60),
            "eat": (1040, 80),
            "game_over": (320, 260),
        }
        try:
            frequency, duration = sound_map[event_name]
            winsound.Beep(frequency, duration)
        except (RuntimeError, ValueError):
            pass

    @staticmethod
    def cell_bounds(cell: tuple[int, int]) -> tuple[int, int, int, int]:
        x, y = cell
        return x * CELL_SIZE, y * CELL_SIZE, (x + 1) * CELL_SIZE, (y + 1) * CELL_SIZE


def main() -> None:
    root = tk.Tk()
    SnakeGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
