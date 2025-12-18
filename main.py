import tkinter as tk
from gui import ParallelSearchGUI

def main():
    root = tk.Tk()
    app = ParallelSearchGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
