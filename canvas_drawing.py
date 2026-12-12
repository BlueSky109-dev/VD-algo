"""姓名：黃伯維, 學號：M153040028"""
import tkinter as tk
from tkinter import scrolledtext
from file import output_edge

SIZE = 600
POINT_COLOR = '#222222'
EDGE_COLOR = "#5D89D0"

class Canvas:

    def create_canvas(self):
        self.canvas = tk.Canvas(
            self.root, width=SIZE, height=SIZE, bg='white',
            cursor='crosshair', highlightthickness=1,
            highlightbackground='#888888'
        )
        self.canvas.place(x=10, y=10)
        self.canvas.bind('<Button-1>', self.click_point)
        self.canvas.bind('<Motion>', self.update_mouse_position)

    def create_info_controls(self):
        coord_frame = tk.LabelFrame(self.root, text='輸入資料')
        coord_frame.place(x=625, y=365, width=195, height=245)
        self.info = scrolledtext.ScrolledText(
            coord_frame, wrap='none', font=('Consolas', 10),
            state='disabled'
        )
        self.info.place(x=5, y=5, width=180, height=210)

        pe_frame = tk.LabelFrame(self.root, text='輸出文字')
        pe_frame.place(x=830, y=365, width=200, height=245)
        self.pe_info = scrolledtext.ScrolledText(
            pe_frame, wrap='none', font=('Consolas', 10),
            state='disabled'
        )
        self.pe_info.place(x=5, y=5, width=185, height=210)

        self.status = tk.Label(self.root, anchor='w')
        self.status.place(x=10, y=620, width=1010, height=28)

    def update_info(self):
        coords = '\n'.join(
            f'{index}. ({x}, {y})'
            for index, (x, y) in enumerate(self.points, start=1)
        )
        coord_text = coords

        output_lines = [f'P {x} {y}' for x, y in sorted(self.points)]
        for edge in sorted(output_edge(edge) for edge in self.edges):
            output_lines.append('E ' + ' '.join(map(str, edge)))
        pe_text = '\n'.join(output_lines)

        for widget, content in ((self.info, coord_text), (self.pe_info, pe_text)):
            widget.config(state='normal')
            widget.delete('1.0', tk.END)
            widget.insert('1.0', content)
            widget.config(state='disabled')
            widget.yview_moveto(0)

        self.status.config(
            text=f'輸入點數：{len(self.points)}    Voronoi 邊數：{len(self.edges)}'
        )

    def draw_point(self, x, y):
        r = 3
        self.canvas.create_oval(
            x-r, y-r, x+r, y+r,
            fill=POINT_COLOR, outline='', tags='point'
        )

    def draw_edge(self, edge):
        self.canvas.create_line(
            *map(float, edge), fill=EDGE_COLOR, width=2, tags='edge'
        )

    # 繪製 Run 的完整 Voronoi Diagram
    def draw_diagram(self, edges):
        # 清除舊邊，再繪製新的線段
        self.canvas.delete('edge')
        for edge in edges:
            self.draw_edge(edge)

    def draw_divide(self, groups, show_line):
        # 左右點集以不同顏色標示，Divide 時加上虛線
        left, right = groups
        if show_line:
            if left[0][0] == right[-1][0]:
                # 所有點的 X 相同時，以 Y 座標分割
                y = (left[-1][1] + right[0][1]) / 2
                self.canvas.create_line(0, y, SIZE, y, fill='#777777',
                                        dash=(6, 4), tags=('edge', 'step_split'))
            else:
                x = (left[-1][0] + right[0][0]) / 2
                self.canvas.create_line(x, 0, x, SIZE, fill='#777777',
                                        dash=(6, 4), tags=('edge', 'step_split'))
        for points, color in ((left, '#2471A3'), (right, '#8E44AD')):
            for x, y in points:
                self.canvas.create_oval(x-5, y-5, x+5, y+5, outline=color,
                                        width=2, tags=('edge', 'step_group'))

    def draw_hyperplane_step(self, hp_data):
        # 逐段繪製分界線及轉折點，座標由 algorithm.py 提供
        for i, (segment, vertex) in enumerate(hp_data):
            if segment is not None:
                # 最後新增的分界線加粗顯示
                width = 2
                if i == len(hp_data)-1:
                    width = 3
                self.canvas.create_line(*segment, fill='#C0392B', width=width,
                                        tags=('edge', 'step_hp'))
            if vertex is not None:
                x, y = vertex
                self.canvas.create_oval(x-3, y-3, x+3, y+3, fill='#C0392B',
                                        outline='', tags=('edge', 'step_vertex'))

    def draw_hull(self, hull):
        # 繪製凸包，三點以上時封閉多邊形
        if len(hull) < 2:
            return
        coords = []
        for x, y in hull:
            coords.extend((x, y))
        if len(hull) > 2:
            coords.extend(hull[0])
        self.canvas.create_line(*coords, fill='#229954', dash=(4, 3), tags='edge')

    def draw_tangents(self, tangents):
        # 繪製上下公切線
        for p, q in tangents:
            self.canvas.create_line(*p, *q, fill='#E67E22', width=2, tags='edge')

    def draw_child_diagrams(self, diagrams):
        # 合併前用不同顏色繪製左右 Voronoi 子圖
        for diagram, color in zip(diagrams, ('#2471A3', '#8E44AD')):
            for edge in diagram:
                self.canvas.create_line(*edge, fill=color, width=2, tags='edge')

    def draw_step(self, stage, edges, hulls, tangents, hp_data, groups, diagrams):
        # 依目前步驟繪製畫面，輔助線不加入 P/E 輸出
        self.canvas.delete('edge')
        if diagrams is not None:
            self.draw_child_diagrams(diagrams)
        else:
            for edge in edges:
                self.draw_edge(edge)
        if groups:
            self.draw_divide(groups, stage == 'Divide')
        for hull in hulls:
            self.draw_hull(hull)
        self.draw_tangents(tangents)
        self.draw_hyperplane_step(hp_data)

    def clear_canvas(self):
        #清空畫布
        self.reset_steps()  
        self.canvas.delete('all')
        self.points.clear()
        self.edges.clear()
        self.datasets.clear()
        self.dataset_index = -1
        self.reached_zero = False
        self.update_info()

    def show_dataset(self, index):
        #切換時，顯示下組資料
        self.reset_steps()  
        self.canvas.delete('all')
        self.points = self.datasets[index].copy()
        self.edges.clear()
        for x, y in self.points:
            self.draw_point(x, y)
        self.update_info()