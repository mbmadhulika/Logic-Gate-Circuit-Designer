import tkinter as tk
from tkinter import messagebox
import math
import itertools
from collections import deque
#  GATE LOGIC
def compute_gate(gtype, inputs):
    if gtype == "AND":  return int(all(inputs))
    if gtype == "OR":   return int(any(inputs))
    if gtype == "NOT":  return int(not inputs[0])
    if gtype == "NAND": return int(not all(inputs))
    if gtype == "NOR":  return int(not any(inputs))
    if gtype == "XOR":  return int(inputs[0] ^ inputs[1])
    if gtype == "XNOR": return int(not (inputs[0] ^ inputs[1]))
    return 0
GATE_COLORS = {
    "AND": "#18CF1E", "OR":   "#2196F3", "NOT":  "#FF9800",
    "NAND":"#9C27B0", "NOR":  "#F44336", "XOR":  "#00BCD4", "XNOR":"#795548",
}
GATE_NIN = {"AND":2,"OR":2,"NOT":1,"NAND":2,"NOR":2,"XOR":2,"XNOR":2}
INPUT_NAMES = "ABCDEFGH"
# Visual constants
GW, GH  = 88, 66   # gate body width / height
PR      = 7        # port radius
IR      = 24       # input/output circle radius
BG      = "#1a1a2e"
PANEL   = "#16213e"
CANVBG  = "#0d1b2a"
GRID_C  = "#1a2a3a"
W_HIGH  = "#00e676"
W_LOW   = "#ff5252"
W_NC    = "#607d8b"
#  DATA MODELS
class Gate:
    _ctr = 0
    def __init__(self, gtype, x, y):
        self.id    = f"G{Gate._ctr}"; Gate._ctr += 1
        self.gtype = gtype
        self.x, self.y = x, y       # centre of body
        self.nin   = GATE_NIN[gtype]
        self.value = None
        self.items = []              # canvas item ids
    def iport(self, i):              # input port i absolute position
        if self.nin == 1:
            return (self.x - GW//2, self.y)
        offsets = [-GH//4, GH//4]
        return (self.x - GW//2, self.y + offsets[i])
    def oport(self):
        return (self.x + GW//2, self.y)
    def move(self, dx, dy):
        self.x += dx;  self.y += dy
class InputNode:
    _ctr = 0
    def __init__(self, x, y):
        idx = InputNode._ctr;  InputNode._ctr += 1
        self.id    = f"IN{idx}"
        self.name  = INPUT_NAMES[idx % len(INPUT_NAMES)]
        self.x, self.y = x, y
        self.value = 0
        self.items = []
    def oport(self):
        return (self.x + IR, self.y)
    def move(self, dx, dy):
        self.x += dx;  self.y += dy
class OutputNode:
    _ctr = 0
    def __init__(self, x, y):
        idx = OutputNode._ctr; OutputNode._ctr += 1
        self.id    = f"OUT{idx}"
        self.label = f"OUT{idx}"   # editable display label
        self.x, self.y = x, y
        self.value = None
        self.items = []
    def iport(self):
        return (self.x - IR, self.y)
    def move(self, dx, dy):
        self.x += dx;  self.y += dy
class Wire:
    _ctr = 0
    def __init__(self, src, dst, dport):
        self.id    = f"W{Wire._ctr}";  Wire._ctr += 1
        self.src   = src      # Gate | InputNode
        self.dst   = dst      # Gate | OutputNode
        self.dport = dport    # input port index on dst  (0 or 1)
        self.value = None
        self.items = []
#  MAIN APPLICATION
class CircuitDesigner:
    def __init__(self, root):
        self.root = root
        self.root.title("Digital Logic Circuit Designer  |  EC Dept  |  RVCE")
        self.root.geometry("1200x740")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        # State
        self.gates   = {}
        self.inputs  = {}
        self.outputs = {}   # multiple output nodes
        self.wires   = {}
        self.mode         = "SELECT"
        self.pending_gate = None
        self.wire_src     = None       # port tuple when wiring
        self.rubber       = None       # temp canvas line
        self.drag_elem    = None
        self.drag_ox = self.drag_oy = 0
        self._build_ui()
        self._draw_grid()
    #  UI CONSTRUCTION
    def _build_ui(self):
        #Title bar
        tf = tk.Frame(self.root, bg="#0f3460", pady=7)
        tf.pack(fill="x")
        tk.Label(tf, text="⚡ Digital Logic Circuit Designer",
                 font=("Courier New",18,"bold"), fg="#e94560", bg="#0f3460").pack()
        tk.Label(tf,
                 text="Build any combinational circuit  |  EC Department  |  RV College of Engineering",
                 font=("Courier New",9), fg="#a0a0c0", bg="#0f3460").pack()
        #  Main row 
        mid = tk.Frame(self.root, bg=BG)
        mid.pack(fill="both", expand=True, padx=8, pady=6)
        self._build_toolbox(mid)
        self._build_canvas(mid)
        self._build_info_panel(mid)
        #Status bar 
        self.status_var = tk.StringVar(value=
            "Mode: SELECT  |  Choose a gate from the toolbar to start building your circuit")
        tk.Label(self.root, textvariable=self.status_var,
                 font=("Courier New",9), fg="#a0c4ff", bg="#0f3460",
                 anchor="w", pady=4, padx=12).pack(fill="x", side="bottom")
    # LEFT TOOLBOX 
    def _build_toolbox(self, parent):
        tb = tk.Frame(parent, bg=PANEL, width=148)
        tb.pack(side="left", fill="y")
        tb.pack_propagate(False)
        def sec(text):
            tk.Label(tb, text=text, font=("Courier New",9,"bold"),
                     fg="#a0c4ff", bg=PANEL, pady=5).pack()
            tk.Frame(tb, bg="#2a3a55", height=1).pack(fill="x", padx=8)

        tk.Label(tb, text="TOOLBOX", font=("Courier New",11,"bold"),
                 fg="#e94560", bg=PANEL, pady=10).pack()
        #GATES
        sec("GATES")
        for g in GATE_COLORS:
            c = GATE_COLORS[g]
            row = tk.Frame(tb, bg=PANEL)
            row.pack(padx=10, pady=2, fill="x")

            # Small IEEE-style symbol icon so users recognise the
            # gate shape visually, not just by name/colour.
            icon = tk.Canvas(row, width=42, height=28, bg=PANEL,
                              highlightthickness=0, cursor="hand2")
            icon.pack(side="left", padx=(0, 4))
            self._draw_gate_icon(icon, g)
            icon.bind("<Button-1>", lambda e, g=g: self._set_mode_add_gate(g))

            tk.Button(row, text=g, font=("Courier New",9,"bold"),
                      bg=c, fg="white", relief="flat", pady=5,
                      cursor="hand2", activebackground=c,
                      command=lambda g=g: self._set_mode_add_gate(g)
                      ).pack(side="left", fill="x", expand=True)
        #NODES
        tk.Label(tb, text="", bg=PANEL).pack()
        sec("NODES")
        tk.Button(tb, text="+ Input", font=("Courier New",10,"bold"),
                  bg="#37474f", fg="white", relief="flat", width=10, pady=5,
                  cursor="hand2",
                  command=self._set_mode_add_input).pack(padx=10, pady=2)
        tk.Button(tb, text="+ Output", font=("Courier New",10,"bold"),
                  bg="#4a148c", fg="white", relief="flat", width=10, pady=5,
                  cursor="hand2",
                  command=self._set_mode_add_output).pack(padx=10, pady=2)
        #  TOOLS 
        tk.Label(tb, text="", bg=PANEL).pack()
        sec("TOOLS")
        tk.Button(tb, text="🔗 Connect", font=("Courier New",10,"bold"),
                  bg="#01579b", fg="white", relief="flat", width=10, pady=5,
                  cursor="hand2",
                  command=self._set_mode_connect).pack(padx=10, pady=2)
        tk.Button(tb, text="↖ Select", font=("Courier New",10,"bold"),
                  bg="#2e7d32", fg="white", relief="flat", width=10, pady=5,
                  cursor="hand2",
                  command=self._set_mode_select).pack(padx=10, pady=2)
        tk.Button(tb, text="🗑 Clear All", font=("Courier New",10,"bold"),
                  bg="#b71c1c", fg="white", relief="flat", width=10, pady=5,
                  cursor="hand2",
                  command=self._clear_all).pack(padx=10, pady=2)
        #  EXAMPLES 
        tk.Label(tb, text="", bg=PANEL).pack()
        sec("EXAMPLES")
        for label, fn in [
            ("Half Adder",    self._example_half_adder),
            ("3-Input AND",   self._example_3and),
            ("XOR NOT Chain", self._example_xor_not),
        ]:
            tk.Button(tb, text=label, font=("Courier New",8),
                      bg="#263238", fg="#a0c4ff", relief="flat", width=12, pady=4,
                      cursor="hand2", wraplength=110, justify="center",
                      command=fn).pack(padx=6, pady=2)
        # HELP TEXT 
        tk.Label(tb, text="", bg=PANEL).pack()
        help_txt = (
            "HOW TO BUILD:\n\n"
            "1. Click a gate\n"
            "   to place it\n\n"
            "2. Add inputs\n"
            "   & output\n\n"
            "3. Click Connect\n"
            "   → click OUT\n"
            "   port of gate\n"
            "   → click IN\n"
            "   port of next\n\n"
            "4. Click input\n"
            "   circles to\n"
            "   toggle 0/1\n\n"
            "5. Right-click\n"
            "   to delete"
        )
        tk.Label(tb, text=help_txt, font=("Courier New",7),
                 fg="#607d8b", bg=PANEL, justify="left", padx=8).pack()
    #  GATE ICON (small IEEE-style symbol shown in the toolbox)
    def _draw_gate_icon(self, cv, gtype):
        cv.delete("all")
        oc = "white"          # outline colour
        lw = 2                # line width
        has_bubble = gtype in ("NAND", "NOR", "XNOR")
        is_and_fam = gtype in ("AND", "NAND")
        is_or_fam  = gtype in ("OR", "NOR", "XOR", "XNOR")
        if gtype == "NOT":
            # Triangle pointing right + small output bubble
            cv.create_polygon(6, 4, 6, 24, 30, 14,
                               outline=oc, fill="", width=lw)
            cv.create_oval(30, 10, 38, 18, outline=oc, width=lw)
            cv.create_line(2, 14, 6, 14, fill=oc, width=lw)    # input stub
            cv.create_line(38, 14, 42, 14, fill=oc, width=lw)  # output stub
            return
        if is_and_fam:
            # D-shape: rectangle with a rounded (semicircular) right edge
            cv.create_line(6, 4, 6, 24, fill=oc, width=lw)          # left edge
            cv.create_line(6, 4, 22, 4, fill=oc, width=lw)          # top edge
            cv.create_line(6, 24, 22, 24, fill=oc, width=lw)        # bottom edge
            cv.create_arc(10, 4, 34, 24, start=-90, extent=180,
                           style="arc", outline=oc, width=lw)       # curved right
            cv.create_line(2, 9, 6, 9, fill=oc, width=lw)           # input stub 1
            cv.create_line(2, 19, 6, 19, fill=oc, width=lw)         # input stub 2
            out_x = 34
        elif is_or_fam:
            # Curved-back, pointed-front OR/NOR/XOR/XNOR body
            pts = [6, 4, 16, 4, 26, 8, 32, 14, 26, 20, 16, 24, 6, 24, 10, 14]
            cv.create_polygon(pts, outline=oc, fill="", width=lw, smooth=True)
            if gtype in ("XOR", "XNOR"):
                # extra curved line just behind the input edge
                cv.create_line(3, 4, 7, 14, 3, 24, fill=oc, width=lw, smooth=True)
                in_x = 2
            else:
                in_x = 4
            cv.create_line(in_x, 9, 8, 9, fill=oc, width=lw)
            cv.create_line(in_x, 19, 8, 19, fill=oc, width=lw)
            out_x = 32
        if has_bubble:
            cv.create_oval(out_x, 10, out_x + 8, 18, outline=oc, width=lw)
            cv.create_line(out_x + 8, 14, 42, 14, fill=oc, width=lw)
        else:
            cv.create_line(out_x, 14, 42, 14, fill=oc, width=lw)
    # CANVAS 
    def _build_canvas(self, parent):
        cf = tk.Frame(parent, bg=CANVBG, bd=2, relief="sunken")
        cf.pack(side="left", fill="both", expand=True, padx=6)
        self.canvas = tk.Canvas(cf, bg=CANVBG, highlightthickness=0,
                                cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>",        self._on_click)
        self.canvas.bind("<B1-Motion>",       self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>",          self._on_motion)
        self.canvas.bind("<Button-3>",        self._on_rclick)
        self.canvas.bind("<Configure>",       lambda e: self._draw_grid())
    #  RIGHT INFO PANEL
    def _build_info_panel(self, parent):
        rp = tk.Frame(parent, bg=PANEL, width=210)
        rp.pack(side="right", fill="y")
        rp.pack_propagate(False)
        tk.Label(rp, text="CIRCUIT INFO", font=("Courier New",11,"bold"),
                 fg="#e94560", bg=PANEL, pady=10).pack()
        tk.Frame(rp, bg="#e94560", height=1).pack(fill="x", padx=10)
        #Output display
        tk.Label(rp, text="OUTPUTS", font=("Courier New",10,"bold"),
                 fg="#a0c4ff", bg=PANEL, pady=6).pack()
        self.out_frame = tk.Frame(rp, bg=PANEL)
        self.out_frame.pack(fill="x", padx=6)
        self.out_sub = tk.Label(rp, text="No output node yet",
                                font=("Courier New",9), fg="#607d8b", bg=PANEL)
        self.out_sub.pack(pady=(0,4))
        tk.Frame(rp, bg="#2a3a55", height=1).pack(fill="x", padx=10, pady=4)
        #  Truth table 
        tk.Label(rp, text="TRUTH TABLE", font=("Courier New",10,"bold"),
                 fg="#a0c4ff", bg=PANEL, pady=6).pack()
        self.tt_frame = tk.Frame(rp, bg=PANEL)
        self.tt_frame.pack(fill="x", padx=8)
        tk.Frame(rp, bg="#2a3a55", height=1).pack(fill="x", padx=10, pady=6)
        #Expression
        tk.Label(rp, text="BOOLEAN EXPRESSION", font=("Courier New",9,"bold"),
                 fg="#a0c4ff", bg=PANEL).pack()
        self.expr_lbl = tk.Label(rp, text="—", font=("Courier New",8),
                                  fg="#ffd700", bg=PANEL,
                                  wraplength=190, justify="center")
        self.expr_lbl.pack(pady=4, padx=8)
        tk.Frame(rp, bg="#2a3a55", height=1).pack(fill="x", padx=10, pady=4)
        #Stats
        self.stats_lbl = tk.Label(rp,
            text="Gates:  0\nInputs: 0\nWires:  0",
            font=("Courier New",9), fg="#607d8b", bg=PANEL, justify="left")
        self.stats_lbl.pack(pady=4, padx=14, anchor="w")
        #Evaluate button
        tk.Button(rp, text="▶  EVALUATE",
                  font=("Courier New",11,"bold"),
                  bg="#e94560", fg="white", relief="flat", pady=8,
                  cursor="hand2",
                  command=self.evaluate).pack(fill="x", padx=10, pady=8)
    #  GRID
    def _draw_grid(self):
        self.canvas.delete("grid")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        step = 30
        for x in range(0, w, step):
            self.canvas.create_line(x, 0, x, h, fill=GRID_C, tags="grid")
        for y in range(0, h, step):
            self.canvas.create_line(0, y, w, y, fill=GRID_C, tags="grid")
        self.canvas.tag_lower("grid")
    #  MODE MANAGEMENT
    def _set_mode_add_gate(self, gtype):
        self.mode = "ADD_GATE"
        self.pending_gate = gtype
        self._clear_rubber()
        self.wire_src = None
        self.status_var.set(
            f"Mode: ADD GATE [{gtype}]  |  Click anywhere on the canvas to place the gate")
    def _set_mode_add_input(self):
        self.mode = "ADD_INPUT"
        self._clear_rubber()
        self.wire_src = None
        self.status_var.set(
            "Mode: ADD INPUT  |  Click on the canvas to place an input node")
    def _set_mode_add_output(self):
        self.mode = "ADD_OUTPUT"
        self._clear_rubber()
        self.wire_src = None
        self.status_var.set(
            "Mode: ADD OUTPUT  |  Click on the canvas to place an output node (you can add multiple)")
    def _set_mode_connect(self):
        self.mode = "CONNECT"
        self.wire_src = None
        self._clear_rubber()
        self.status_var.set(
            "Mode: CONNECT  |  Step 1: Click the OUTPUT port (right circle) of a gate or input")
    def _set_mode_select(self):
        self.mode = "SELECT"
        self.wire_src = None
        self._clear_rubber()
        self.status_var.set(
            "Mode: SELECT  |  Drag to move  |  Click inputs to toggle 0/1  |  Right-click to delete")
    def _clear_rubber(self):
        if self.rubber:
            self.canvas.delete(self.rubber)
            self.rubber = None
    #  CANVAS EVENTS
    def _on_click(self, e):
        x, y = e.x, e.y
        if   self.mode == "ADD_GATE":   self._do_place_gate(x, y)
        elif self.mode == "ADD_INPUT":  self._do_place_input(x, y)
        elif self.mode == "ADD_OUTPUT": self._do_place_output(x, y)
        elif self.mode == "CONNECT":    self._do_connect_click(x, y)
        elif self.mode == "SELECT":     self._do_select_click(x, y)
    def _on_drag(self, e):
        if self.mode == "SELECT" and self.drag_elem:
            dx, dy = e.x - self.drag_ox, e.y - self.drag_oy
            self.drag_elem.move(dx, dy)
            self.drag_ox, self.drag_oy = e.x, e.y
            self._redraw_elem(self.drag_elem)
            self._redraw_all_wires()
        elif self.mode == "CONNECT" and self.wire_src:
            self._update_rubber(e.x, e.y)
    def _on_release(self, e):
        if self.mode == "SELECT" and self.drag_elem:
            self.drag_elem = None
            self.evaluate()
    def _on_motion(self, e):
        if self.mode == "CONNECT" and self.wire_src:
            self._update_rubber(e.x, e.y)
    def _on_rclick(self, e):
        # Check wire first
        w = self._wire_near(e.x, e.y)
        if w:
            self._delete_wire(w.id)
            self.evaluate()
            return
        elem = self._elem_at(e.x, e.y)
        if elem:
            self._delete_element(elem)
    def _update_rubber(self, tx, ty):
        self._clear_rubber()
        if self.wire_src:
            sx, sy = self._port_pos(self.wire_src)
            self.rubber = self.canvas.create_line(
                sx, sy, tx, ty,
                fill="#ffd700", width=2, dash=(7, 4), tags="rubber")
    #  CLICK HANDLERS
    def _do_select_click(self, x, y):
        # Toggle input node?
        for inp in self.inputs.values():
            if math.dist((x, y), (inp.x, inp.y)) <= IR:
                inp.value = 1 - inp.value
                self._draw_input(inp)
                self.evaluate()
                return
        # Start drag?
        elem = self._elem_at(x, y)
        if elem:
            self.drag_elem = elem
            self.drag_ox, self.drag_oy = x, y
    def _do_place_gate(self, x, y):
        g = Gate(self.pending_gate, x, y)
        self.gates[g.id] = g
        self._draw_gate(g)
        self._set_mode_select()
        self._update_stats()
        self.evaluate()
    def _do_place_input(self, x, y):
        if len(self.inputs) >= 8:
            messagebox.showinfo("Limit", "Maximum 8 inputs allowed.")
            return
        inp = InputNode(x, y)
        self.inputs[inp.id] = inp
        self._draw_input(inp)
        self._set_mode_select()
        self._update_stats()
        self.evaluate()
    def _do_place_output(self, x, y):
        out = OutputNode(x, y)
        # Prompt user to name the output (e.g. SUM, CARRY)
        label = self._ask_output_label(out.id)
        out.label = label
        self.outputs[out.id] = out
        self._draw_output(out)
        self._set_mode_select()
        self._update_stats()
        self.evaluate()
    def _ask_output_label(self, default_id):
        """Show a simple dialog to let the user name the output."""
        import tkinter.simpledialog as sd
        name = sd.askstring(
            "Name Output",
            f"Enter a label for this output\n(e.g. SUM, CARRY, OUT, F):",
            initialvalue=default_id,
            parent=self.root
        )
        return name.strip() if name and name.strip() else default_id
    def _do_connect_click(self, x, y):
        if self.wire_src is None:
            # Looking for output port
            port = self._find_output_port(x, y)
            if port:
                self.wire_src = port
                self.status_var.set(
                    "CONNECT  |  Step 2: Click the INPUT port (left circle) of a gate or the output node")
            else:
                self.status_var.set(
                    "CONNECT  |  Click the OUTPUT port (right circle) of a gate or input node  — try again")
        else:
            # Looking for input port
            port = self._find_input_port(x, y)
            if port:
                self._create_wire(self.wire_src, port)
                self._clear_rubber()
                self.wire_src = None
                self.status_var.set(
                    "CONNECT  |  Wire added ✓  |  Click another output port or press 'Select' to move elements")
                self.evaluate()
            else:
                # Maybe re-selecting a different source
                op = self._find_output_port(x, y)
                if op:
                    self.wire_src = op
                    self.status_var.set(
                        "CONNECT  |  Source changed. Now click the INPUT port of target gate.")
                else:
                    self.status_var.set(
                        "CONNECT  |  No port found near click. Try clicking closer to a port circle.")
    #  PORT DETECTION
    def _find_output_port(self, x, y):
        HIT = PR + 10
        for g in self.gates.values():
            px, py = g.oport()
            if math.dist((x, y), (px, py)) <= HIT:
                return ("gate_out", g)
        for inp in self.inputs.values():
            px, py = inp.oport()
            if math.dist((x, y), (px, py)) <= HIT:
                return ("inp_out", inp)
        return None
    def _find_input_port(self, x, y):
        HIT = PR + 10
        for g in self.gates.values():
            for i in range(g.nin):
                px, py = g.iport(i)
                if math.dist((x, y), (px, py)) <= HIT:
                    return ("gate_in", g, i)
        for out in self.outputs.values():
            px, py = out.iport()
            if math.dist((x, y), (px, py)) <= HIT:
                return ("out_in", out, 0)
        return None
    def _port_pos(self, port):
        """Return (x, y) for any port tuple."""
        ptype = port[0]
        if ptype == "gate_out":  return port[1].oport()
        if ptype == "inp_out":   return port[1].oport()
        if ptype == "gate_in":   return port[1].iport(port[2])
        if ptype == "out_in":    return port[1].iport()
        return (0, 0)
    #  ELEMENT DETECTION
    def _elem_at(self, x, y):
        for g in self.gates.values():
            if abs(x - g.x) <= GW//2 + 6 and abs(y - g.y) <= GH//2 + 6:
                return g
        for inp in self.inputs.values():
            if math.dist((x, y), (inp.x, inp.y)) <= IR + 6:
                return inp
        for out in self.outputs.values():
            if math.dist((x, y), (out.x, out.y)) <= IR + 6:
                return out
        return None
    def _wire_near(self, x, y, threshold=8):
        """Return Wire whose drawn line passes near (x,y)."""
        for w in self.wires.values():
            x1, y1 = self._src_pos(w.src)
            x2, y2 = self._dst_pos(w.dst, w.dport)
            # Simple point-to-segment distance (ignoring bezier)
            dist = self._pt_seg_dist(x, y, x1, y1, x2, y2)
            if dist <= threshold:
                return w
        return None
    @staticmethod
    def _pt_seg_dist(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        if dx == dy == 0:
            return math.dist((px, py), (ax, ay))
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy) / (dx*dx + dy*dy)))
        return math.dist((px, py), (ax + t*dx, ay + t*dy))
    #  DRAWING: GATES
    def _draw_gate(self, g):
        for it in g.items: self.canvas.delete(it)
        g.items = []
        clr = GATE_COLORS[g.gtype]
        x, y = g.x, g.y
        # Body
        g.items.append(self.canvas.create_rectangle(
            x-GW//2, y-GH//2, x+GW//2, y+GH//2,
            fill=clr, outline="white", width=2))
        # Gate name
        g.items.append(self.canvas.create_text(
            x, y, text=g.gtype,
            font=("Courier New",11,"bold"), fill="white"))
        # Input ports
        for i in range(g.nin):
            px, py = g.iport(i)
            ic = W_NC
            g.items.append(self.canvas.create_oval(
                px-PR, py-PR, px+PR, py+PR,
                fill="#0d1b2a", outline=ic, width=2))
        # Output port
        ox, oy = g.oport()
        oc = W_HIGH if g.value == 1 else (W_LOW if g.value == 0 else W_NC)
        g.items.append(self.canvas.create_oval(
            ox-PR, oy-PR, ox+PR, oy+PR,
            fill="#0d1b2a", outline=oc, width=2))
        # Value under gate
        vs = "?" if g.value is None else str(g.value)
        vc = W_HIGH if g.value==1 else (W_LOW if g.value==0 else "#607d8b")
        g.items.append(self.canvas.create_text(
            x, y + GH//2 + 13, text=f"out={vs}",
            font=("Courier New",8,"bold"), fill=vc))
    #  DRAWING: INPUT NODE
    def _draw_input(self, inp):
        for it in inp.items: self.canvas.delete(it)
        inp.items = []
        v   = inp.value
        clr = W_HIGH if v else W_LOW
        bg  = "#1b5e20" if v else "#b71c1c"
        x, y = inp.x, inp.y
        inp.items.append(self.canvas.create_oval(
            x-IR, y-IR, x+IR, y+IR, fill=bg, outline=clr, width=3))
        inp.items.append(self.canvas.create_text(
            x, y-6, text=inp.name,
            font=("Courier New",12,"bold"), fill="white"))
        inp.items.append(self.canvas.create_text(
            x, y+7, text=str(v),
            font=("Courier New",10,"bold"), fill=clr))
        # Output port
        px, py = inp.oport()
        inp.items.append(self.canvas.create_oval(
            px-PR, py-PR, px+PR, py+PR, fill=bg, outline=clr, width=2))
    #  DRAWING: OUTPUT NODE
    def _draw_output(self, out):
        for it in out.items: self.canvas.delete(it)
        out.items = []
        v   = out.value
        clr = W_HIGH if v==1 else (W_LOW if v==0 else "#607d8b")
        bg  = "#1b5e20" if v==1 else ("#b71c1c" if v==0 else "#37474f")
        x, y = out.x, out.y
        out.items.append(self.canvas.create_oval(
            x-IR, y-IR, x+IR, y+IR, fill=bg, outline=clr, width=3))
        # Show user label (e.g. SUM, CARRY) instead of generic OUT
        lbl = out.label if hasattr(out, "label") else out.id
        out.items.append(self.canvas.create_text(
            x, y-7, text=lbl,
            font=("Courier New",8,"bold"), fill="white"))
        vs = "?" if v is None else str(v)
        out.items.append(self.canvas.create_text(
            x, y+7, text=vs,
            font=("Courier New",13,"bold"), fill=clr))
        # Input port
        px, py = out.iport()
        out.items.append(self.canvas.create_oval(
            px-PR, py-PR, px+PR, py+PR,
            fill=bg, outline="#a0c4ff", width=2))
    def _redraw_elem(self, elem):
        if isinstance(elem, Gate):        self._draw_gate(elem)
        elif isinstance(elem, InputNode): self._draw_input(elem)
        elif isinstance(elem, OutputNode):self._draw_output(elem)
    #  DRAWING: WIRES
    def _src_pos(self, src):
        return src.oport() if isinstance(src, (Gate, InputNode)) else (0,0)
    def _dst_pos(self, dst, dport):
        if isinstance(dst, Gate):        return dst.iport(dport)
        if isinstance(dst, OutputNode):  return dst.iport()
        return (0, 0)
    def _draw_wire(self, w):
        for it in w.items: self.canvas.delete(it)
        w.items = []
        x1, y1 = self._src_pos(w.src)
        x2, y2 = self._dst_pos(w.dst, w.dport)
        v    = w.value
        clr  = W_HIGH if v==1 else (W_LOW if v==0 else W_NC)
        width= 3
        # Smooth bezier-like route
        cx1 = x1 + abs(x2 - x1) * 0.45
        cx2 = x2 - abs(x2 - x1) * 0.45
        w.items.append(self.canvas.create_line(
            x1, y1, cx1, y1, cx2, y2, x2, y2,
            fill=clr, width=width, smooth=True))
        # Value badge on wire
        if v is not None:
            mx, my = (x1+x2)//2, (y1+y2)//2
            w.items.append(self.canvas.create_oval(
                mx-9, my-9, mx+9, my+9, fill="#0d1b2a", outline=clr, width=1))
            w.items.append(self.canvas.create_text(
                mx, my, text=str(v),
                font=("Courier New",8,"bold"), fill=clr))
    def _redraw_all_wires(self):
        for w in self.wires.values():
            self._draw_wire(w)
    #  CREATE / DELETE WIRE
    def _create_wire(self, src_port, dst_port):
        src_elem = src_port[1]
        dst_elem = dst_port[1]
        dport_i  = dst_port[2]
        if src_elem is dst_elem:
            messagebox.showwarning("Invalid", "Cannot connect a gate to itself.")
            return
        # Check destination port already occupied
        for w in self.wires.values():
            if w.dst is dst_elem and w.dport == dport_i:
                messagebox.showwarning(
                    "Port Occupied",
                    "That input port is already wired.\n"
                    "Right-click the existing wire to delete it first.")
                return
        wire = Wire(src_elem, dst_elem, dport_i)
        self.wires[wire.id] = wire
        self._draw_wire(wire)
        self._update_stats()
    def _delete_wire(self, wid):
        if wid in self.wires:
            for it in self.wires[wid].items:
                self.canvas.delete(it)
            del self.wires[wid]
        self._update_stats()
    #  DELETE ELEMENT
    def _delete_element(self, elem):
        # Delete all wires connected to this element
        dead = [wid for wid, w in self.wires.items()
                if w.src is elem or w.dst is elem]
        for wid in dead:
            self._delete_wire(wid)
        for it in elem.items:
            self.canvas.delete(it)
        if isinstance(elem, Gate):
            del self.gates[elem.id]
        elif isinstance(elem, InputNode):
            del self.inputs[elem.id]
        elif isinstance(elem, OutputNode):
            del self.outputs[elem.id]
        self._update_stats()
        self.evaluate()
    def _clear_all(self):
        if not messagebox.askyesno("Clear All", "Delete the entire circuit?"):
            return
        self.canvas.delete("all")
        self.gates.clear()
        self.inputs.clear()
        self.outputs.clear()
        self.wires.clear()
        Gate._ctr = InputNode._ctr = Wire._ctr = OutputNode._ctr = 0
        self._draw_grid()
        self._update_stats()
        self._refresh_output_display()
        self.tt_frame and [w.destroy() for w in self.tt_frame.winfo_children()]
        self.expr_lbl.config(text="—")
    #  CIRCUIT EVALUATION
    def evaluate(self):
        """Evaluate all gate values using iterative relaxation."""
        # Reset
        for g in self.gates.values(): g.value = None
        for w in self.wires.values(): w.value = None
        for out in self.outputs.values(): out.value = None
        # Build wire lookup: (id(dst_element), port_index) -> Wire
        wmap = {}
        for w in self.wires.values():
            wmap[(id(w.dst), w.dport)] = w
        def val_of(elem):
            if isinstance(elem, InputNode): return elem.value
            return elem.value   # Gate or OutputNode
        # Iterative relaxation
        changed = True
        itr = 0
        while changed and itr < len(self.gates) + 5:
            changed = False
            itr += 1
            for g in self.gates.values():
                if g.value is not None:
                    continue
                input_vals, ready = [], True
                for i in range(g.nin):
                    key = (id(g), i)
                    if key in wmap:
                        sv = val_of(wmap[key].src)
                        if sv is None: ready = False; break
                        input_vals.append(sv)
                    else:
                        input_vals.append(0)   # unconnected port → 0
                if ready:
                    g.value  = compute_gate(g.gtype, input_vals)
                    changed  = True
        # Propagate wire values
        for w in self.wires.values():
            w.value = val_of(w.src)
        # Output nodes
        for out in self.outputs.values():
            key = (id(out), 0)
            if key in wmap:
                out.value = val_of(wmap[key].src)
        # Redraw everything
        for g  in self.gates.values(): self._draw_gate(g)
        for inp in self.inputs.values(): self._draw_input(inp)
        for out in self.outputs.values(): self._draw_output(out)
        self._redraw_all_wires()
        self.canvas.tag_lower("grid")
        self._refresh_output_display()
        self._refresh_truth_table()
        self._refresh_expression()
    # Silent evaluate (for truth table, no redraw)
    def _eval_silent(self):
        wmap = {}
        for w in self.wires.values():
            wmap[(id(w.dst), w.dport)] = w
        for g in self.gates.values(): g.value = None
        for out in self.outputs.values(): out.value = None
        def val_of(elem):
            if isinstance(elem, InputNode): return elem.value
            return elem.value
        changed = True; itr = 0
        while changed and itr < 60:
            changed = False; itr += 1
            for g in self.gates.values():
                if g.value is not None: continue
                iv, ready = [], True
                for i in range(g.nin):
                    k = (id(g), i)
                    if k in wmap:
                        sv = val_of(wmap[k].src)
                        if sv is None: ready = False; break
                        iv.append(sv)
                    else:
                        iv.append(0)
                if ready:
                    g.value = compute_gate(g.gtype, iv)
                    changed = True
        for out in self.outputs.values():
            k = (id(out), 0)
            if k in wmap:
                out.value = val_of(wmap[k].src)
    #  RIGHT-PANEL UPDATES
    def _refresh_output_display(self):
        for w in self.out_frame.winfo_children():
            w.destroy()
        if not self.outputs:
            self.out_sub.config(text="No output node yet", fg="#607d8b")
            return
        self.out_sub.config(text="")
        for out in sorted(self.outputs.values(), key=lambda o: o.label):
            v   = out.value
            clr = W_HIGH if v==1 else (W_LOW if v==0 else "#607d8b")
            vs  = str(v) if v is not None else "?"
            row = tk.Frame(self.out_frame, bg=PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=out.label+":", font=("Courier New",9,"bold"),
                     fg="#a0c4ff", bg=PANEL, width=7, anchor="e").pack(side="left")
            tk.Label(row, text=vs, font=("Courier New",14,"bold"),
                     fg=clr, bg=PANEL, width=3).pack(side="left")
            state = ("HIGH ✓" if v==1 else "LOW ✗") if v is not None else "—"
            tk.Label(row, text=state, font=("Courier New",8),
                     fg=clr, bg=PANEL).pack(side="left")
    def _refresh_truth_table(self):
        for w in self.tt_frame.winfo_children():
            w.destroy()
        inps = sorted(self.inputs.values(), key=lambda i: i.name)
        outs = sorted(self.outputs.values(), key=lambda o: o.label)
        if not inps or not outs:
            tk.Label(self.tt_frame, text="Add inputs & output\nto see truth table",
                     font=("Courier New",8), fg="#607d8b", bg=PANEL).pack()
            return
        if len(inps) > 4:
            tk.Label(self.tt_frame, text="Truth table shown\nfor ≤ 4 inputs only",
                     font=("Courier New",8), fg="#607d8b", bg=PANEL).pack()
            return
        n = len(inps)
        saved = {inp.id: inp.value for inp in inps}
        cur   = tuple(inp.value for inp in inps)
        out_labels = [o.label for o in outs]
        headers = [inp.name for inp in inps] + out_labels
        out_colors = ["#4CAF50","#2196F3","#FF9800","#9C27B0","#00BCD4","#F44336"]
        for c, h in enumerate(headers):
            is_out = c >= len(inps)
            hbg = out_colors[(c - len(inps)) % len(out_colors)] if is_out else "#0f3460"
            tk.Label(self.tt_frame, text=h, font=("Courier New",9,"bold"),
                     fg="white", bg=hbg, width=4, pady=3, relief="flat"
                     ).grid(row=0, column=c, padx=1, pady=1)
        for ri, combo in enumerate(itertools.product([0, 1], repeat=n)):
            for i, inp in enumerate(inps):
                inp.value = combo[i]
            self._eval_silent()
            is_cur = (combo == cur)
            rbg    = "#0f3460" if is_cur else ("#12213a" if ri%2==0 else "#1a2e45")
            out_vals = [o.value if o.value is not None else "?" for o in outs]
            row = list(combo) + out_vals
            for c, val in enumerate(row):
                vc = (W_HIGH if val==1 else W_LOW) if val in (0,1) else "#ffd700"
                if is_cur: vc = "white"
                tk.Label(self.tt_frame, text=str(val),
                         font=("Courier New",9,"bold"),
                         fg=vc, bg=rbg, width=4, pady=2, relief="flat"
                         ).grid(row=ri+1, column=c, padx=1, pady=1)
        # Restore
        for inp in inps: inp.value = saved[inp.id]
        self._eval_silent()
    def _refresh_expression(self):
        if not self.outputs:
            self.expr_lbl.config(text="—"); return
        wmap = {}
        for w in self.wires.values():
            wmap[(id(w.dst), w.dport)] = w
        def expr_of(node, depth=0):
            """Build a proper Boolean expression string."""
            if depth > 20: return "..."
            if isinstance(node, InputNode):
                return node.name
            if isinstance(node, Gate):
                parts = []
                for i in range(node.nin):
                    k = (id(node), i)
                    sub = expr_of(wmap[k].src, depth+1) if k in wmap else "0"
                    parts.append(sub)
                gtype = node.gtype
                def needs_parens(s):
                    # Add parens if sub-expression contains operators
                    return any(op in s for op in ["+", "·", "⊕", "⊙"])
                def wrap(s):
                    return f"({s})" if needs_parens(s) else s
                if gtype == "NOT":
                    inner = parts[0]
                    # Single variable → use prime notation: A'
                    if len(inner) <= 2 and "'" not in inner and inner not in ("0","1"):
                        return f"{inner}'"
                    return f"({inner})'"
                elif gtype == "AND":
                    a, b = wrap(parts[0]), wrap(parts[1])
                    return f"{a}·{b}"
                elif gtype == "OR":
                    a, b = parts[0], parts[1]
                    return f"{a}+{b}"
                elif gtype == "NAND":
                    a, b = wrap(parts[0]), wrap(parts[1])
                    return f"({a}·{b})'"
                elif gtype == "NOR":
                    a, b = parts[0], parts[1]
                    return f"({a}+{b})'"
                elif gtype == "XOR":
                    a, b = parts[0], parts[1]
                    return f"{a}⊕{b}"
                elif gtype == "XNOR":
                    a, b = parts[0], parts[1]
                    return f"({a}⊕{b})'"
            return "?"
        lines = []
        for out in sorted(self.outputs.values(), key=lambda o: o.label):
            k = (id(out), 0)
            if k in wmap:
                try:
                    ex = expr_of(wmap[k].src)
                    lines.append(f"{out.label} = {ex}")
                except Exception:
                    lines.append(f"{out.label} = (complex)")
            else:
                lines.append(f"{out.label} = —")
        self.expr_lbl.config(text="\n".join(lines))
    def _update_stats(self):
        self.stats_lbl.config(
            text=f"Gates:   {len(self.gates)}\n"
                 f"Inputs:  {len(self.inputs)}\n"
                 f"Outputs: {len(self.outputs)}\n"
                 f"Wires:   {len(self.wires)}")
    #  PRESET EXAMPLE CIRCUITS
    def _example_half_adder(self):
        """Half adder: SUM = A XOR B,  CARRY = A AND B"""
        if not messagebox.askyesno("Load Example",
                                   "Load Half Adder circuit?\n"
                                   "(A XOR B = SUM,  A AND B = CARRY)\n\n"
                                   "Both SUM and CARRY outputs will be shown.\n"
                                   "This will clear the current circuit."):
            return
        self._clear_all()
        # Place inputs
        InputNode._ctr = 0
        a = InputNode(130, 260); a.value = 0
        b = InputNode(130, 380); b.value = 0
        self.inputs[a.id] = a
        self.inputs[b.id] = b
        self._draw_input(a)
        self._draw_input(b)
        # XOR gate (sum)
        xg = Gate("XOR", 380, 280); self.gates[xg.id] = xg; self._draw_gate(xg)
        # AND gate (carry)
        ag = Gate("AND", 380, 400); self.gates[ag.id] = ag; self._draw_gate(ag)
        # Two output nodes — SUM and CARRY
        OutputNode._ctr = 0
        sum_out = OutputNode(590, 280); sum_out.label = "SUM"
        carry_out = OutputNode(590, 400); carry_out.label = "CARRY"
        self.outputs[sum_out.id]   = sum_out
        self.outputs[carry_out.id] = carry_out
        self._draw_output(sum_out)
        self._draw_output(carry_out)
        # Wires
        def wire(s, d, dp):
            w = Wire(s, d, dp); self.wires[w.id] = w; self._draw_wire(w)
        wire(a, xg, 0); wire(b, xg, 1)
        wire(a, ag, 0); wire(b, ag, 1)
        wire(xg, sum_out, 0)
        wire(ag, carry_out, 0)
        self._update_stats()
        self.evaluate()
    def _example_3and(self):
        if not messagebox.askyesno("Load Example",
                                   "Load 3-Input AND circuit?\n"
                                   "Output = (A AND B) AND C\n\n"
                                   "This will clear the current circuit."):
            return
        self._clear_all()
        InputNode._ctr = 0
        a = InputNode(110, 230); a.value=0; self.inputs[a.id]=a; self._draw_input(a)
        b = InputNode(110, 330); b.value=0; self.inputs[b.id]=b; self._draw_input(b)
        c = InputNode(110, 430); c.value=0; self.inputs[c.id]=c; self._draw_input(c)
        g1 = Gate("AND", 350, 280); self.gates[g1.id]=g1; self._draw_gate(g1)
        g2 = Gate("AND", 550, 360); self.gates[g2.id]=g2; self._draw_gate(g2)
        OutputNode._ctr = 0
        out = OutputNode(720, 360); out.label = "OUT"
        self.outputs[out.id] = out; self._draw_output(out)
        def wire(s, d, dp):
            w = Wire(s,d,dp); self.wires[w.id]=w; self._draw_wire(w)
        wire(a, g1, 0); wire(b, g1, 1)
        wire(g1, g2, 0); wire(c, g2, 1)
        wire(g2, out, 0)
        self._update_stats(); self.evaluate()
    def _example_xor_not(self):
        """XOR output fed into NOT: OUT = NOT(A XOR B)  ≡  XNOR"""
        if not messagebox.askyesno("Load Example",
                                   "Load XOR → NOT chain?\n"
                                   "OUT = NOT(A XOR B)  (same as XNOR)\n\n"
                                   "This will clear the current circuit."):
            return
        self._clear_all()
        InputNode._ctr = 0
        a = InputNode(110, 270); a.value=0; self.inputs[a.id]=a; self._draw_input(a)
        b = InputNode(110, 370); b.value=0; self.inputs[b.id]=b; self._draw_input(b)
        xg = Gate("XOR", 340, 320); self.gates[xg.id]=xg; self._draw_gate(xg)
        ng = Gate("NOT", 540, 320); self.gates[ng.id]=ng; self._draw_gate(ng)
        OutputNode._ctr = 0
        out = OutputNode(700, 320); out.label = "OUT"
        self.outputs[out.id] = out; self._draw_output(out)
        def wire(s, d, dp):
            w = Wire(s,d,dp); self.wires[w.id]=w; self._draw_wire(w)
        wire(a, xg, 0); wire(b, xg, 1)
        wire(xg, ng, 0)
        wire(ng, out, 0)
        self._update_stats(); self.evaluate()
#  ENTRY POINT
if __name__ == "__main__":
    root = tk.Tk()
    app  = CircuitDesigner(root)
    root.mainloop()