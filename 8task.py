import itertools
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


DEFAULT_N = 6
DEFAULT_MATRIX = """0 1 0 0 1 0
1 0 1 0 0 0
0 1 0 1 0 1
0 0 1 0 1 0
1 0 0 1 0 1
0 0 1 0 1 0"""


class GraphApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Минимальные внешне устойчивые подмножества графа")
        self.root.geometry("1100x700")
        self.root.minsize(1000, 650)

        self.current_matrix = None
        self.current_graph = None
        self.checked_subsets_count = 0
        self.found_sets = []
        self.current_highlight_index = -1

        self._build_ui()

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=8)
        main_frame.pack(fill=tk.BOTH, expand=True)

        self.paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        left_frame = ttk.Frame(self.paned, padding=6)
        right_frame = ttk.Frame(self.paned, padding=6)
        self.paned.add(left_frame, weight=1)
        self.paned.add(right_frame, weight=2)

        ttk.Label(left_frame, text="Количество вершин n:").pack(anchor="w")
        self.entry_n = ttk.Entry(left_frame, width=18)
        self.entry_n.pack(anchor="w", pady=(3, 8))

        ttk.Label(left_frame, text="Матрица смежности (n × n):").pack(anchor="w")
        matrix_frame = ttk.Frame(left_frame)
        matrix_frame.pack(fill=tk.BOTH, expand=True)

        self.matrix_text = tk.Text(matrix_frame, width=42, height=22, font=("Consolas", 11), wrap=tk.NONE)
        y_scroll = ttk.Scrollbar(matrix_frame, orient=tk.VERTICAL, command=self.matrix_text.yview)
        x_scroll = ttk.Scrollbar(matrix_frame, orient=tk.HORIZONTAL, command=self.matrix_text.xview)
        self.matrix_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.matrix_text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        matrix_frame.grid_rowconfigure(0, weight=1)
        matrix_frame.grid_columnconfigure(0, weight=1)

        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=8)

        ttk.Button(btn_frame, text="Загрузить пример", command=self.load_example).grid(row=0, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Построить граф", command=self.on_build_graph).grid(row=0, column=1, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Найти множества", command=self.on_find_sets).grid(row=1, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Подсветить следующее множество", command=self.highlight_next_set).grid(row=1, column=1, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Сохранить граф PNG", command=self.save_graph_png).grid(row=2, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Сохранить результат TXT", command=self.save_result_txt).grid(row=2, column=1, padx=2, pady=2, sticky="ew")
        ttk.Button(btn_frame, text="Очистить", command=self.clear_all).grid(row=3, column=0, columnspan=2, padx=2, pady=2, sticky="ew")
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)

        right_frame.rowconfigure(1, weight=1)
        right_frame.columnconfigure(0, weight=1)

        ttk.Label(right_frame, text="Результат:").grid(row=0, column=0, sticky="w")
        result_frame = ttk.Frame(right_frame)
        result_frame.grid(row=0, column=0, sticky="nsew", pady=(22, 8))
        right_frame.rowconfigure(0, weight=1)

        self.result_text = tk.Text(result_frame, height=14, font=("Consolas", 10), wrap=tk.WORD, state=tk.DISABLED)
        result_scroll = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_text.yview)
        self.result_text.configure(yscrollcommand=result_scroll.set)
        self.result_text.grid(row=0, column=0, sticky="nsew")
        result_scroll.grid(row=0, column=1, sticky="ns")
        result_frame.rowconfigure(0, weight=1)
        result_frame.columnconfigure(0, weight=1)

        ttk.Label(right_frame, text="Визуализация графа:").grid(row=1, column=0, sticky="w")
        self.graph_frame = ttk.Frame(right_frame)
        self.graph_frame.grid(row=1, column=0, sticky="nsew", pady=(22, 0))
        right_frame.rowconfigure(1, weight=2)

        self.fig = plt.Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.status_var = tk.StringVar(value="Готово")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w", padding=(8, 3))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.load_example()

    def set_status(self, text):
        self.status_var.set(text)

    def parse_matrix(self, text, n):
        stripped = text.strip()
        if not stripped:
            raise ValueError("Матрица пустая.")
        lines = stripped.splitlines()
        if len(lines) != n:
            raise ValueError(f"Матрица должна содержать ровно {n} строк.")

        matrix = []
        for i, line in enumerate(lines, start=1):
            parts = line.strip().split()
            if len(parts) != n:
                raise ValueError(f"Строка {i} должна содержать ровно {n} элементов.")
            try:
                row = [int(x) for x in parts]
            except ValueError:
                raise ValueError(f"В строке {i} есть нечисловые значения.")
            matrix.append(row)
        return matrix

    def validate_matrix(self, matrix, n):
        if len(matrix) != n:
            raise ValueError("Неверное количество строк матрицы.")
        for i, row in enumerate(matrix, start=1):
            if len(row) != n:
                raise ValueError(f"Строка {i} имеет неверную длину.")
            for j, value in enumerate(row, start=1):
                if value not in (0, 1):
                    raise ValueError(f"Элемент матрицы в позиции ({i}, {j}) должен быть 0 или 1.")
                if i == j and value != 0:
                    raise ValueError("На главной диагонали матрицы должны стоять нули.")

    def build_graph(self, matrix):
        n = len(matrix)
        symmetric = all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n))
        graph = nx.Graph() if symmetric else nx.DiGraph()
        graph.add_nodes_from(range(1, n + 1))

        if symmetric:
            for i in range(n):
                for j in range(i + 1, n):
                    if matrix[i][j] == 1 or matrix[j][i] == 1:
                        graph.add_edge(i + 1, j + 1)
        else:
            for i in range(n):
                for j in range(n):
                    if i != j and matrix[i][j] == 1:
                        graph.add_edge(i + 1, j + 1)
        return graph

    def draw_graph(self, graph, highlight_subset=None):
        self.ax.clear()
        pos = nx.spring_layout(graph, seed=42)

        highlight_set = set(highlight_subset or [])
        node_colors = ["#FFCC80" if v in highlight_set else "#90CAF9" for v in graph.nodes()]
        nx.draw_networkx_nodes(graph, pos, ax=self.ax, node_color=node_colors, node_size=650)
        nx.draw_networkx_labels(graph, pos, ax=self.ax, font_size=11)

        if isinstance(graph, nx.DiGraph):
            nx.draw_networkx_edges(
                graph, pos, ax=self.ax, arrows=True, arrowstyle="-|>", arrowsize=16,
                width=1.4, edge_color="#37474F", connectionstyle="arc3,rad=0.08"
            )
            self.ax.set_title("Ориентированный граф")
        else:
            nx.draw_networkx_edges(graph, pos, ax=self.ax, width=1.6, edge_color="#37474F")
            self.ax.set_title("Неориентированный граф")

        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        if xs and ys:
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)
            pad_x = max(0.2, (x_max - x_min) * 0.2)
            pad_y = max(0.2, (y_max - y_min) * 0.2)
            self.ax.set_xlim(x_min - pad_x, x_max + pad_x)
            self.ax.set_ylim(y_min - pad_y, y_max + pad_y)

        self.ax.set_aspect("equal", adjustable="box")
        self.ax.margins(0.1)
        self.ax.axis("off")
        self.fig.tight_layout(pad=1.4)
        self.canvas.draw()

    def is_externally_stable(self, matrix, subset):
        n = len(matrix)
        subset_set = set(subset)
        outside = set(range(1, n + 1)) - subset_set
        for v in outside:
            v_idx = v - 1
            covered = False
            for u in subset_set:
                u_idx = u - 1
                if matrix[v_idx][u_idx] == 1 or matrix[u_idx][v_idx] == 1:
                    covered = True
                    break
            if not covered:
                return False
        return True

    def is_minimal_externally_stable(self, matrix, subset):
        subset_list = list(subset)
        if not self.is_externally_stable(matrix, subset_list):
            return False
        for x in subset_list:
            reduced = [v for v in subset_list if v != x]
            if self.is_externally_stable(matrix, reduced):
                return False
        return True

    def find_minimal_externally_stable_sets(self, matrix):
        n = len(matrix)
        vertices = list(range(1, n + 1))
        result_sets = []
        checked = 0
        for r in range(1, n + 1):
            for subset in itertools.combinations(vertices, r):
                checked += 1
                if self.is_externally_stable(matrix, subset) and self.is_minimal_externally_stable(matrix, subset):
                    result_sets.append(subset)
        self.checked_subsets_count = checked
        return result_sets

    def _read_input(self):
        n_text = self.entry_n.get().strip()
        if not n_text:
            raise ValueError("n не введено.")
        try:
            n = int(n_text)
        except ValueError:
            raise ValueError("n должно быть целым числом.")
        if n <= 0:
            raise ValueError("n должно быть положительным целым числом.")

        matrix = self.parse_matrix(self.matrix_text.get("1.0", tk.END), n)
        self.validate_matrix(matrix, n)
        return n, matrix

    def _write_result(self, text):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.config(state=tk.DISABLED)

    def on_build_graph(self):
        try:
            _, matrix = self._read_input()
            self.current_matrix = matrix
            self.current_graph = self.build_graph(matrix)
            self.found_sets = []
            self.current_highlight_index = -1
            self.draw_graph(self.current_graph)
            self._write_result("Граф успешно построен. Нажмите 'Найти множества' для вычислений.")
            self.set_status("Граф успешно построен")
        except Exception as e:
            self.set_status("Ошибка ввода")
            messagebox.showerror("Ошибка", str(e))

    def on_find_sets(self):
        try:
            n, matrix = self._read_input()
            self.current_matrix = matrix
            self.current_graph = self.build_graph(matrix)
            self.found_sets = self.find_minimal_externally_stable_sets(matrix)

            highlighted_info = ""
            if self.found_sets:
                self.current_highlight_index = 0
                self.draw_graph(self.current_graph, self.found_sets[0])
                highlighted_info = f"\nСейчас подсвечено: {{{', '.join(map(str, self.found_sets[0]))}}}"
            else:
                self.current_highlight_index = -1
                self.draw_graph(self.current_graph)

            matrix_lines = [" ".join(map(str, row)) for row in matrix]
            output = [
                f"Введён граф с {n} вершинами.\n",
                "Исходная матрица смежности:",
                *matrix_lines,
                "",
                f"Проверено подмножеств: {self.checked_subsets_count}",
                "",
                "Минимальные внешне устойчивые множества:",
            ]
            if self.found_sets:
                for i, subset in enumerate(self.found_sets, start=1):
                    output.append(f"S{i} = {{{', '.join(map(str, subset))}}}")
            else:
                output.append("Не найдено.")

            output.extend([
                "",
                f"Количество найденных множеств: {len(self.found_sets)}",
                highlighted_info,
                "",
                "Теоретическая сложность алгоритма: O(2^n · n^2)",
            ])
            self._write_result("\n".join([x for x in output if x != ""]))
            self.set_status(f"Найдено множеств: {len(self.found_sets)}")
        except Exception as e:
            self.set_status("Ошибка ввода")
            messagebox.showerror("Ошибка", str(e))

    def highlight_next_set(self):
        if not self.current_graph:
            messagebox.showerror("Ошибка", "Сначала постройте граф.")
            self.set_status("Ошибка ввода")
            return
        if not self.found_sets:
            messagebox.showerror("Ошибка", "Сначала найдите множества или множества не найдены.")
            self.set_status("Ошибка ввода")
            return

        self.current_highlight_index = (self.current_highlight_index + 1) % len(self.found_sets)
        current = self.found_sets[self.current_highlight_index]
        self.draw_graph(self.current_graph, current)
        self.set_status(f"Подсвечено множество {self.current_highlight_index + 1} из {len(self.found_sets)}")

        old = self.result_text.get("1.0", tk.END).strip()
        if old:
            marker = f"Сейчас подсвечено: {{{', '.join(map(str, current))}}}"
            lines = [ln for ln in old.splitlines() if not ln.startswith("Сейчас подсвечено:")]
            lines.append(marker)
            self._write_result("\n".join(lines))

    def save_graph_png(self):
        if not self.current_graph:
            messagebox.showerror("Ошибка", "Граф ещё не построен.")
            self.set_status("Ошибка ввода")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png")],
            initialfile="graph.png",
            title="Сохранить граф как PNG",
        )
        if path:
            self.fig.savefig(path, dpi=150)
            messagebox.showinfo("Успех", f"Граф сохранён:\n{path}")
            self.set_status("Граф сохранён")

    def save_result_txt(self):
        text = self.result_text.get("1.0", tk.END).strip()
        if not text:
            messagebox.showerror("Ошибка", "Нет результата для сохранения.")
            self.set_status("Ошибка ввода")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile="result.txt",
            title="Сохранить результат как TXT",
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo("Успех", f"Результат сохранён:\n{path}")
            self.set_status("Результат сохранён")

    def clear_all(self):
        self.entry_n.delete(0, tk.END)
        self.matrix_text.delete("1.0", tk.END)
        self._write_result("")
        self.ax.clear()
        self.ax.axis("off")
        self.fig.tight_layout(pad=1.4)
        self.canvas.draw()
        self.current_matrix = None
        self.current_graph = None
        self.checked_subsets_count = 0
        self.found_sets = []
        self.current_highlight_index = -1
        self.set_status("Готово")

    def load_example(self):
        self.entry_n.delete(0, tk.END)
        self.entry_n.insert(0, str(DEFAULT_N))
        self.matrix_text.delete("1.0", tk.END)
        self.matrix_text.insert(tk.END, DEFAULT_MATRIX)
        self.found_sets = []
        self.current_highlight_index = -1
        self.current_graph = None
        self.ax.clear()
        self.ax.axis("off")
        self.fig.tight_layout(pad=1.4)
        self.canvas.draw()
        self._write_result("Загружен пример. Нажмите 'Построить граф' или 'Найти множества'.")
        self.set_status("Готово")


def main():
    root = tk.Tk()
    GraphApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
