import tkinter as tk


class ChartCanvas(tk.Canvas):
    """Custom canvas for drawing bar charts"""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.config(bg='white', highlightthickness=0)

    def draw_bar_chart(self, labels, values, title="", max_value=None):
        """Draw a bar chart with given labels and values"""
        self.delete("all")

        if not values:
            return

        width = self.winfo_width() - 40
        height = self.winfo_height() - 60

        if width <= 0 or height <= 0:
            return

        # Calculate dimensions
        bar_width = (width - 50) / len(values)
        if max_value is None:
            max_value = max(values) * 1.2  # 20% padding

        scale = height / max_value if max_value > 0 else 1

        # Draw title
        self.create_text(width/2, 15, text=title, font=("Arial", 12, "bold"), fill="#333")

        # Draw axes
        self.create_line(40, height, width, height, fill="#666", width=2)  # X-axis
        self.create_line(40, 0, 40, height, fill="#666", width=2)  # Y-axis

        # Draw bars and labels
        for i, (label, value) in enumerate(zip(labels, values)):
            x1 = 50 + i * bar_width
            x2 = x1 + bar_width * 0.8
            y1 = height - (value * scale)

            # Draw bar
            color = "#4CAF50" if "Parallel" in label else "#2196F3" if "Sequential" in label else "#FF9800"
            self.create_rectangle(x1, y1, x2, height, fill=color, outline="", tags="bar")

            # Draw value on top
            self.create_text((x1 + x2)/2, y1 - 10, text=f"{value:.3f}s",
                           font=("Arial", 9), fill="#333")

            # Draw label
            self.create_text((x1 + x2)/2, height + 15, text=label,
                           font=("Arial", 9), fill="#333", angle=45 if len(label) > 10 else 0)

        # Draw grid lines
        for i in range(1, 6):
            y = height - (i * height / 5)
            self.create_line(40, y, width, y, fill="#eee", dash=(2, 2))
            self.create_text(30, y, text=f"{max_value * i/5:.1f}s",
                           font=("Arial", 8), fill="#666", anchor="e")