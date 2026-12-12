# $LAN=PYTHON$
# 學號：M153040028
# 中文姓名：黃伯維  
# 英文姓名：Huang, Bo Wei
# 程式語言：Python
# 開發環境：Windows、Visual Studio Code
# Python 版本：3.14.10


# ==================== main.py ====================

"""姓名：黃伯維, 學號：M153040028"""
import tkinter as tk
from input_processing import Input
from file import File
from canvas_drawing import Canvas
from algorithm import Algorithm

class Voronoi(Input, File, Canvas, Algorithm):

    def __init__(self, root):
        self.root = root
        self.root.title('Voronoi Diagram')
        self.root.geometry('1050x660')
        self.root.resizable(False, False)

        self.points = []           
        self.edges = []             
        self.datasets = []          
        self.dataset_index = -1     
        self.reached_zero = False   

        self.create_canvas()
        self.create_input_controls()
        self.create_run_controls()
        self.create_file_controls()
        self.create_info_controls()
        self.update_info()

def main():
    root = tk.Tk()
    Voronoi(root)
    root.mainloop()

if __name__ == '__main__':
    main()


# ==================== algorithm.py ====================

"""姓名：黃伯維, 學號：M153040028"""
import tkinter as tk
from fractions import Fraction
from math import gcd  
from tkinter import messagebox
from canvas_drawing import SIZE

def circumcenter(a, b, c):
    #利用克拉瑪公式計算外心
    x1, y1 = a
    x2, y2 = b
    x3, y3 = c
    A, B = 2 * (x2 - x1), 2 * (y2 - y1)
    C, D = 2 * (x3 - x1), 2 * (y3 - y1)
    E = x2*x2 + y2*y2 - x1*x1 - y1*y1
    F = x3*x3 + y3*y3 - x1*x1 - y1*y1
    det = A * D - B * C
    if det == 0:
        return None
    return Fraction(E * D - B * F, det), Fraction(A * F - E * C, det)

#Andrew's Monotone Chain 與上下公切線

def cross(o, a, b):
    #計算 OA 和 OB 的叉積
    return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])

def convex_hull(pt):
    #Andrew's Monotone Chain，移除重複點及共線的中間點
    pt = sorted(set(pt))
    if len(pt) <= 1:
        return pt

    stk = []
    for p in pt:
        while len(stk) >= 2 and cross(stk[-2], stk[-1], p) <= 0:
            stk.pop()
        stk.append(p)

    t = len(stk) + 1
    for i in range(len(pt)-2, -1, -1):
        p = pt[i]
        while len(stk) >= t and cross(stk[-2], stk[-1], p) <= 0:
            stk.pop()
        stk.append(p)

    stk.pop()
    return stk

#尋找上下公切線
def common_tangents(left_hull, right_hull):
    upper = lower = None
    upper_dist = lower_dist = None
    hull = left_hull + right_hull
    for p in left_hull:
        for q in right_hull:
            values = [cross(p, q, r) for r in hull]
            dist = (p[0]-q[0])**2 + (p[1]-q[1])**2
            if min(values) >= 0 and (upper_dist is None or dist < upper_dist):
                upper, upper_dist = (p, q), dist
            if max(values) <= 0 and (lower_dist is None or dist < lower_dist):
                lower, lower_dist = (p, q), dist
    return upper, lower

#由中垂線參數求座標
def parameter_point(p, q, t):
    # 依中垂線參數 t 求座標
    return (Fraction(p[0]+q[0], 2) + t*(p[1]-q[1]),
            Fraction(p[1]+q[1], 2) + t*(q[0]-p[0]))

#由中垂線上的座標反求參數 t
def point_parameter(p, q, point):   
    dx, dy = p[1]-q[1], q[0]-p[0]
    if dx != 0:
        return (point[0] - Fraction(p[0]+q[0], 2)) / dx
    return (point[1] - Fraction(p[1]+q[1], 2)) / dy

#利用等距條件裁切邊，留下比其他生成點更近的部分
def restrict_edge(edge, points):
    
    p, q, low, high = edge
    dx, dy = p[1]-q[1], q[0]-p[0]
    for r in points:
        if r == p or r == q:
            continue
        a = 2*((r[0]-p[0])*dx + (r[1]-p[1])*dy)
        b = (r[0]-p[0])*(r[0]-q[0]) + (r[1]-p[1])*(r[1]-q[1])
        if a > 0:
            if high is None or b * high.denominator < a * high.numerator:
                high = Fraction(b, a)
        elif a < 0:
            if low is None or b * low.denominator < a * low.numerator:
                low = Fraction(b, a)
        elif b < 0:
            return None
        if low is not None and high is not None and low >= high:
            return None
    return p, q, low, high

#直接計算一至三個不同點的 Voronoi 邊
def base_edges(pts):
    if len(pts) <= 1:
        return []
    if len(pts) == 2:
        return [(pts[0], pts[1], None, None)]

    a, b, c = pts
    center = circumcenter(a, b, c)
    if center is None:
        return [(a, b, None, None), (b, c, None, None)]

    edges = []
    for p, q, other in ((a, b, c), (a, c, b), (b, c, a)):
        dx, dy = p[1]-q[1], q[0]-p[0]
        mx = Fraction(p[0]+q[0], 2)
        my = Fraction(p[1]+q[1], 2)
        t = point_parameter(p, q, center)
        # 內積大於零時，保留反方向的射線
        if dx*(other[0]-mx) + dy*(other[1]-my) > 0:
            edges.append((p, q, None, t))
        else:
            edges.append((p, q, t, None))
    return edges

#計算掃描方向參數
def sweep_value(point, k):
    return k*point[1] - point[0]

#建立每個 Voronoi cell 的兩側邊界鏈及頂點鄰接表
def build_cell_chains(edges, k):  
    chains = {}
    vertices = {}
    for p, q, low, high in edges:
        #None 代表邊沒有有限端點
        start = end = None
        lo = hi = None
        if low is not None:
            start = parameter_point(p, q, low)
            lo = sweep_value(start, k)
        if high is not None:
            end = parameter_point(p, q, high)
            hi = sweep_value(end, k)

        for site, side, neighbor in ((p, 1, q), (q, -1, p)):
            key = (site, side)
            if key not in chains:
                chains[key] = []
            chains[key].append((lo, hi, neighbor))

        #記錄同一個 Voronoi 頂點上的相鄰生成點
        for vertex in (start, end):
            if vertex is None:
                continue
            for site, neighbor in ((p, q), (q, p)):
                key = (site, vertex)
                if key not in vertices:
                    vertices[key] = []
                vertices[key].append(neighbor)

    #利用相接的端點串接邊界，不重新排序
    for key, items in chains.items():
        #以起點查找下一條邊，避免反覆掃描或排序
        by_start = {}
        for item in items:
            by_start[item[0]] = item
        if None in by_start:
            first = None
        else:
            first = min(by_start)
        chain = []
        item = by_start[first]
        while True:
            chain.append(item)
            end = item[1]
            if end is None or end not in by_start:
                break
            item = by_start[end]
        if len(chain) != len(items):
            raise RuntimeError('Voronoi cell 邊界未能正確串接')
        chains[key] = chain
    return chains, vertices

#尋找當前有效的鄰接邊界
def active_boundary(chains, positions, key, u):
    chain = chains.get(key, ())
    i = positions.get(key, 0)
    while i < len(chain):
        lo, hi, neighbor = chain[i]
        if u is not None and hi is not None and hi <= u:
            i += 1
        else:
            break
    positions[key] = i
    if i == len(chain):
        return None, None
    lo, hi, neighbor = chain[i]
    if lo is not None and (u is None or lo > u):
        return None, lo
    return neighbor, hi

#決定下一組左右生成點
def outgoing_pair(left_tied, right_tied, vertex, k, incoming):
    from functools import cmp_to_key

    def compare(a, b):
        ax, ay = a[0]-vertex[0], a[1]-vertex[1]
        bx, by = b[0]-vertex[0], b[1]-vertex[1]
        aw, au = k*ax+ay, k*ay-ax
        bw, bu = k*bx+by, k*by-bx

        ah = bh = 1
        if au > 0 or (au == 0 and aw >= 0):
            ah = 0
        if bu > 0 or (bu == 0 and bw >= 0):
            bh = 0
        if ah != bh:
            return ah-bh

        turn = ax*by-ay*bx
        if turn > 0:
            return -1
        if turn < 0:
            return 1
        return 0

    #找左側生成點的角度範圍，再找右側相鄰的生成點
    key = cmp_to_key(compare)
    first = min(left_tied, key=key)
    last = max(left_tied, key=key)
    before = []
    after = []
    for r in right_tied:
        if compare(r, first) < 0:
            before.append(r)
        if compare(r, last) > 0:
            after.append(r)

    #若沒有相鄰點，從圓周的另一端繼續尋找
    if not before:
        before = right_tied
    if not after:
        after = right_tied
    previous = max(before, key=key)
    following = min(after, key=key)
    tied = left_tied + right_tied
    for a, b in ((first, previous), (last, following)):
        if (a, b) == incoming:
            continue
        #所有等距點都在候選線的同一側，才是有效的下一組
        if all(cross(a, b, r) <= 0 for r in tied):
            return a, b
    raise RuntimeError('找不到下一段分界線')

#追蹤分界線及轉折點
def hyperplane(left, right, upper, lower, left_edges, right_edges):
    #從上公切線沿左右 Voronoi cell 邊界走到下公切線
    points = left + right
    #整數座標依 X、Y 排序，令 k 大於最大 Y 座標差
    #使每段中垂線的掃描值 u = k*y - x 都沿追蹤方向增加
    y_values = [p[1] for p in points]
    k = max(y_values) - min(y_values) + 1
    left_set = set(left)
    chains, vertices = build_cell_chains(left_edges + right_edges, k)
    positions = {}
    p, q = upper
    low = None  #目前中垂線的起始參數，None 表示從無限遠開始
    u = None    #目前掃描位置
    result = []
    while True:
        dx, dy = p[1]-q[1], q[0]-p[0]
        active = []   #目前有效的鄰接邊
        changes = []  #鄰接邊的下一個端點位置
        hits = []     #分界線可能的下一個交點
        #目前左右生成點各自只有兩條有效的邊界
        for site in (p, q):
            for side in (-1, 1):
                r, change = active_boundary(chains, positions, (site, side), u)
                if change is not None:
                    changes.append(change)
                if r is None:
                    continue
                active.append((site, r))
                #代入中垂線參數式，求與相鄰生成點等距時的 a*t = b
                a = 2*((r[0]-p[0])*dx + (r[1]-p[1])*dy)
                b = (r[0]-p[0])*(r[0]-q[0]) + (r[1]-p[1])*(r[1]-q[1])
                if a > 0:
                    t = Fraction(b, a)
                    hit = sweep_value(parameter_point(p, q, t), k)
                    if u is None or hit > u:
                        hits.append((hit, t))

        #比較下一個邊界端點與最近交點，決定先處理哪個事件
        change = None
        hit = None
        if changes:
            change = min(changes)
        if hits:
            hit = min(hits)
        if change is not None and (hit is None or change < hit[0]):
            u = change
            continue
        if hit is None:
            if (p, q) != lower:
                raise RuntimeError('分界線未抵達下公切線')
            result.append((p, q, low, None))
            return result

        #抵達轉折點，記錄本段並找出相交的鄰接生成點
        u, high = hit
        vertex = parameter_point(p, q, high)
        result.append((p, q, low, high))
        tied = {p, q}
        for site, r in active:
            site_dist = (vertex[0]-site[0])**2 + (vertex[1]-site[1])**2
            r_dist = (vertex[0]-r[0])**2 + (vertex[1]-r[1])**2
            if site_dist == r_dist:
                tied.add(r)
        #多點共圓時，只沿該頂點的鄰接表擴展等距生成點
        stack = list(tied)
        while stack:
            site = stack.pop()
            for r in vertices.get((site, vertex), ()):
                if r not in tied:
                    tied.add(r)
                    stack.append(r)
        left_tied = []
        right_tied = []
        for r in tied:
            if r in left_set:
                left_tied.append(r)
            else:
                right_tied.append(r)
        p, q = outgoing_pair(left_tied, right_tied, vertex, k, (p, q))
        low = point_parameter(p, q, vertex)

#合併左右 Voronoi Diagram
def merge_edges(left, right, left_edges, right_edges, upper, lower):
    edges = []
    for edge in left_edges:
        clipped = restrict_edge(edge, right)
        if clipped is not None:
            edges.append(clipped)
    for edge in right_edges:
        clipped = restrict_edge(edge, left)
        if clipped is not None:
            edges.append(clipped)
    hp = hyperplane(left, right, upper, lower, left_edges, right_edges)  # [修改] 傳入左右子圖的鄰接邊
    return edges + hp, hp

#遞迴分割與合併
def divide_and_conquer(pts, steps=None):
    if len(pts) <= 3:
        hull = convex_hull(pts)
        edges = base_edges(pts)
        if steps is not None:
            steps.append(('基本情況', pts, edges, [hull], (), [], (), None))
        return edges, hull

    mid = len(pts) // 2
    left, right = pts[:mid], pts[mid:]
    groups = (left, right)
    if steps is not None:
        steps.append(('Divide', pts, [], [], (), [], groups, None))

    left_edges, left_hull = divide_and_conquer(left, steps)
    right_edges, right_hull = divide_and_conquer(right, steps)
    upper, lower = common_tangents(left_hull, right_hull)
    child_edges = left_edges + right_edges
    child_diagrams = (left_edges, right_edges)
    if steps is not None:
        steps.append(('上下公切線', pts, child_edges,
                      [left_hull, right_hull], (upper, lower), [], groups, child_diagrams))

    edges, hp = merge_edges(left, right, left_edges, right_edges, upper, lower)
    if steps is not None:
        for i in range(len(hp)):
            stage = f'Hyperplane {i+1}/{len(hp)}'
            if clip_edge(hp[i]) is None:
                stage += '（此段在畫布外）'
            steps.append((stage, pts, child_edges, [left_hull, right_hull],
                          (upper, lower), hp[:i+1], groups, child_diagrams))

    hull = convex_hull(left_hull + right_hull)
    if steps is not None:
        steps.append(('Merge', pts, edges, [hull], (), hp, (), None))
    return edges, hull

#裁切完整線、射線或有限線段
def clip_edge(edge):
    p, q, low, high = edge
    mx, my = Fraction(p[0]+q[0], 2), Fraction(p[1]+q[1], 2)
    dx, dy = p[1]-q[1], q[0]-p[0]
    for m, d in ((mx, dx), (my, dy)):
        if d == 0:
            if not 0 <= m <= SIZE:
                return None
            continue
        a, b = sorted(((0-m)/d, (SIZE-m)/d))
        low = a if low is None else max(low, a)
        high = b if high is None else min(high, b)
        if low >= high:
            return None
    return tuple(sorted((parameter_point(p, q, low), parameter_point(p, q, high))))

#辨識位於同一直線上的 Edge
def line_key(p, q):
    a, b = 2*(q[0]-p[0]), 2*(q[1]-p[1])
    c = q[0]**2 + q[1]**2 - p[0]**2 - p[1]**2
    g = gcd(gcd(abs(a), abs(b)), abs(c))
    a, b, c = a//g, b//g, c//g
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
    return a, b, c

#合併線段並轉換輸出座標
def display_edges(edges):
    lines = {}
    for edge in edges:
        segment = clip_edge(edge)
        if segment is not None:
            key = line_key(edge[0], edge[1])
            if key not in lines:
                lines[key] = []
            lines[key].append(segment)

    result = set()
    for segments in lines.values():
        merged = []
        for start, end in sorted(segments):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        for start, end in merged:
            x1, y1 = map(int, start)
            x2, y2 = map(int, end)
            if (x1, y1) != (x2, y2):
                result.add((x1, y1, x2, y2))
    return sorted(result)

#將 Hyperplane 轉成繪圖所需的線段及轉折點座標
def hyperplane_display(hp):
    result = []
    for edge in hp:
        segment = clip_edge(edge)
        if segment is not None:
            start, end = segment
            x1, y1 = map(int, start)
            x2, y2 = map(int, end)
            segment = (x1, y1, x2, y2)

        vertex = None
        p, q, low, high = edge
        if high is not None:
            x, y = parameter_point(p, q, high)
            if 0 <= x <= SIZE and 0 <= y <= SIZE:
                vertex = (int(x), int(y))
        result.append((segment, vertex))
    return result

def calculate_edges(points):
    #四點以上也進入分治法，最後才裁切和轉換座標
    pts = sorted(set(points))
    edges, _ = divide_and_conquer(pts)
    return display_edges(edges)

class Algorithm:

    def create_run_controls(self):
        frame = tk.LabelFrame(self.root, text='執行')
        frame.place(x=830, y=10, width=200, height=165)
        buttons = [
            ('Run', self.run_algorithm),
            ('下一組資料', self.next_dataset),
            ('Step by step', self.step_algorithm),
            ('清空畫布', self.clear_canvas),
        ]
        for i, (text, command) in enumerate(buttons):
            tk.Button(frame, text=text, command=command).place(
                x=20, y=6 + i * 35, width=160, height=28
            )

    def run_algorithm(self):
        if not self.points:
            messagebox.showinfo('info', '請先輸入點')
            return
        self.reset_steps()
        self.edges = calculate_edges(self.points)
        self.draw_diagram(self.edges)
        self.update_info()

    #重置逐步執行紀錄
    def reset_steps(self):
        self._step_frames = []
        self._step_index = 0

    def step_algorithm(self):
        if not self.points:
            messagebox.showinfo('info', '請先輸入點')
            return
        if not hasattr(self, '_step_frames') or not self._step_frames:
            self.reset_steps()
            pts = sorted(set(self.points))
            edges, _ = divide_and_conquer(pts, self._step_frames)
            self._step_frames.append(('完成', self.points.copy(), edges, [], (), [], (), None))
        if self._step_index >= len(self._step_frames):
            self._step_index = 0

        step = self._step_frames[self._step_index]
        stage, pts, edges, hulls, tangents, hp, groups, child_diagrams = step
        self._step_index += 1

        self.edges = display_edges(edges + hp)
        diagrams = None
        shown_edges = []
        if child_diagrams is not None:
            left_edges, right_edges = child_diagrams
            diagrams = (display_edges(left_edges), display_edges(right_edges))
        else:
            shown_edges = display_edges(edges)
        hp_data = hyperplane_display(hp)
        self.draw_step(stage, shown_edges, hulls, tangents, hp_data, groups, diagrams)
        self.update_info()
        detail = f'處理 {len(pts)} 點'
        if stage == 'Divide':
            detail = f'左側（藍）{len(groups[0])} 點、右側（紫）{len(groups[1])} 點'
        self.status.config(text=f'步驟 {self._step_index}/{len(self._step_frames)}：{stage}，{detail}')


# ==================== canvas_drawing.py ====================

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


# ==================== file.py ====================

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


# ==================== input_processing.py ====================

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