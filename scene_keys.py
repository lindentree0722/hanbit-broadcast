"""Scene key bindings scoped to the two operator windows."""
import tkinter as tk
from tkinter import ttk

SCENE_KEYS = "QWER"


def bind_scenes(window, dispatch):
    for index, key in enumerate(SCENE_KEYS):
        window.bind("<KeyPress-" + key.lower() + ">",
                    lambda event, i=index: handle_scene(event, i, dispatch), add="+")
    for key in ("5", "percent"):
        window.bind("<Control-Shift-KeyPress-" + key + ">",
                    lambda event: handle_scene(event, 4, dispatch), add="+")


def handle_scene(event, index, dispatch):
    if isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text, tk.Spinbox)):
        return
    if index < 4 and event.state & 0x2000D:
        return
    dispatch(index)
    return "break"
