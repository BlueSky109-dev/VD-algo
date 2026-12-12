"""姓名：黃伯維, 學號：M153040028"""
import random
import tkinter as tk
from tkinter import messagebox
from canvas_drawing import SIZE

class Input:

    def create_input_controls(self):
        frame = tk.LabelFrame(self.root, text='添加點')
        frame.place(x=625, y=10, width=195, height=340)

        self.position_label = tk.Label(frame, text='滑鼠位置：(0, 0)')
        self.position_label.place(x=15, y=15)

        tk.Label(frame, text='X').place(x=18, y=65)
        self.x_entry = tk.Entry(frame)
        self.x_entry.place(x=50, y=62, width=120, height=26)

        tk.Label(frame, text='Y').place(x=18, y=111)
        self.y_entry = tk.Entry(frame)
        self.y_entry.place(x=50, y=108, width=120, height=26)

        tk.Button(frame, text='添加點', command=self.add_point_from_input).place(
            x=18, y=150, width=160, height=32)

        tk.Frame(frame, bg='#cccccc', height=2).place(x=18, y=205, width=160)

        tk.Label(frame, text='隨機點數').place(x=18, y=234)
        self.count_entry = tk.Entry(frame)
        self.count_entry.place(x=85, y=231, width=85, height=26)
        tk.Button(frame, text='隨機產生', command=self.generate_random_points).place(
            x=18, y=272, width=160, height=32)

    def add_point(self, x, y):
        if not (0 <= x <= SIZE and 0 <= y <= SIZE):
            messagebox.showerror('座標錯誤', 'X、Y 必須介於 0～600')
            return
        # if (x, y) in self.points:
        #     return

        self.reset_steps()  # 輸入點改變，重置逐步執行
        self.canvas.delete('edge')
        self.edges.clear()
        self.datasets.clear()
        self.dataset_index = -1
        self.reached_zero = False
        self.points.append((x, y))
        self.draw_point(x, y)
        self.update_info()

    def click_point(self, event):
        self.add_point(event.x, event.y)

    def update_mouse_position(self, event):
        self.position_label.config(text=f'滑鼠位置：({event.x}, {event.y})')

    def add_point_from_input(self):
        try:
            x, y = int(self.x_entry.get()), int(self.y_entry.get())
        except ValueError:
            messagebox.showerror('輸入錯誤', 'X、Y 必須是整數')
            return
        self.add_point(x, y)

    def generate_random_points(self):
        try:
            count = int(self.count_entry.get())
        except ValueError:
            messagebox.showerror('輸入錯誤', '數量必須是 1～999 的整數')
            return
        if not 1 <= count <= 999:
            messagebox.showerror('輸入錯誤', '數量必須是 1～999 的整數')
            return

        self.clear_canvas()
        for value in random.sample(range((SIZE + 1) ** 2), count):
            x, y = value % (SIZE + 1), value // (SIZE + 1)
            self.points.append((x, y))
            self.draw_point(x, y)
        self.update_info()