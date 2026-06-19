# Tugas Praktikum #2 - Kelompok A07
# | Name                  | NRP        |
# | --------------------- | ---------- |
# | Ahmad Satrio Arrohman | 5025241061 |
# | Ahsin Khuluqil Karim  | 5025241063 |
# | Liem, Alfred Haryanto | 5025241100 |

# tkinter must be installed before running the program

from collections import deque
import json
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk


# epsilon is used for indicating an empty character or empty string
EPSILON = "ε"
MAX_STEPS = 20_000

# fallbacks for font selecting, defaults for Segoe UI or Helvetica
# for mono option defaults to Consolas or fallbacks to use Courier
FONT_UI = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
FONT_MONO = "Consolas" if sys.platform.startswith("win") else "Courier"


def ui_font(size=10, bold=False):
    return (FONT_UI, size, "bold" if bold else "normal")


def mono_font(size=10):
    return (FONT_MONO, size)


# epsilon symbol when inputting into the field can be replaced using 
# "", eps, epsilon, lambda, empty or use the epsilon/lambda literal symbol
def normalize_token(value):
    text = value.strip()
    if text.lower() in ("", "eps", "epsilon", "lambda", "empty") or text in ("ε", "λ"):
        return EPSILON
    return text


def parse_csv(value):
    return [part.strip() for part in value.split(",") if part.strip()]


def stack_text(stack):
    return " ".join(reversed(stack)) if stack else "(empty)"


class PushdownAutomaton:
    # small nondeterministic PDA simulator using BFS searching algorithm

    # init to initialize variables to store the name of the PDA,
    # states, start_state, bottom_symbol of the PDA stack, accept states and the rule transition of the PDA
    def __init__(self, name, states, start_state, bottom_symbol, accept_states):
        self.name = name
        self.states = set(states)
        self.start_state = start_state
        self.bottom_symbol = bottom_symbol
        self.accept_states = set(accept_states)
        self.transitions = {}

    # wrapper to add a transition rule
    def add_transition(self, state, input_symbol, pop_symbol, next_state, push_symbols):
        key = (state, input_symbol, pop_symbol)
        self.transitions.setdefault(key, []).append((next_state, push_symbols))

    # private function helper
    def _next_configs(self, state, remaining_input, stack):
        input_symbol = remaining_input[0] if remaining_input else None
        stack_top = stack[-1] if stack else EPSILON

        for (from_state, read_symbol, pop_symbol), moves in self.transitions.items():
            if from_state != state:
                continue
            if read_symbol != EPSILON and read_symbol != input_symbol:
                continue
            if pop_symbol != EPSILON and pop_symbol != stack_top:
                continue

            next_input = remaining_input[1:] if read_symbol != EPSILON else remaining_input
            base_stack = list(stack)
            if pop_symbol != EPSILON:
                base_stack.pop()

            for next_state, push_symbols in moves:
                next_stack = list(base_stack)
                if push_symbols != EPSILON:
                    for symbol in reversed(push_symbols):
                        next_stack.append(symbol)
                label = self.format_transition(
                    from_state, read_symbol, pop_symbol, next_state, push_symbols
                )
                yield next_state, next_input, next_stack, label

    @staticmethod
    def format_transition(state, read_symbol, pop_symbol, next_state, push_symbols):
        if push_symbols != EPSILON and pop_symbol == EPSILON:
            action = f"PUSH {push_symbols}"
        elif pop_symbol != EPSILON and push_symbols == EPSILON:
            action = f"POP {pop_symbol}"
        elif pop_symbol == EPSILON and push_symbols == EPSILON:
            action = "SKIP"
        else:
            action = f"POP {pop_symbol}, PUSH {push_symbols}"
        return f"{state} -- read {read_symbol}, {action} --> {next_state}"


    # to simulate the PDA using the BFS
    def simulate(self, input_string):
        first = {
            "state": self.start_state,
            "remaining": input_string,
            "stack": [self.bottom_symbol],
            "transition": "start",
        }

        # using the deque version of BFS
        queue = deque(
            [(self.start_state, input_string, [self.bottom_symbol], [first])]
        )

        # tracks the visited rule or the vertex
        visited = set()

        # to count the steps of the BFS taken
        steps = 0
        best_trace = [first]

        while queue:
            if steps >= MAX_STEPS:
                return False, best_trace, "LIMIT"

            state, remaining, stack, trace = queue.popleft()
            key = (state, remaining, tuple(stack))
            if key in visited:
                continue
            visited.add(key)
            steps += 1

            if len(remaining) < len(best_trace[-1]["remaining"]):
                best_trace = trace
            elif len(remaining) == len(best_trace[-1]["remaining"]) and len(trace) > len(
                best_trace
            ):
                best_trace = trace

            if not remaining and state in self.accept_states:
                return True, trace, "OK"

            for next_state, next_input, next_stack, label in self._next_configs(
                state, remaining, stack
            ):
                queue.append(
                    (
                        next_state,
                        next_input,
                        next_stack,
                        trace
                        + [
                            {
                                "state": next_state,
                                "remaining": next_input,
                                "stack": list(next_stack),
                                "transition": label,
                            }
                        ],
                    )
                )

        return False, best_trace, "OK"


class TransitionRow:
    def __init__(self, parent, remove_callback):
        self.parent = parent
        self.remove_callback = remove_callback

        self.from_var = tk.StringVar()
        self.read_var = tk.StringVar(value=EPSILON)
        self.action_var = tk.StringVar(value="PUSH")
        self.symbol_var = tk.StringVar(value="X")
        self.to_var = tk.StringVar()

        self.frame = ttk.Frame(parent, padding=(4, 2))
        self.frame.pack(fill="x", padx=2, pady=1)
        self._build()

    # private function to build the label of the flowchart rules
    def _build(self):
        ttk.Entry(self.frame, textvariable=self.from_var, width=9).grid(
            row=0, column=0, padx=2, sticky="ew"
        )
        ttk.Label(self.frame, text="-- read").grid(row=0, column=1, padx=(4, 2))
        ttk.Entry(self.frame, textvariable=self.read_var, width=5).grid(
            row=0, column=2, padx=2
        )
        ttk.Label(self.frame, text="then").grid(row=0, column=3, padx=(8, 2))
        action_frame = ttk.Frame(self.frame)
        action_frame.grid(row=0, column=4, padx=2)
        for text, value in (("PUSH", "PUSH"), ("POP", "POP"), (EPSILON, "SKIP")):
            ttk.Radiobutton(
                action_frame,
                text=text,
                value=value,
                variable=self.action_var,
                command=self._sync_action,
            ).pack(side="left")
        ttk.Entry(self.frame, textvariable=self.symbol_var, width=5).grid(
            row=0, column=5, padx=2
        )
        ttk.Label(self.frame, text="-->").grid(row=0, column=6, padx=(8, 2))
        ttk.Entry(self.frame, textvariable=self.to_var, width=9).grid(
            row=0, column=7, padx=2, sticky="ew"
        )
        ttk.Button(self.frame, text="Remove", command=self.remove, width=8).grid(
            row=0, column=8, padx=(8, 0)
        )
        self.frame.columnconfigure(0, weight=1)
        self.frame.columnconfigure(7, weight=1)
        self._sync_action()


    def _sync_action(self):
        if self.action_var.get() == "SKIP":
            self.symbol_var.set(EPSILON)
        elif normalize_token(self.symbol_var.get()) == EPSILON:
            self.symbol_var.set("X")

    def remove(self):
        self.frame.destroy()
        self.remove_callback(self)

    def set_values(self, from_state, read_symbol, action, symbol, to_state):
        self.from_var.set(from_state)
        self.read_var.set(read_symbol)
        self.action_var.set(action)
        self.symbol_var.set(symbol)
        self.to_var.set(to_state)
        self._sync_action()

    def to_data(self):
        return {
            "from": self.from_var.get().strip(),
            "read": self.read_var.get().strip(),
            "action": self.action_var.get(),
            "symbol": self.symbol_var.get().strip(),
            "to": self.to_var.get().strip(),
        }

    # checks for preventing empty input form the transition rule inputted by the user
    def as_transition(self, row_number, states):
        from_state = self.from_var.get().strip()
        to_state = self.to_var.get().strip()
        read_symbol = normalize_token(self.read_var.get())
        action = self.action_var.get()
        symbol = normalize_token(self.symbol_var.get())

        if not from_state:
            return None, f"Rule {row_number}: source state is empty."
        if not to_state:
            return None, f"Rule {row_number}: target state is empty."
        if states and from_state not in states:
            return None, f"Rule {row_number}: state '{from_state}' is not listed."
        if states and to_state not in states:
            return None, f"Rule {row_number}: state '{to_state}' is not listed."
        if read_symbol != EPSILON and len(read_symbol) != 1:
            return None, f"Rule {row_number}: read symbol must be one character or ε."

        if action == "PUSH":
            if symbol == EPSILON:
                return None, f"Rule {row_number}: PUSH needs a stack symbol."
            if len(symbol) != 1:
                return None, f"Rule {row_number}: PUSH symbol must be one character."
            return (from_state, read_symbol, EPSILON, to_state, symbol), None

        if action == "POP":
            if symbol == EPSILON:
                return None, f"Rule {row_number}: POP needs a stack symbol."
            if len(symbol) != 1:
                return None, f"Rule {row_number}: POP symbol must be one character."
            return (from_state, read_symbol, symbol, to_state, EPSILON), None

        return (from_state, read_symbol, EPSILON, to_state, EPSILON), None


# class for launching the app using the tkinter library
class PDASimulatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulator PDA - Praktikum Otomata 2")
        self.geometry("1060x680")
        self.minsize(900, 560)

        self.rows = []
        self.pda = None
        self.trace = []

        self._setup_style()
        self._build_ui()
        self.load_preset_anbn()

    # set up some style to use within the application
    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=ui_font(16, True))
        style.configure("Section.TLabel", font=ui_font(11, True))
        style.configure("ResultAccepted.TLabel", foreground="#166534", font=ui_font(14, True))
        style.configure("ResultRejected.TLabel", foreground="#991b1b", font=ui_font(14, True))
        style.configure("ResultLimit.TLabel", foreground="#92400e", font=ui_font(14, True))
        style.configure("Muted.TLabel", foreground="#64748b")
        style.configure("Treeview", rowheight=23, font=ui_font(9))
        style.configure("Treeview.Heading", font=ui_font(9, True))

    # private helper function to build the UI using tkinter
    # making a window and adding some label, header, calling other private helper function
    # to build the rest of the UI
    def _build_ui(self):
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="Simulator Pushdown Automata", style="Title.TLabel").pack(
            side="left"
        )
        ttk.Label(
            header,
            text="Input string -> Accepted / Rejected",
            style="Muted.TLabel",
        ).pack(side="right")

        main = ttk.PanedWindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main, padding=(0, 0, 8, 0))
        right = ttk.Frame(main, padding=(8, 0, 0, 0))
        main.add(left, weight=3)
        main.add(right, weight=2)

        self._build_machine_panel(left)
        self._build_test_panel(right)

    # machine panel for inputting the name of the PDA,
    # listing the states, defining the start state, stack bottom character initialization
    # and defining the accept state
    def _build_machine_panel(self, parent):
        ttk.Label(parent, text="Machine", style="Section.TLabel").pack(anchor="w")

        preset_bar = ttk.Frame(parent)
        preset_bar.pack(fill="x", pady=(6, 8))
        ttk.Label(preset_bar, text="Preset:").pack(side="left")
        for text, command in (
            ("a^n b^n", self.load_preset_anbn),
            ("a^n b^(2n)", self.load_preset_anb2n),
            ("Even palindrome", self.load_preset_palindrome),
        ):
            ttk.Button(preset_bar, text=text, command=command).pack(
                side="left", padx=(6, 0)
            )

        form = ttk.Frame(parent)
        form.pack(fill="x")
        form.columnconfigure(1, weight=2)  # Start/Name/States/Bottom entry
        form.columnconfigure(2, weight=1)  # hint text
        form.columnconfigure(3, weight=0)  # Accept label
        form.columnconfigure(4, weight=1)  # Accept entry
        form.columnconfigure(5, weight=1)  # "comma separated" hint

        self.name_var = tk.StringVar()
        self.states_var = tk.StringVar()
        self.start_var = tk.StringVar()
        self.accept_var = tk.StringVar()
        self.bottom_var = tk.StringVar(value="Z")

        # the input field for the user
        self._form_entry(form, 0, "Name", self.name_var, width=26)
        self._form_entry(
            form,
            1,
            "States",
            self.states_var,
            width=42,
            hint="comma separated, e.g. q0,q1,qf",
        )
        self._form_entry(form, 2, "Start", self.start_var, width=10)
        self._form_entry(
            form,
            2,
            "Accept",
            self.accept_var,
            width=18,
            column=3,
            hint="comma separated",
        )
        self._form_entry(form, 3, "Stack bottom", self.bottom_var, width=6)

        rule_header = ttk.Frame(parent)
        rule_header.pack(fill="x", pady=(14, 4))
        ttk.Label(rule_header, text="Flowchart Rules", style="Section.TLabel").pack(
            side="left"
        )
        ttk.Label(
            rule_header,
            text="Use ε / eps / empty for epsilon. Action ε means no stack operation.",
            style="Muted.TLabel",
        ).pack(side="right")

        labels = ttk.Frame(parent)
        labels.pack(fill="x")
        for col, text, width in (
            (0, "From", 12),
            (2, "Input", 7),
            (4, "Action", 9),
            (5, "Symbol", 7),
            (7, "To", 12),
        ):
            ttk.Label(labels, text=text, style="Muted.TLabel", width=width).grid(
                row=0, column=col, padx=2, sticky="w"
            )

        list_frame = ttk.Frame(parent, relief="solid", borderwidth=1)
        list_frame.pack(fill="both", expand=True)
        self.rule_canvas = tk.Canvas(list_frame, highlightthickness=0)
        self.rule_scroll = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.rule_canvas.yview
        )
        self.rule_canvas.configure(yscrollcommand=self.rule_scroll.set)
        self.rule_scroll.pack(side="right", fill="y")
        self.rule_canvas.pack(side="left", fill="both", expand=True)

        self.rule_inner = ttk.Frame(self.rule_canvas, padding=4)
        self.rule_window = self.rule_canvas.create_window(
            (0, 0), window=self.rule_inner, anchor="nw"
        )
        self.rule_inner.bind(
            "<Configure>",
            lambda _event: self.rule_canvas.configure(
                scrollregion=self.rule_canvas.bbox("all")
            ),
        )
        self.rule_canvas.bind(
            "<Configure>",
            lambda event: self.rule_canvas.itemconfigure(self.rule_window, width=event.width),
        )

        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Add Rule", command=self.add_rule).pack(side="left")
        ttk.Button(actions, text="Build PDA", command=self.build_pda).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(actions, text="Save", command=self.save_machine).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(actions, text="Load", command=self.load_machine).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(actions, text="Clear", command=self.clear_machine).pack(
            side="left", padx=(8, 0)
        )

    # defines the prop for the entry field or input field
    def _form_entry(self, parent, row, label, variable, width, column=0, hint=""):
        ttk.Label(parent, text=f"{label}:").grid(
            row=row, column=column, sticky="w", padx=(0, 6), pady=3
        )
        ttk.Entry(parent, textvariable=variable, width=width).grid(
            row=row, column=column + 1, sticky="ew", padx=(0, 10), pady=3
        )

        if hint:
            ttk.Label(parent, text=hint, style="Muted.TLabel").grid(
                row=row, column=column + 2, sticky="w", pady=3
        )
    
    # makes the input field for the test panel (inputting test character)
    def _build_test_panel(self, parent):
        ttk.Label(parent, text="Test String", style="Section.TLabel").pack(anchor="w")

        input_bar = ttk.Frame(parent)
        input_bar.pack(fill="x", pady=(6, 6))
        self.input_var = tk.StringVar()
        input_entry = ttk.Entry(input_bar, textvariable=self.input_var, font=mono_font(12))
        input_entry.pack(side="left", fill="x", expand=True)
        input_entry.bind("<Return>", lambda _event: self.run_string())
        ttk.Button(input_bar, text="Run", command=self.run_string).pack(
            side="left", padx=(8, 0)
        )

        self.result_label = ttk.Label(
            parent,
            text="Build a PDA, then enter a string.",
            style="Muted.TLabel",
            wraplength=360,
        )
        self.result_label.pack(fill="x", pady=(0, 8))

        summary = ttk.Frame(parent)
        summary.pack(fill="x", pady=(0, 8))
        self.machine_label = ttk.Label(
            summary,
            text="No machine built.",
            style="Muted.TLabel",
            justify="left",
            wraplength=360,
        )
        self.machine_label.pack(anchor="w")

        ttk.Label(parent, text="Trace", style="Section.TLabel").pack(
            anchor="w", pady=(4, 4)
        )
        columns = ("step", "state", "remaining", "stack", "transition")
        self.trace_tree = ttk.Treeview(parent, columns=columns, show="headings", height=11)
        for column, title, width in (
            ("step", "#", 36),
            ("state", "State", 70),
            ("remaining", "Remaining", 80),
            ("stack", "Stack top -> bottom", 120),
            ("transition", "Transition", 260),
        ):
            self.trace_tree.heading(column, text=title)
            self.trace_tree.column(column, width=width, anchor="w")
        self.trace_tree.pack(fill="both", expand=True)

        ttk.Label(parent, text="Batch Test", style="Section.TLabel").pack(
            anchor="w", pady=(10, 4)
        )
        self.batch_text = scrolledtext.ScrolledText(parent, height=5, font=mono_font(10))
        self.batch_text.pack(fill="x")
        ttk.Button(parent, text="Run Batch", command=self.run_batch).pack(
            anchor="w", pady=(6, 4)
        )
        self.batch_result = ttk.Label(parent, text="", justify="left")
        self.batch_result.pack(fill="x")

    # wrapper for adding a rule transition on the flowchart rules section
    def add_rule(self, from_state="", read=EPSILON, action="PUSH", symbol="X", to_state=""):
        row = TransitionRow(self.rule_inner, self.remove_rule)
        row.set_values(from_state, read, action, symbol, to_state)
        self.rows.append(row)
        self.after(50, lambda: self.rule_canvas.yview_moveto(1.0))
        return row

    # remove button listener for each of the flowchart rules
    def remove_rule(self, row):
        if row in self.rows:
            self.rows.remove(row)

    # clear all rules defined
    def clear_rules(self):
        for row in list(self.rows):
            row.frame.destroy()
        self.rows.clear()

    # clear the entire machine information (start fresh or empty)
    def clear_machine(self):
        self.name_var.set("")
        self.states_var.set("")
        self.start_var.set("")
        self.accept_var.set("")
        self.bottom_var.set("Z")
        self.clear_rules()
        self.pda = None
        self.trace = []
        self._clear_trace()
        self.machine_label.config(text="No machine built.", style="Muted.TLabel")
        self.result_label.config(text="Build a PDA, then enter a string.", style="Muted.TLabel")

    # button "Build PDA" listener for building the PDA
    # also wrapper for the PushdownAutomaton to construct the PDA machine

    def build_pda(self):
        name = self.name_var.get().strip() or "Custom PDA"
        states = parse_csv(self.states_var.get())
        start = self.start_var.get().strip()
        accept_states = parse_csv(self.accept_var.get())
        bottom = self.bottom_var.get().strip()

        errors = []
        if not states:
            errors.append("Add at least one state.")
        if not start:
            errors.append("Set the start state.")
        elif states and start not in states:
            errors.append(f"Start state '{start}' is not listed in states.")
        if not accept_states:
            errors.append("Add at least one accept state.")
        for state in accept_states:
            if states and state not in states:
                errors.append(f"Accept state '{state}' is not listed in states.")
        if not bottom:
            errors.append("Set the bottom stack symbol.")
        elif len(bottom) != 1:
            errors.append("Bottom stack symbol must be one character.")
        if not self.rows:
            errors.append("Add at least one rule.")

        if errors:
            messagebox.showerror("Cannot build PDA", "\n".join(errors))
            return None

        pda = PushdownAutomaton(name, states, start, bottom, accept_states)
        for number, row in enumerate(self.rows, 1):
            transition, error = row.as_transition(number, states)
            if error:
                errors.append(error)
            else:
                pda.add_transition(*transition)

        if errors:
            messagebox.showerror("Cannot build PDA", "\n".join(errors))
            return None

        self.pda = pda
        transition_count = sum(len(moves) for moves in pda.transitions.values())
        self.machine_label.config(
            text=(
                f"{pda.name}\n"
                f"States: {', '.join(states)}\n"
                f"Start: {pda.start_state} | Accept: {', '.join(accept_states)}\n"
                f"Stack bottom: {pda.bottom_symbol} | Rules: {transition_count}"
            ),
            style="Muted.TLabel",
        )
        self.result_label.config(text="PDA is ready. Enter a string to test.", style="Muted.TLabel")
        return pda

    # for running the string inputted to the test string field input
    def run_string(self):
        pda = self.pda or self.build_pda()
        if not pda:
            return

        raw = self.input_var.get()
        input_string = "" if normalize_token(raw) == EPSILON else raw
        accepted, trace, status = pda.simulate(input_string)
        self.trace = trace
        self._show_trace(trace)

        shown_input = raw.strip() or EPSILON
        if normalize_token(raw) == EPSILON:
            shown_input = EPSILON

        if status == "LIMIT":
            self.result_label.config(
                text=(
                    f"LIMIT for input {shown_input}: too many configurations. "
                    "Check for epsilon loops."
                ),
                style="ResultLimit.TLabel",
            )
        elif accepted:
            self.result_label.config(
                text=f"ACCEPTED: {shown_input}", style="ResultAccepted.TLabel"
            )
        else:
            self.result_label.config(
                text=f"REJECTED: {shown_input}", style="ResultRejected.TLabel"
            )

    # function for running batch test by inputting test string separated by return character
    # on the batch test input field
    def run_batch(self):
        pda = self.pda or self.build_pda()
        if not pda:
            return

        lines = [line.strip() for line in self.batch_text.get("1.0", "end").splitlines()]
        tests = [line for line in lines if line]
        if not tests:
            messagebox.showinfo("Batch Test", "Enter one string per line.")
            return

        output = []
        accepted_count = 0
        for test in tests:
            input_string = "" if normalize_token(test) == EPSILON else test
            accepted, _trace, status = pda.simulate(input_string)
            if accepted:
                accepted_count += 1
                result = "ACCEPTED"
            elif status == "LIMIT":
                result = "LIMIT"
            else:
                result = "REJECTED"
            output.append(f"{test or EPSILON}: {result}")

        rejected_count = len(tests) - accepted_count
        self.batch_result.config(
            text=(
                f"{accepted_count} accepted, {rejected_count} rejected/limited\n"
                + "\n".join(output)
            )
        )

    # helper functions

    def _clear_trace(self):
        for item in self.trace_tree.get_children():
            self.trace_tree.delete(item)

    def _show_trace(self, trace):
        self._clear_trace()
        for index, step in enumerate(trace):
            remaining = step["remaining"] or EPSILON
            self.trace_tree.insert(
                "",
                "end",
                values=(
                    index,
                    step["state"],
                    remaining,
                    stack_text(step["stack"]),
                    step["transition"],
                ),
            )

    def _set_machine(self, name, states, start, accept, bottom, rules):
        self.name_var.set(name)
        self.states_var.set(",".join(states))
        self.start_var.set(start)
        self.accept_var.set(",".join(accept))
        self.bottom_var.set(bottom)
        self.clear_rules()
        for rule in rules:
            self.add_rule(*rule)
        self.pda = None
        self.build_pda()
        self._clear_trace()

    # for load preset machines into the program

    def load_preset_anbn(self):
        self._set_machine(
            "Language a^n b^n, n >= 1",
            ["q_push", "q_pop", "q_acc"],
            "q_push",
            ["q_acc"],
            "Z",
            [
                ("q_push", "a", "PUSH", "X", "q_push"),
                ("q_push", "b", "POP", "X", "q_pop"),
                ("q_pop", "b", "POP", "X", "q_pop"),
                ("q_pop", EPSILON, "POP", "Z", "q_acc"),
            ],
        )

    def load_preset_anb2n(self):
        self._set_machine(
            "Language a^n b^(2n), n >= 1",
            ["q_a", "q_push2", "q_b", "q_acc"],
            "q_a",
            ["q_acc"],
            "Z",
            [
                ("q_a", "a", "PUSH", "X", "q_push2"),
                ("q_push2", EPSILON, "PUSH", "X", "q_a"),
                ("q_a", "b", "POP", "X", "q_b"),
                ("q_b", "b", "POP", "X", "q_b"),
                ("q_b", EPSILON, "POP", "Z", "q_acc"),
            ],
        )

    def load_preset_palindrome(self):
        self._set_machine(
            "Even palindrome over {a,b}",
            ["q_push", "q_pop", "q_acc"],
            "q_push",
            ["q_acc"],
            "Z",
            [
                ("q_push", "a", "PUSH", "A", "q_push"),
                ("q_push", "b", "PUSH", "B", "q_push"),
                ("q_push", EPSILON, "SKIP", EPSILON, "q_pop"),
                ("q_pop", "a", "POP", "A", "q_pop"),
                ("q_pop", "b", "POP", "B", "q_pop"),
                ("q_pop", EPSILON, "POP", "Z", "q_acc"),
            ],
        )

    def save_machine(self):
        data = {
            "name": self.name_var.get(),
            "states": parse_csv(self.states_var.get()),
            "start": self.start_var.get(),
            "accept": parse_csv(self.accept_var.get()),
            "bottom": self.bottom_var.get(),
            "rules": [row.to_data() for row in self.rows],
        }
        filename = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON files", "*.json")]
        )
        if not filename:
            return
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        messagebox.showinfo("Saved", f"PDA saved to:\n{filename}")

    # for loading machine saved in form of JSON file
    def load_machine(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not filename:
            return
        try:
            with open(filename, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            messagebox.showerror("Load failed", str(error))
            return

        self.name_var.set(data.get("name", "Custom PDA"))
        self.states_var.set(",".join(data.get("states", [])))
        self.start_var.set(data.get("start", ""))
        self.accept_var.set(",".join(data.get("accept", [])))
        self.bottom_var.set(data.get("bottom", "Z"))
        self.clear_rules()

        if "rules" in data:
            for rule in data.get("rules", []):
                self.add_rule(
                    rule.get("from", ""),
                    rule.get("read", EPSILON),
                    rule.get("action", "PUSH"),
                    rule.get("symbol", "X"),
                    rule.get("to", ""),
                )
        else:
            self._load_old_transition_data(data.get("transitions", []))

        self.pda = None
        self.build_pda()

    def _load_old_transition_data(self, transitions):
        for transition in transitions:
            if len(transition) != 5:
                continue
            from_state, read_symbol, pop_symbol, to_state, push_symbols = transition
            if pop_symbol == EPSILON and push_symbols != EPSILON:
                self.add_rule(from_state, read_symbol, "PUSH", push_symbols, to_state)
            elif pop_symbol != EPSILON and push_symbols == EPSILON:
                self.add_rule(from_state, read_symbol, "POP", pop_symbol, to_state)
            else:
                self.add_rule(from_state, read_symbol, "SKIP", EPSILON, to_state)


if __name__ == "__main__":
    app = PDASimulatorApp()
    app.mainloop()
