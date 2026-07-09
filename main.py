"""
贪吃蛇小游戏 · Flet 0.85.3 声明式实现

运行：python main.py
操作：方向键 / WASD 移动 · 空格暂停 · Enter 开始/重玩
"""
import asyncio
import random
from dataclasses import dataclass, field
from typing import List, Tuple

import flet as ft
import flet.canvas as fc

# ========================= 游戏常量 =========================
GRID_W = 24                  # 横向格子数
GRID_H = 24                  # 纵向格子数
CELL = 24                    # 每格像素大小
BOARD_W = GRID_W * CELL      # 棋盘宽度
BOARD_H = GRID_H * CELL      # 棋盘高度
TICK = 0.11                  # 蛇移动间隔（秒），越小越快

# 配色主题（深色 + 青绿霓虹）
C_BG = "#0b1220"             # 应用底色
C_BOARD = "#0f172a"          # 面板背景
C_BOARD_BG = "#0a1322"       # 棋盘底色
C_GRID = "#15233a"           # 网格线
C_BORDER = "#1e293b"         # 边框
C_HEAD = "#34d399"           # 蛇头
C_BODY = "#10b981"           # 蛇身
C_FOOD = "#f43f5e"           # 食物主体
C_FOOD_GLOW = "#fb7185"      # 食物光晕
C_ACCENT = "#22d3ee"         # 强调色（青色）
C_TEXT_DIM = "#94a3b8"       # 次要文字
C_TEXT = "#cbd5e1"           # 正文

DIRS = {
    "UP":    (0, -1),
    "DOWN":  (0,  1),
    "LEFT":  (-1, 0),
    "RIGHT": (1,  0),
}
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}
KEY_MAP = {
    "ArrowUp": "UP", "ArrowDown": "DOWN", "ArrowLeft": "LEFT", "ArrowRight": "RIGHT",
    "W": "UP", "A": "LEFT", "S": "DOWN", "D": "RIGHT",
    "w": "UP", "a": "LEFT", "s": "DOWN", "d": "RIGHT",
}


# ========================= 游戏状态（可观察数据类）=========================
# @ft.observable 装饰的 dataclass：属性被修改时自动通知组件重绘，
# 无需手动调用 update()，符合 UI = f(state) 声明式范式。
@dataclass
@ft.observable
class GameState:
    snake: List[Tuple[int, int]] = field(
        default_factory=lambda: [(12, 12), (11, 12), (10, 12)]
    )
    direction: str = "RIGHT"
    food: Tuple[int, int] = (18, 12)
    score: int = 0
    best: int = 0
    status: str = "idle"          # idle | running | paused | over

    def reset(self) -> None:
        """重置/开始一局新游戏"""
        self.snake = [(12, 12), (11, 12), (10, 12)]
        self.direction = "RIGHT"
        self.food = self._spawn_food()
        self.score = 0
        self.status = "running"

    def change_direction(self, new_dir: str) -> None:
        """改变方向，禁止 180° 反向"""
        if self.status != "running":
            return
        if new_dir == OPPOSITE.get(self.direction):
            return
        self.direction = new_dir

    def toggle_pause(self) -> None:
        """切换暂停状态"""
        if self.status == "running":
            self.status = "paused"
        elif self.status == "paused":
            self.status = "running"

    def step(self) -> None:
        """推进一帧：移动蛇头并处理碰撞、进食"""
        if self.status != "running":
            return
        dx, dy = DIRS[self.direction]
        hx, hy = self.snake[0]
        new_head = (hx + dx, hy + dy)

        # 撞墙
        if not (0 <= new_head[0] < GRID_W and 0 <= new_head[1] < GRID_H):
            self._game_over()
            return
        # 撞自己
        if new_head in self.snake:
            self._game_over()
            return

        new_body = [new_head] + self.snake
        if new_head == self.food:
            self.score += 10
            self.food = self._spawn_food()
        else:
            new_body.pop()
        self.snake = new_body

    def _game_over(self) -> None:
        self.status = "over"
        self.best = max(self.best, self.score)

    def _spawn_food(self) -> Tuple[int, int]:
        """在空格中随机生成食物"""
        empty = [
            (x, y)
            for x in range(GRID_W)
            for y in range(GRID_H)
            if (x, y) not in self.snake
        ]
        return random.choice(empty) if empty else (0, 0)


# ========================= 棋盘绘制 =========================
def build_shapes(state: GameState) -> list:
    """根据游戏状态构造 Canvas 形状列表（每帧重绘）"""
    shapes: list = []

    # 棋盘底色
    shapes.append(fc.Fill(paint=ft.Paint(color=C_BOARD_BG)))

    # 网格线
    grid_paint = ft.Paint(color=C_GRID, stroke_width=1, style=ft.PaintingStyle.STROKE)
    for i in range(GRID_W + 1):
        x = i * CELL
        shapes.append(fc.Line(x1=x, y1=0, x2=x, y2=BOARD_H, paint=grid_paint))
    for j in range(GRID_H + 1):
        y = j * CELL
        shapes.append(fc.Line(x1=0, y1=y, x2=BOARD_W, y2=y, paint=grid_paint))

    # 食物：外层光晕 + 内层主体
    fx, fy = state.food
    cx = fx * CELL + CELL / 2
    cy = fy * CELL + CELL / 2
    shapes.append(fc.Circle(
        x=cx, y=cy, radius=CELL * 0.55,
        paint=ft.Paint(color=C_FOOD_GLOW),
    ))
    shapes.append(fc.Circle(
        x=cx, y=cy, radius=CELL * 0.32,
        paint=ft.Paint(color=C_FOOD),
    ))

    # 蛇身：头部高亮，尾部稍暗
    n = len(state.snake)
    for i, (sx, sy) in enumerate(state.snake):
        if i == 0:
            color = C_HEAD
        else:
            color = C_BODY
        shapes.append(fc.Rect(
            x=sx * CELL + 2, y=sy * CELL + 2,
            width=CELL - 4, height=CELL - 4,
            border_radius=5,
            paint=ft.Paint(color=color),
        ))
    return shapes


# ========================= UI 组件 =========================
@ft.component
def GameBoard(state: GameState):
    """棋盘组件：使用 Canvas 高性能绘制"""
    return ft.Container(
        width=BOARD_W,
        height=BOARD_H,
        border=ft.Border.all(2, C_ACCENT),
        border_radius=10,
        shadow=ft.BoxShadow(
            spread_radius=2,
            blur_radius=24,
            color=ft.Colors.with_opacity(0.35, C_ACCENT),
        ),
        content=fc.Canvas(
            shapes=build_shapes(state),
            width=BOARD_W,
            height=BOARD_H,
        ),
    )


@ft.component
def Overlay(state: GameState):
    """覆盖层：开始 / 暂停 / 结束"""
    if state.status == "running":
        return ft.Container(width=0, height=0)

    if state.status == "idle":
        title, subtitle, btn_text = "贪 吃 蛇", "方向键 / WASD 控制方向 · 空格暂停", "开始游戏"
    elif state.status == "paused":
        title, subtitle, btn_text = "已 暂 停", "空格继续 · Enter 重玩", "继续游戏"
    else:
        title = "游 戏 结 束"
        subtitle = f"得分 {state.score} · 长度 {len(state.snake)}"
        btn_text = "再来一局"

    def on_click(_):
        if state.status == "paused":
            state.toggle_pause()
        else:
            state.reset()

    return ft.Container(
        width=BOARD_W,
        height=BOARD_H,
        alignment=ft.Alignment.CENTER,
        bgcolor=ft.Colors.with_opacity(0.82, "#000000"),
        border_radius=10,
        content=ft.Column(
            controls=[
                ft.Text(title, size=42, weight=ft.FontWeight.BOLD, color=C_ACCENT),
                ft.Text(subtitle, size=14, color=C_TEXT),
                ft.Container(
                    margin=ft.Margin.only(top=22),
                    content=ft.FilledButton(
                        content=btn_text,
                        icon=ft.Icons.PLAY_ARROW,
                        bgcolor=C_ACCENT,
                        color="#0b1220",
                        on_click=on_click,
                    ),
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )


@ft.component
def ScorePanel(state: GameState):
    """分数面板：当前分 / 最高分 / 长度"""
    def _stat(label: str, value: str, color: str) -> ft.Column:
        return ft.Column(
            controls=[
                ft.Text(label, size=11, color=C_TEXT_DIM),
                ft.Text(value, size=26, weight=ft.FontWeight.BOLD, color=color),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )

    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        bgcolor=C_BOARD,
        border_radius=10,
        content=ft.Row(
            controls=[
                _stat("SCORE", f"{state.score}", C_ACCENT),
                ft.VerticalDivider(color=C_BORDER, width=1),
                _stat("BEST", f"{state.best}", C_FOOD),
                ft.VerticalDivider(color=C_BORDER, width=1),
                _stat("LENGTH", f"{len(state.snake)}", C_HEAD),
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
        ),
    )


def _key_hint(key: str, desc: str) -> ft.Row:
    """按键说明行（普通函数，返回 Control）"""
    return ft.Row(
        controls=[
            ft.Container(
                width=72,
                padding=ft.Padding.symmetric(horizontal=8, vertical=5),
                bgcolor=C_BOARD,
                border=ft.Border.all(1, C_BORDER),
                border_radius=5,
                content=ft.Text(key, size=11, color=C_ACCENT, text_align=ft.TextAlign.CENTER),
            ),
            ft.Text(desc, size=12, color=C_TEXT),
        ],
        spacing=10,
    )


@ft.component
def SnakeGame():
    """贪吃蛇主组件：管理游戏循环与键盘输入"""
    state, _ = ft.use_state(GameState())

    # 游戏主循环（仅在组件挂载时启动一次）
    def setup_loop():
        async def run():
            while True:
                state.step()
                await asyncio.sleep(TICK)
        task = asyncio.create_task(run())

        def cleanup():
            task.cancel()
        return cleanup

    ft.use_effect(setup_loop, [])

    # 键盘控制
    def setup_keyboard():
        page = ft.context.page

        def on_key(e: ft.KeyboardEvent):
            if e.key in KEY_MAP:
                state.change_direction(KEY_MAP[e.key])
            elif e.key == " ":
                state.toggle_pause()
            elif e.key == "Enter":
                if state.status in ("idle", "over"):
                    state.reset()

        page.on_keyboard_event = on_key

        def cleanup():
            page.on_keyboard_event = None
        return cleanup

    ft.use_effect(setup_keyboard, [])

    # 右侧棋盘 + 覆盖层堆叠
    board_stack = ft.Stack(
        controls=[
            GameBoard(state=state),
            Overlay(state=state),
        ],
        width=BOARD_W,
        height=BOARD_H,
    )

    return ft.Container(
        bgcolor=C_BG,
        expand=True,
        alignment=ft.Alignment.CENTER,
        content=ft.Row(
            controls=[
                # 左侧信息栏
                ft.Container(
                    width=240,
                    padding=20,
                    content=ft.Column(
                        controls=[
                            ft.Text("贪吃蛇", size=30, weight=ft.FontWeight.BOLD, color=C_ACCENT),
                            ft.Text("SNAKE GAME", size=11, color=C_TEXT_DIM),
                            ft.Divider(color=C_BORDER),
                            ScorePanel(state=state),
                            ft.Container(
                                padding=ft.Padding.only(top=18),
                                content=ft.Column(
                                    controls=[
                                        ft.Text("操作说明", size=12, color=C_TEXT_DIM, weight=ft.FontWeight.W_500),
                                        _key_hint("↑ ↓ ← →", "移动方向"),
                                        _key_hint("W A S D", "移动方向"),
                                        _key_hint("Space", "暂停 / 继续"),
                                        _key_hint("Enter", "开始 / 重玩"),
                                    ],
                                    spacing=10,
                                ),
                            ),
                        ],
                        spacing=14,
                    ),
                ),
                # 右侧棋盘
                board_stack,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=30,
        ),
    )


# ========================= 应用入口 =========================
async def main(page: ft.Page):
    page.title = "贪吃蛇 · Flet"
    page.window.width = 940
    page.window.height = 680
    page.window.min_width = 940
    page.window.min_height = 680
    page.bgcolor = C_BG
    page.padding = 0
    await page.window.center()
    page.render(SnakeGame)


if __name__ == "__main__":
    ft.run(main)
