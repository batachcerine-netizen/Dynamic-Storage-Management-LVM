import tkinter as tk
from tkinter import ttk
import csv
import os
import time
from datetime import datetime

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk
)
import matplotlib.dates as mdates


# ==========================================
#  STORAGE MONITOR
# ==========================================

# Configuration
# Colors, refresh timing, graph history size and the storage warning threshold.

BG_COLOR = "#0F172A"
HEADER_COLOR = "#111C32"
CARD_COLOR = "#1E293B"
BORDER_COLOR = "#334155"

TEXT_COLOR = "#F8FAFC"
SECONDARY_COLOR = "#94A3B8"
ACCENT_COLOR = "#38BDF8"

GREEN = "#4ADE80"
RED = "#F87171"
YELLOW = "#FACC15"

REFRESH_INTERVAL = 5000
MAX_POINTS = 30

THRESHOLD = 90

# Build the path to the CSV file produced by the P2 monitoring script.

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_PATH = os.path.abspath(
    os.path.join(
        BASE_DIR,
        "..",
        "data",
        "logs",
        "p2.csv"
    )
)


# ==========================================
# Create and configure the main Tkinter application window.
# ==========================================

root = tk.Tk()

root.title("EMS | Storage Management Dashboard")
root.geometry("1200x950")
root.minsize(950, 800)

root.configure(bg=BG_COLOR)


# ==========================================
# HEADER
# ==========================================

header = tk.Frame(
    root,
    bg=HEADER_COLOR,
    height=90
)

header.pack(fill="x")
header.pack_propagate(False)


title = tk.Label(
    header,
    text="EMS STORAGE MONITOR",
    font=("Arial", 22, "bold"),
    fg=TEXT_COLOR,
    bg=HEADER_COLOR
)

title.pack(side="left", padx=30, pady=25)


subtitle = tk.Label(
    header,
    text="EMBEDDED SYSTEMS | LVM MANAGEMENT",
    font=("Arial", 10),
    fg=SECONDARY_COLOR,
    bg=HEADER_COLOR
)

subtitle.pack(side="right", padx=30)


# ==========================================
# Put the interface inside a scrollable canvas so the whole dashboard remains accessible.
# ==========================================

container = tk.Frame(root, bg=BG_COLOR)
container.pack(fill="both", expand=True)

scroll_canvas = tk.Canvas(container, bg=BG_COLOR, highlightthickness=0)
scrollbar = ttk.Scrollbar(container, orient="vertical", command=scroll_canvas.yview)
scroll_canvas.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
scroll_canvas.pack(side="left", fill="both", expand=True)

main = tk.Frame(scroll_canvas, bg=BG_COLOR)
canvas_window = scroll_canvas.create_window((0, 0), window=main, anchor="nw")

main.bind("<Configure>", lambda event: scroll_canvas.configure(
    scrollregion=scroll_canvas.bbox("all")
))
scroll_canvas.bind("<Configure>", lambda event: scroll_canvas.itemconfigure(
    canvas_window, width=event.width
))

scroll_canvas.bind_all("<Button-4>", lambda event: scroll_canvas.yview_scroll(-3, "units"))
scroll_canvas.bind_all("<Button-5>", lambda event: scroll_canvas.yview_scroll(3, "units"))


welcome = tk.Label(
    main,
    text="Storage Overview",
    font=("Arial", 20, "bold"),
    fg=TEXT_COLOR,
    bg=BG_COLOR
)

welcome.pack(anchor="w")


description = tk.Label(
    main,
    text="Real-time monitoring of Logical Volume Manager",
    font=("Arial", 11),
    fg=SECONDARY_COLOR,
    bg=BG_COLOR
)

description.pack(
    anchor="w",
    pady=(5, 15)
)


# ==========================================
# STORAGE INFORMATION CARDS
# ==========================================

cards_frame = tk.Frame(
    main,
    bg=BG_COLOR
)

cards_frame.pack(
    fill="x",
    pady=10
)


card_values = {}


# Create one information card and keep its value label in card_values for later updates.
def create_card(parent, title, subtitle, key):

    card = tk.Frame(
        parent,
        bg=CARD_COLOR,
        padx=20,
        pady=18,
        highlightbackground=BORDER_COLOR,
        highlightthickness=1
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=8
    )

    tk.Label(
        card,
        text=title,
        font=("Arial", 11, "bold"),
        fg=SECONDARY_COLOR,
        bg=CARD_COLOR
    ).pack(anchor="w")

    value = tk.Label(
        card,
        text="--",
        font=("Arial", 23, "bold"),
        fg=ACCENT_COLOR,
        bg=CARD_COLOR
    )

    value.pack(
        anchor="w",
        pady=12
    )

    tk.Label(
        card,
        text=subtitle,
        font=("Arial", 9),
        fg=SECONDARY_COLOR,
        bg=CARD_COLOR
    ).pack(anchor="w")

    card_values[key] = value


create_card(
    cards_frame,
    "USED STORAGE",
    "Currently occupied",
    "used"
)

create_card(
    cards_frame,
    "AVAILABLE",
    "Remaining capacity",
    "free"
)

create_card(
    cards_frame,
    "STORAGE USAGE",
    "Percentage occupied",
    "usage"
)

create_card(
    cards_frame,
    "GROWTH RATE",
    "Storage growth (MB/s)",
    "growth"
)


# ==========================================
# Build the progress bar that visually represents the percentage of used storage.
# ==========================================

progress_frame = tk.Frame(
    main,
    bg=CARD_COLOR,
    padx=20,
    pady=15,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1
)

progress_frame.pack(
    fill="x",
    pady=12
)


progress_header = tk.Frame(
    progress_frame,
    bg=CARD_COLOR
)

progress_header.pack(fill="x")


tk.Label(
    progress_header,
    text="STORAGE CAPACITY",
    font=("Arial", 11, "bold"),
    fg=TEXT_COLOR,
    bg=CARD_COLOR
).pack(side="left")


usage_text = tk.Label(
    progress_header,
    text="0%",
    font=("Arial", 11, "bold"),
    fg=ACCENT_COLOR,
    bg=CARD_COLOR
)

usage_text.pack(side="right")


style = ttk.Style()

style.theme_use("clam")

style.configure(
    "Storage.Horizontal.TProgressbar",
    troughcolor=BORDER_COLOR,
    background=GREEN,
    bordercolor=CARD_COLOR,
    lightcolor=GREEN,
    darkcolor=GREEN,
    thickness=15
)


progress = ttk.Progressbar(
    progress_frame,
    style="Storage.Horizontal.TProgressbar",
    orient="horizontal",
    mode="determinate",
    maximum=100
)

progress.pack(
    fill="x",
    pady=(12, 5)
)


threshold_label = tk.Label(
    progress_frame,
    text="Automatic LVM extension threshold: 90%",
    font=("Arial", 9),
    fg=SECONDARY_COLOR,
    bg=CARD_COLOR
)

threshold_label.pack(anchor="w")


# ==========================================
# This panel reports whether a capacity increase has been detected in the CSV history.
# ==========================================

extension_card = tk.Frame(
    main,
    bg=CARD_COLOR,
    padx=20,
    pady=15,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1
)

extension_card.pack(
    fill="x",
    pady=10
)


tk.Label(
    extension_card,
    text="LVM VOLUME EXTENSION",
    font=("Arial", 11, "bold"),
    fg=SECONDARY_COLOR,
    bg=CARD_COLOR
).pack(anchor="w")


extension_status = tk.Label(
    extension_card,
    text="● WAITING FOR P2 DATA",
    font=("Arial", 17, "bold"),
    fg=YELLOW,
    bg=CARD_COLOR
)

extension_status.pack(
    anchor="w",
    pady=8
)


extension_details = tk.Label(
    extension_card,
    text="Monitoring logical volume capacity changes",
    font=("Arial", 10),
    fg=SECONDARY_COLOR,
    bg=CARD_COLOR
)

extension_details.pack(anchor="w")


# ==========================================
# Prepare the Matplotlib figure and embed it inside the Tkinter window.
# ==========================================

graphs_title = tk.Label(
    main,
    text="Storage Analytics",
    font=("Arial", 18, "bold"),
    fg=TEXT_COLOR,
    bg=BG_COLOR
)

graphs_title.pack(
    anchor="w",
    pady=(15, 10)
)


graphs_frame = tk.Frame(
    main,
    bg=BG_COLOR
)

graphs_frame.pack(
    fill="both",
    expand=True
)


fig = Figure(
    figsize=(11, 3.5),
    dpi=100
)

fig.patch.set_facecolor(BG_COLOR)


ax1 = fig.add_subplot(121)
ax2 = fig.add_subplot(122)


# Apply the dashboard color palette to a graph axis.
def style_axis(ax):

    ax.set_facecolor(CARD_COLOR)

    ax.tick_params(colors=SECONDARY_COLOR)

    ax.xaxis.label.set_color(SECONDARY_COLOR)
    ax.yaxis.label.set_color(SECONDARY_COLOR)

    ax.title.set_color(TEXT_COLOR)

    for spine in ax.spines.values():
        spine.set_color(BORDER_COLOR)


style_axis(ax1)
style_axis(ax2)


canvas = FigureCanvasTkAgg(
    fig,
    master=graphs_frame
)

canvas.get_tk_widget().pack(
    fill="both",
    expand=True
)


toolbar = NavigationToolbar2Tk(
    canvas,
    graphs_frame
)

toolbar.update()


# ==========================================
# Read recent CSV measurements and redraw both storage graphs.
# ==========================================

def update_charts(measurements):

    # Keep only the latest MAX_POINTS rows so the graphs stay readable.
    recent = measurements[-MAX_POINTS:]

    dates = []
    used_values = []
    growth_values = []

    # Convert CSV timestamps and numeric values into lists for Matplotlib.
    for row in recent:

        dates.append(
            datetime.strptime(
                row["Timestamp"],
                "%Y-%m-%d %H:%M:%S"
            )
        )

        used_values.append(
            float(row["Used_MB"])
        )

        growth_values.append(
            float(row["Growth_MB_s"])
        )

    # Clear old plots before drawing the latest measurements.
    ax1.clear()
    ax2.clear()

    # Graph 1: Storage consumption

    ax1.plot(
        dates,
        used_values,
        color=ACCENT_COLOR,
        linewidth=2,
        marker="o",
        markersize=4,
        label="Used storage"
    )

    ax1.fill_between(
        dates,
        used_values,
        color=ACCENT_COLOR,
        alpha=0.12
    )

    ax1.set_title(
        "Storage Consumption",
        color=TEXT_COLOR,
        fontsize=12,
        fontweight="bold"
    )

    ax1.set_ylabel("Storage (MB)")
    ax1.set_xlabel("Time")

    ax1.grid(True, alpha=0.2)

    ax1.legend(
        facecolor=CARD_COLOR,
        labelcolor=TEXT_COLOR
    )

    # Graph 2: Growth rate

    ax2.plot(
        dates,
        growth_values,
        color=GREEN,
        linewidth=2,
        marker="o",
        markersize=4,
        label="Growth rate"
    )

    ax2.axhline(
        y=0,
        color=SECONDARY_COLOR,
        linewidth=0.8,
        alpha=0.5
    )

    ax2.set_title(
        "Storage Growth Rate",
        color=SECONDARY_COLOR,
        fontsize=12,
        fontweight="bold"
    )

    ax2.set_ylabel("Growth (MB/s)")
    ax2.set_xlabel("Time")

    ax2.grid(True, alpha=0.2)

    ax2.legend(
        facecolor=CARD_COLOR,
        labelcolor=TEXT_COLOR
    )

    # Format time axis

    for ax in (ax1, ax2):

        ax.xaxis.set_major_formatter(
            mdates.DateFormatter("%H:%M:%S")
        )

        ax.tick_params(
            axis="x",
            rotation=30,
            labelsize=8,
            colors=SECONDARY_COLOR
        )

        ax.tick_params(
            axis="y",
            colors=SECONDARY_COLOR
        )

        for spine in ax.spines.values():
            spine.set_color(BORDER_COLOR)

    fig.tight_layout()

    canvas.draw_idle()


# ==========================================
# Compare consecutive total-capacity values to detect an increase in logical volume size.
# ==========================================

def update_extension_status(measurements):

    # Without measurements, there is no current extension state to display.
    if not measurements:

        extension_status.config(
            text="● WAITING FOR P2 DATA",
            fg=YELLOW
        )

        extension_details.config(
            text="No storage measurements available"
        )

        return

    latest = measurements[-1]

    current_total = float(latest["Total_MB"])
    current_usage = float(latest["Usage_Percent"])

    # Search the complete CSV history for the latest
    # increase in logical volume capacity.

    extension_found = False
    extension_time = None
    previous_capacity = None
    new_capacity = None

    # A larger Total_MB value than the previous row indicates a capacity increase.
    for i in range(1, len(measurements)):

        previous = float(
            measurements[i - 1]["Total_MB"]
        )

        current = float(
            measurements[i]["Total_MB"]
        )

        # Keep updating these values so the most recent increase is displayed.
        if current > previous:

            extension_found = True

            previous_capacity = previous
            new_capacity = current

            extension_time = measurements[i]["Timestamp"]

    if extension_found:

        extension_status.config(
            text="● VOLUME EXTENDED SUCCESSFULLY",
            fg=GREEN
        )

        extension_details.config(
            text=(
                f"Previous capacity: {previous_capacity / 1024:.2f} GB"
                f"   |   New capacity: {new_capacity / 1024:.2f} GB"
                f"   |   Detected: {extension_time}"
            )
        )

    elif current_usage >= THRESHOLD:

        extension_status.config(
            text="● EXTENSION AWAITING CONFIRMATION",
            fg=RED
        )

        extension_details.config(
            text=(
                "Storage threshold reached. "
                "Waiting for P2 to increase logical volume capacity."
            )
        )

    else:

        extension_status.config(
            text="● NO EXTENSION REQUIRED",
            fg=GREEN
        )

        extension_details.config(
            text=(
                f"Current logical volume capacity: "
                f"{current_total / 1024:.2f} GB"
            )
        )


# ==========================================
# These labels show whether P2 is producing fresh measurements.
# ==========================================

status_frame = tk.Frame(
    main,
    bg=BG_COLOR
)

status_frame.pack(
    fill="x",
    pady=15
)


status_label = tk.Label(
    status_frame,
    text="● WAITING FOR P2",
    font=("Arial", 11, "bold"),
    fg=YELLOW,
    bg=BG_COLOR
)

status_label.pack(side="left")


last_update_label = tk.Label(
    status_frame,
    text="Last update: --",
    font=("Arial", 10),
    fg=SECONDARY_COLOR,
    bg=BG_COLOR
)

last_update_label.pack(side="right")


# ==========================================
# Main refresh function: read P2 data, update the cards, progress bar, graphs and status labels.
# ==========================================

def update_dashboard():

    try:

        # First make sure P2 has created the CSV file.
        # Check CSV existence

        if not os.path.exists(CSV_PATH):

            status_label.config(
                text="● WAITING FOR P2 DATA",
                fg=YELLOW
            )

            raise FileNotFoundError(
                "P2 CSV not found"
            )

        # Load all recorded measurements as dictionaries, using the CSV headers as keys.
        # Read CSV

        with open(
            CSV_PATH,
            "r",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            measurements = list(reader)

        if not measurements:

            raise ValueError(
                "No measurements available"
            )

        # The last CSV row contains the newest storage measurement.
        # Latest measurement

        latest = measurements[-1]

        # Extract values

        used = float(latest["Used_MB"])
        free = float(latest["Free_MB"])
        usage = float(latest["Usage_Percent"])
        growth = float(latest["Growth_MB_s"])

        timestamp = latest["Timestamp"]

        # Update storage cards

        card_values["used"].config(
            text=f"{used / 1024:.2f} GB"
        )

        card_values["free"].config(
            text=f"{free / 1024:.2f} GB"
        )

        card_values["usage"].config(
            text=f"{usage:.0f}%"
        )

        card_values["growth"].config(
            text=f"{growth:.2f} MB/s"
        )

        # Clamp the displayed value between 0 and 100 percent.
        # Update progress bar

        progress["value"] = max(
            0,
            min(100, usage)
        )

        usage_text.config(
            text=f"{usage:.1f}%"
        )

        # Dynamic progress bar colors

        if usage >= THRESHOLD:

            bar_color = RED

            threshold_label.config(
                text="WARNING: Storage extension threshold reached",
                fg=RED
            )

            usage_text.config(fg=RED)

        elif usage >= 75:

            bar_color = YELLOW

            threshold_label.config(
                text="WARNING: Storage usage is increasing",
                fg=YELLOW
            )

            usage_text.config(fg=YELLOW)

        else:

            bar_color = GREEN

            threshold_label.config(
                text="Storage capacity is within normal limits",
                fg=SECONDARY_COLOR
            )

            usage_text.config(fg=GREEN)

        style.configure(
            "Storage.Horizontal.TProgressbar",
            background=bar_color,
            lightcolor=bar_color,
            darkcolor=bar_color
        )

        # Update graphs

        update_charts(measurements)

        # Update extension status

        update_extension_status(measurements)

        # Use the CSV modification time to see whether P2 has updated it recently.
        # Check P2 activity

        last_modified = os.path.getmtime(CSV_PATH)

        age = time.time() - last_modified

        if age <= 15:

            status_label.config(
                text="● P2 MONITORING ACTIVE",
                fg=GREEN
            )

        else:

            status_label.config(
                text="● P2 NOT UPDATING",
                fg=RED
            )

        # Display timestamp

        last_update_label.config(
            text=f"Last update: {timestamp}"
        )

    except FileNotFoundError:

        print("Waiting for P2 CSV file...")

    except (
        ValueError,
        KeyError,
        OSError,
        csv.Error
    ) as error:

        status_label.config(
            text="● WAITING FOR VALID DATA",
            fg=YELLOW
        )

        print(
            "Dashboard error:",
            error
        )

    # Schedule the next refresh even if this update encounters an error.
    finally:

        root.after(
            REFRESH_INTERVAL,
            update_dashboard
        )


# ==========================================
# Start the first dashboard refresh, then keep the Tkinter event loop running.
# ==========================================

print("Storage Dashboard started")

print(
    "Monitoring file:",
    CSV_PATH
)

update_dashboard()

root.mainloop()

