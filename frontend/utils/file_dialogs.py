from pathlib import Path

from utils.scenario_io import SCENARIOS_DIR
import pygame
import tkinter as tk
from tkinter import filedialog

def ask_open_json_path(initial_dir=None):
    """Open a file picker to choose the JSON scenario"""

    start_dir = str(initial_dir or SCENARIOS_DIR)
    Path(start_dir).mkdir(parents=True, exist_ok=True)
    was_fullscreen = bool(pygame.display.get_surface() and (pygame.display.get_surface().get_flags() & pygame.FULLSCREEN))
    if was_fullscreen:
        pygame.display.iconify()

    root = tk.Tk() #Empty tkinter window
    root.withdraw() #Hides the empty tkinter window
    root.attributes("-topmost", True) #Puts the file selection window on top of everything
    try:
        selected = filedialog.askopenfilename(
            parent=root,
            title="Seleccionar escenario JSON",
            initialdir=start_dir,
            filetypes=[("Archivos JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
    finally:
        #Destroys the tkinter window even if there was an error in the execution
        root.destroy()

    return selected or None


def ask_save_json_path(initial_dir=None, default_name="escenario.json"):
    """Open a file picker to choose where to save the JSON scenario"""
    start_dir = str(initial_dir or SCENARIOS_DIR)
    Path(start_dir).mkdir(parents=True, exist_ok=True)
    was_fullscreen = bool(pygame.display.get_surface() and (pygame.display.get_surface().get_flags() & pygame.FULLSCREEN))
    if was_fullscreen:
        pygame.display.iconify()

    root = tk.Tk() #Creates an empty Tkinter window
    root.withdraw() #Hides the empty tkinter window
    root.attributes("-topmost", True) #Makes the file selection window be on top of everything
    try:
        selected = filedialog.asksaveasfilename(
            parent=root,
            title="Guardar escenario JSON",
            initialdir=start_dir,
            initialfile=default_name,
            defaultextension=".json",
            filetypes=[("Archivos JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
    finally:
        #Destroys the tkinter window even if there was an execution error
        root.destroy()

    return selected or None
