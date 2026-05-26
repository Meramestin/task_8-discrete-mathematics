import itertools
import tkinter as tk
from tkinter import messagebox, ttk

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
    """Простое приложение для поиска минимальных внешне устойчивых множеств графа."""

    def __init__(self, root):
        self.root = root
        self.root.title("Минимальные внешне устойчивые подмножества графа")
        self.root.geometry("1100x700")

        self.current_matrix = None
        self.current_graph = None
        self.checked_subsets_count = 0

        self._build_ui()

    def _build_ui(self):
        """Создание интерфейса."""
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_frame = tk.Frame(main_frame, width=420)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)

        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Левая часть: ввод
        tk.Label(left_frame, text="Количество вершин n:", font=("Arial", 11)).pack(anchor="w")
        self.entry_n = tk.Entry(left_frame, width=15, font=("Arial", 11))
        self.entry_n.pack(anchor="w", pady=(3, 10))

        tk.Label(
            left_frame,
            text="Матрица смежности (n × n):",
            font=("Arial", 11),
        ).pack(anchor="w")

        matrix_frame = tk.Frame(left_frame)
        matrix_frame.pack(fill=tk.BOTH, expand=True)

        self.matrix_text = tk.Text(matrix_frame, width=45, height=20, font=("Consolas", 11), wrap=tk.NONE)
        y_scroll = tk.Scrollbar(matrix_frame, orient=tk.VERTICAL, command=self.matrix_text.yview)
        x_scroll = tk.Scrollbar(matrix_frame, orient=tk.HORIZONTAL, command=self.matrix_text.xview)
        self.matrix_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.matrix_text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        matrix_frame.grid_rowconfigure(0, weight=1)
        matrix_frame.grid_columnconfigure(0, weight=1)

        button_frame = tk.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=10)

        tk.Button(button_frame, text="Загрузить пример", command=self.load_example, width=18).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="Построить граф", command=self.on_build_graph, width=14).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="Найти множества", command=self.on_find_sets, width=14).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="Очистить", command=self.clear_all, width=10).pack(side=tk.LEFT, padx=2)

        # Правая часть: результат и граф
        tk.Label(right_frame, text="Результат:", font=("Arial", 11)).pack(anchor="w")

        result_frame = tk.Frame(right_frame)
        result_frame.pack(fill=tk.X)

        self.result_text = tk.Text(result_frame, height=13, font=("Consolas", 10), wrap=tk.WORD, state=tk.DISABLED)
        result_scroll = tk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_text.yview)
        self.result_text.configure(yscrollcommand=result_scroll.set)

        self.result_text.grid(row=0, column=0, sticky="nsew")
        result_scroll.grid(row=0, column=1, sticky="ns")
        result_frame.grid_columnconfigure(0, weight=1)

        tk.Label(right_frame, text="Визуализация графа:", font=("Arial", 11)).pack(anchor="w", pady=(10, 5))

        self.graph_frame = tk.Frame(right_frame, bd=1, relief=tk.SUNKEN)
        self.graph_frame.pack(fill=tk.BOTH, expand=True)

        self.fig = plt.Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.load_example()

    def parse_matrix(self, text, n):
        """Считывание матрицы из текстового поля."""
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
        """Проверка корректности матрицы."""
        if len(matrix) != n:
            raise ValueError("Неверное количество строк матрицы.")

        for i, row in enumerate(matrix, start=1):
            if len(row) != n:
                raise ValueError(f"Строка {i} имеет неверную длину.")
            for j, value in enumerate(row, start=1):
                if value not in (0, 1):
                    raise ValueError(
                        f"Элемент матрицы в позиции ({i}, {j}) должен быть 0 или 1."
                    )

    def build_graph(self, matrix):
        """Построение графа NetworkX (ориентированный или неориентированный)."""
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
                    if matrix[i][j] == 1:
                        graph.add_edge(i + 1, j + 1)

        return graph

    def draw_graph(self, graph):
        """Отрисовка графа в окне приложения."""
        self.ax.clear()
        pos = nx.spring_layout(graph, seed=42)

        nx.draw_networkx_nodes(graph, pos, ax=self.ax, node_color="#90CAF9", node_size=900)
        nx.draw_networkx_labels(graph, pos, ax=self.ax, font_size=11)

        if isinstance(graph, nx.DiGraph):
            nx.draw_networkx_edges(
                graph,
                pos,
                ax=self.ax,
                arrows=True,
                arrowstyle="-|>",
                arrowsize=18,
                width=1.5,
                edge_color="#37474F",
                connectionstyle="arc3,rad=0.08",
            )
            self.ax.set_title("Ориентированный граф")
        else:
            nx.draw_networkx_edges(graph, pos, ax=self.ax, width=1.8, edge_color="#37474F")
            self.ax.set_title("Неориентированный граф")

        self.ax.axis("off")
        self.canvas.draw()

    def is_externally_stable(self, matrix, subset):
        """Проверка внешней устойчивости множества subset."""
        n = len(matrix)
        subset_set = set(subset)
        all_vertices = set(range(1, n + 1))
        outside_vertices = all_vertices - subset_set

        for v in outside_vertices:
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
        """Проверка минимальности внешне устойчивого множества."""
        subset_list = list(subset)
        if not self.is_externally_stable(matrix, subset_list):
            return False

        for x in subset_list:
            reduced = [v for v in subset_list if v != x]
            if reduced and self.is_externally_stable(matrix, reduced):
                return False
            if not reduced and self.is_externally_stable(matrix, reduced):
                return False

        return True

    def find_minimal_externally_stable_sets(self, matrix):
        """Полный перебор всех непустых подмножеств и отбор минимальных внешне устойчивых."""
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
        """Чтение и проверка входных данных из формы."""
        n_text = self.entry_n.get().strip()
        if not n_text:
            raise ValueError("n не введено.")

        try:
            n = int(n_text)
        except ValueError:
            raise ValueError("n должно быть целым числом.")

        if n <= 0:
            raise ValueError("n должно быть положительным целым числом.")

        matrix_raw = self.matrix_text.get("1.0", tk.END)
        matrix = self.parse_matrix(matrix_raw, n)
        self.validate_matrix(matrix, n)

        return n, matrix

    def _write_result(self, text):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.config(state=tk.DISABLED)

    def on_build_graph(self):
        """Обработчик кнопки 'Построить граф'."""
        try:
            _, matrix = self._read_input()
            graph = self.build_graph(matrix)
            self.current_matrix = matrix
            self.current_graph = graph
            self.draw_graph(graph)
            self._write_result("Граф успешно построен. Нажмите 'Найти множества' для вычислений.")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def on_find_sets(self):
        """Обработчик кнопки 'Найти множества'."""
        try:
            n, matrix = self._read_input()
            graph = self.build_graph(matrix)
            self.current_matrix = matrix
            self.current_graph = graph
            self.draw_graph(graph)

            stable_sets = self.find_minimal_externally_stable_sets(matrix)

            matrix_lines = [" ".join(map(str, row)) for row in matrix]
            output = []
            output.append(f"Введён граф с {n} вершинами.\n")
            output.append("Исходная матрица смежности:")
            output.extend(matrix_lines)
            output.append("")
            output.append(f"Проверено подмножеств: {self.checked_subsets_count}")
            output.append("")
            output.append("Минимальные внешне устойчивые множества:")

            if stable_sets:
                for idx, subset in enumerate(stable_sets, start=1):
                    subset_str = ", ".join(map(str, subset))
                    output.append(f"S{idx} = {{{subset_str}}}")
            else:
                output.append("Не найдено.")

            output.append("")
            output.append(f"Количество найденных множеств: {len(stable_sets)}")
            output.append("")
            output.append("Теоретическая сложность алгоритма: O(2^n · n^2)")

            self._write_result("\n".join(output))

        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def clear_all(self):
        """Очистка полей ввода, вывода и области графа."""
        self.entry_n.delete(0, tk.END)
        self.matrix_text.delete("1.0", tk.END)
        self._write_result("")

        self.ax.clear()
        self.ax.set_title("")
        self.ax.axis("off")
        self.canvas.draw()

        self.current_matrix = None
        self.current_graph = None
        self.checked_subsets_count = 0

    def load_example(self):
        """Загрузка тестового примера из задания."""
        self.entry_n.delete(0, tk.END)
        self.entry_n.insert(0, str(DEFAULT_N))
        self.matrix_text.delete("1.0", tk.END)
        self.matrix_text.insert(tk.END, DEFAULT_MATRIX)
        self._write_result("Загружен пример. Нажмите 'Построить граф' или 'Найти множества'.")


def main():
    root = tk.Tk()
    app = GraphApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
