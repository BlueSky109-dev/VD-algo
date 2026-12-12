"""姓名：黃伯維, 學號：M153040028"""
import tkinter as tk
from tkinter import filedialog, messagebox

def read_input_datasets(path):
    datasets = []
    with open(path, 'r', encoding='utf-8-sig') as file:
        lines = (line.split('#', 1)[0].strip() for line in file)
        lines = iter(line for line in lines if line)
        while True:
            count_line = next(lines, None)
            if count_line is None:
                return datasets, False
            count = int(count_line)
            if count == 0:
                return datasets, True
            if count < 0:
                raise ValueError('點數不能為負數')

            group = []
            for _ in range(count):
                line = next(lines, None)
                if line is None:
                    raise ValueError('檔案中的點數與座標資料不符')
                x, y = map(int, line.split())
                group.append((x, y))  # 保留測試檔中的重複點
            datasets.append(group)

def read_output_data(path):
    points, edges = [], []
    with open(path, 'r', encoding='utf-8-sig') as file:
        for raw in file:
            line = raw.split('#', 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if parts[0] == 'P' and len(parts) == 3:
                points.append(tuple(map(int, parts[1:])))
            elif parts[0] == 'E' and len(parts) == 5:
                edges.append(tuple(map(int, parts[1:])))
            else:
                raise ValueError(f'檔案格式錯誤：{line}')
    return points, edges

def output_edge(edge):
    x1, y1, x2, y2 = map(int, edge)
    if (x1, y1) > (x2, y2):
        x1, y1, x2, y2 = x2, y2, x1, y1
    return x1, y1, x2, y2

def write_output_data(path, points, edges):
    with open(path, 'w', encoding='utf-8') as file:
        for x, y in sorted(points):
            file.write(f'P {x} {y}\n')
        for edge in sorted(output_edge(edge) for edge in edges):
            file.write('E ' + ' '.join(map(str, edge)) + '\n')

class File:

    def create_file_controls(self):
        frame = tk.LabelFrame(self.root, text='檔案')
        frame.place(x=830, y=185, width=200, height=165)
        buttons = [
            ('讀取輸入檔', self.open_input_file),
            ('讀取輸出檔', self.open_output_file),
            ('輸出文字檔', self.save_output_file),
        ]
        for i, (text, command) in enumerate(buttons):
            tk.Button(frame, text=text, command=command).place(
                x=20, y=18 + i * 42, width=160, height=30
            )

    def open_input_file(self):
        path = filedialog.askopenfilename(
            filetypes=[('文字檔', '*.txt *.in'), ('所有檔案', '*.*')]
        )
        if not path:
            return
        try:
            groups, stopped = read_input_datasets(path)
        except (OSError, UnicodeError, ValueError) as exc:
            messagebox.showerror('讀取失敗', str(exc))
            return

        self.reset_steps()  
        self.canvas.delete('all')
        self.datasets = groups
        self.reached_zero = stopped
        self.dataset_index = -1
        self.points = []
        self.edges = []
        if groups:
            self.dataset_index = 0
            self.show_dataset(0)
            messagebox.showinfo('讀取完成', f'共讀取 {len(groups)} 組測試資料')
        else:
            self.update_info()
            messagebox.showinfo(
                '測試結束',
                '讀入點數為零，檔案測試停止' if stopped else '沒有可讀取的資料'
            )

    def next_dataset(self):
        if not self.datasets:
            messagebox.showinfo('info', '請先讀取輸入檔')
            return
        if self.dataset_index + 1 >= len(self.datasets):
            if self.reached_zero:
                messagebox.showinfo('測試結束', '測試結束')
            else:
                messagebox.showinfo('info', '已經是最後一組資料')
            return
        self.dataset_index += 1
        self.show_dataset(self.dataset_index)

    def open_output_file(self):
        path = filedialog.askopenfilename(
            filetypes=[('文字檔', '*.txt'), ('所有檔案', '*.*')]
        )
        if not path:
            return
        try:
            points, edges = read_output_data(path)
        except (OSError, UnicodeError, ValueError) as exc:
            messagebox.showerror('讀取失敗', str(exc))
            return

        self.reset_steps()  
        self.canvas.delete('all')
        self.points, self.edges = points, edges
        self.datasets.clear()
        self.dataset_index = -1
        self.reached_zero = False
        for x, y in points:
            self.draw_point(x, y)
        for edge in edges:
            self.draw_edge(edge)
        self.update_info()

    def save_output_file(self):
        path = filedialog.asksaveasfilename(
            defaultextension='.txt', filetypes=[('文字檔', '*.txt')]
        )
        if not path:
            return
        try:
            write_output_data(path, self.points, self.edges)
            messagebox.showinfo('輸出完成', '已輸出文字檔')
        except OSError as exc:
            messagebox.showerror('輸出失敗', str(exc))