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
