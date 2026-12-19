import json
import re
import tkinter as tk
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import filedialog, messagebox, simpledialog, ttk


# Resolve assets beside the script so launches from other folders work.
# PyInstaller bundles the logo and animation at the same relative path.
ASSETS = Path(__file__).resolve().parent / "assets"

IVORY = "#F9F2E3"
WHITE = "#FFFFFF"
EVERGREEN = "#214E3B"
CHARCOAL = "#24332B"
MUTED = "#52635A"
SAGE = "#E2EEE5"
BORDER = "#DCE4DD"
CRANBERRY = "#9F3047"
PALE_CRANBERRY = "#F9E4E8"

FONT = ("Segoe UI", 10)
BOLD_FONT = ("Segoe UI", 10, "bold")


# Planner form dialogs

# Open a modal planner form and return the validated values or None.
def show_form(window, title, fields, action_text, validate, on_delete=None):
    dialog = tk.Toplevel(window)
    dialog.withdraw()
    dialog.title(title)
    dialog.transient(window)
    dialog.resizable(False, False)

    header = ttk.Frame(dialog, style="Header.TFrame", padding=(18, 12))
    header.pack(fill=tk.X)
    ttk.Label(header, text=title, style="Header.TLabel").pack(anchor=tk.W)

    body = ttk.Frame(dialog, style="Panel.TFrame", padding=18)
    body.pack(fill=tk.BOTH, expand=True)

    entries = []
    for label, initial_value in fields:
        tk.Label(body, text=label, bg=WHITE, fg=CHARCOAL, font=BOLD_FONT).pack(
            anchor=tk.W
        )

        entry = ttk.Entry(body, width=36, font=FONT)
        entry.insert(0, initial_value)
        entry.pack(fill=tk.X, pady=(4, 10), ipady=4)
        entries.append(entry)

    error_text = tk.StringVar(master=dialog)
    tk.Label(
        body,
        textvariable=error_text,
        bg=WHITE,
        fg=CRANBERRY,
        font=FONT,
        anchor=tk.W,
        justify=tk.LEFT,
        wraplength=320,
    ).pack(fill=tk.X)

    # Cancel leaves the form result as None so the caller can skip the update.
    result = None

    # Validate the current field values before closing the form.
    def submit(event=None):
        nonlocal result
        try:
            result = validate([entry.get().strip() for entry in entries])
        except ValueError as error:
            # Keep the form open and preserve the entered values for correction.
            error_text.set(str(error))
        else:
            dialog.destroy()

        return "break"

    actions = ttk.Frame(body, style="Panel.TFrame")
    actions.pack(fill=tk.X, pady=(12, 0))

    if on_delete is not None:
        # Close the edit form after the delete callback confirms success.
        def delete_from_form():
            if on_delete(dialog):
                dialog.destroy()

        ttk.Button(
            actions,
            text="Delete Gift",
            style="Secondary.TButton",
            command=delete_from_form,
        ).pack(side=tk.LEFT, padx=(0, 8))

    ttk.Button(
        actions, text=action_text, style="Primary.TButton", command=submit
    ).pack(side=tk.RIGHT)
    ttk.Button(
        actions, text="Cancel", style="Secondary.TButton", command=dialog.destroy
    ).pack(side=tk.RIGHT, padx=(0, 8))

    dialog.bind("<Return>", submit)
    dialog.bind("<Escape>", lambda event: dialog.destroy())

    # Center the form over the main window.
    dialog.update_idletasks()
    width = dialog.winfo_reqwidth()
    height = dialog.winfo_reqheight()
    x = window.winfo_rootx() + (window.winfo_width() - width) // 2
    y = window.winfo_rooty() + (window.winfo_height() - height) // 2
    dialog.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

    dialog.deiconify()
    dialog.wait_visibility()
    # Keep input in the form until it closes to protect the current selection.
    dialog.grab_set()
    entries[0].focus_set()
    entries[0].selection_range(0, tk.END)
    window.wait_window(dialog)

    return result


# Money and budget

# Convert a valid dollar amount to integer cents or return None.
def parse_money(text):
    match = re.fullmatch(r"\$?([0-9]+)(?:\.([0-9]{1,2}))?", text.strip())
    if not match:
        return None

    # Store currency as whole cents for exact totals. A price of 12.5 has 50 cents.
    dollars, cents = match.groups()
    try:
        return int(dollars) * 100 + int((cents or "").ljust(2, "0"))
    except ValueError:
        return None


# Display a signed cent amount as dollars with two decimal places.
def format_money(amount_cents):
    sign = "-" if amount_cents < 0 else ""
    dollars, cents = divmod(abs(amount_cents), 100)
    return f"{sign}${dollars:,}.{cents:02d}"


# Prompt for a new budget and refresh the totals after applying it.
def set_budget(window, planner, refresh_budget):
    # Validate the budget field and return the amount in cents.
    def validate(values):
        budget_cents = parse_money(values[0])
        if budget_cents is None:
            raise ValueError("Enter a budget like 50 or $50.00.")
        return budget_cents

    # Use a prefilled amount in the format accepted by the input parser.
    current_budget = format_money(planner["budget_cents"]).replace(",", "")
    budget_cents = show_form(
        window,
        "Set Budget",
        [("Budget amount", current_budget)],
        "Save Budget",
        validate,
    )
    if budget_cents is None:
        return

    planner["budget_cents"] = budget_cents
    refresh_budget()


# People and gifts

# Add a named recipient to the planner and the People list.
def add_person(window, planner, people_list):
    name = simpledialog.askstring("Add Person", "Enter a name:", parent=window)
    if name is None:
        return

    name = name.strip()
    if not name:
        messagebox.showerror("Name Required", "Please enter a name.", parent=window)
        return

    planner["people"].append({"name": name, "gifts": []})
    people_list.insert(tk.END, name)


# Mark recipients who have at least one gift and have purchased every gift.
def format_recipient_label(person):
    gifts = person["gifts"]
    if gifts and all(gift["purchased"] for gift in gifts):
        return f"✓ {person['name']}"
    return person["name"]


# Update the selected recipient's label while preserving the People list position.
def refresh_recipient_label(people_list, index, person):
    label = format_recipient_label(person)
    if people_list.get(index) == label:
        return

    # A Listbox row is replaced by deleting and reinserting it at the same index.
    top_fraction = people_list.yview()[0]
    people_list.delete(index)
    people_list.insert(index, label)
    people_list.selection_set(index)
    people_list.activate(index)
    people_list.yview_moveto(top_fraction)


# Rebuild the Gifts table for the recipient selected in the People list.
def refresh_gifts(planner, people_list, gifts_table):
    # Rebuild from the selected person's data so removed items disappear from the view.
    rows = gifts_table.get_children()
    if rows:
        gifts_table.delete(*rows)

    selected = people_list.curselection()
    if not selected:
        return

    person_index = selected[0]
    person = planner["people"][person_index]
    refresh_recipient_label(people_list, person_index, person)

    # Use each gift's list index as its row ID so duplicate names stay selectable.
    for index, gift in enumerate(person["gifts"]):
        price = format_money(gift["price_cents"])
        status = "Purchased" if gift["purchased"] else "Not purchased"

        gifts_table.insert(
            "",
            tk.END,
            iid=str(index),
            values=(gift["name"], price, status),
            tags=("purchased",) if gift["purchased"] else (),
        )


# Share name and price validation across the Add Gift and Edit Gift forms.
def validate_gift_fields(values):
    name, price = values
    if not name:
        raise ValueError("Please enter a gift name.")

    price_cents = parse_money(price)
    if price_cents is None:
        raise ValueError("Enter a price like 15 or $19.99.")

    return name, price_cents


# Collect gift details and add the gift to the selected recipient.
def add_gift(window, planner, people_list, gifts_table, refresh_budget):
    selected = people_list.curselection()
    if not selected:
        messagebox.showinfo("Select a Person", "Choose a person first.", parent=window)
        return

    gift_details = show_form(
        window,
        "Add Gift",
        [("Gift name", ""), ("Price", "")],
        "Add Gift",
        validate_gift_fields,
    )
    if gift_details is None:
        return

    name, price_cents = gift_details
    person = planner["people"][selected[0]]
    person["gifts"].append(
        {"name": name, "price_cents": price_cents, "purchased": False}
    )
    refresh_gifts(planner, people_list, gifts_table)
    refresh_budget()


# Edit, delete, and update purchase status

# Return the selected recipient's gift list and the active gift index.
def get_selected_gift(window, planner, people_list, gifts_table):
    selected_person = people_list.curselection()
    selected_gift = gifts_table.selection()

    if not selected_person or not selected_gift:
        messagebox.showinfo("Select a Gift", "Choose a gift first.", parent=window)
        return None

    gifts = planner["people"][selected_person[0]]["gifts"]
    return gifts, int(selected_gift[0])


# Redraw the Gifts table and return focus to the active row.
def refresh_selected_gift(planner, people_list, gifts_table, gift_index):
    refresh_gifts(planner, people_list, gifts_table)

    # Refreshing rebuilds the row IDs and clears the selection. Restore the active row.
    row_id = str(gift_index)
    gifts_table.selection_set(row_id)
    gifts_table.focus(row_id)
    gifts_table.see(row_id)


# Switch the selected gift between purchased and not purchased.
def toggle_purchased(window, planner, people_list, gifts_table):
    selected = get_selected_gift(window, planner, people_list, gifts_table)
    if selected is None:
        return

    gifts, gift_index = selected
    gift = gifts[gift_index]
    # Only the status changes. The gift still contributes to planned spending.
    gift["purchased"] = not gift["purchased"]

    refresh_selected_gift(planner, people_list, gifts_table, gift_index)


# Open the selected gift's edit form and apply any saved changes.
def edit_gift(window, planner, people_list, gifts_table, refresh_budget):
    selected = get_selected_gift(window, planner, people_list, gifts_table)
    if selected is None:
        return

    gifts, gift_index = selected
    gift = gifts[gift_index]

    # Confirm deletion, remove the selected gift, and refresh the budget.
    def delete_gift(dialog):
        confirmed = messagebox.askyesno(
            "Delete Gift",
            f'Remove "{gift["name"]}" from this recipient’s gift list?',
            parent=dialog,
        )
        if not confirmed:
            return False

        # Deletion changes row indexes, so rebuild the table from the updated list.
        del gifts[gift_index]
        refresh_gifts(planner, people_list, gifts_table)
        refresh_budget()
        return True

    current_price = format_money(gift["price_cents"]).replace(",", "")
    gift_details = show_form(
        window,
        "Edit Gift",
        [("Gift name", gift["name"]), ("Price", current_price)],
        "Save Changes",
        validate_gift_fields,
        on_delete=delete_gift,
    )
    if gift_details is None:
        return

    name, price_cents = gift_details
    # Apply the two editable fields to the existing gift record.
    gift["name"] = name
    gift["price_cents"] = price_cents

    refresh_selected_gift(planner, people_list, gifts_table, gift_index)
    refresh_budget()


# Save and open planner files

# Save the planner as JSON and return True after a successful write.
def save_list(window, planner):
    filename = filedialog.asksaveasfilename(
        parent=window,
        title="Save Gift List",
        defaultextension=".json",
        filetypes=[("JSON files", "*.json")],
        initialfile="gift-list.json",
    )
    if not filename:
        return False

    destination = Path(filename)

    try:
        # Write the entire list before replacing an existing save.
        # Keep the temporary file on the destination filesystem for atomic replacement.
        with TemporaryDirectory(dir=destination.parent) as temp_folder:
            temp_file = Path(temp_folder) / destination.name
            temp_file.write_text(json.dumps(planner, indent=2), encoding="utf-8")
            temp_file.replace(destination)
    except OSError as error:
        messagebox.showerror("Save Failed", str(error), parent=window)
        return False

    messagebox.showinfo("List Saved", f"Saved to {destination}", parent=window)
    return True


# Raise ValueError when the file lacks the planner's required data.
def validate_saved_list(data):
    if not isinstance(data, dict):
        raise ValueError("The file must contain a gift planner.")

    budget = data.get("budget_cents")
    people = data.get("people")

    # Require actual integers for cents. JSON booleans also pass isinstance(value, int).
    if type(budget) is not int or budget < 0:
        raise ValueError("The saved budget is invalid.")
    if not isinstance(people, list):
        raise ValueError("The saved people list is missing or invalid.")

    for person in people:
        if not isinstance(person, dict):
            raise ValueError("The file contains an invalid person.")

        name = person.get("name")
        gifts = person.get("gifts")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("A saved person is missing a name.")
        if not isinstance(gifts, list):
            raise ValueError(f"The gift list for {name} is invalid.")

        for gift in gifts:
            if not isinstance(gift, dict):
                raise ValueError(f"The file contains an invalid gift for {name}.")

            gift_name = gift.get("name")
            price = gift.get("price_cents")

            if not isinstance(gift_name, str) or not gift_name.strip():
                raise ValueError(f"A saved gift for {name} is missing a name.")
            if type(price) is not int or price < 0:
                raise ValueError(f"The price for {gift_name} is invalid.")
            if not isinstance(gift.get("purchased"), bool):
                raise ValueError(f"The purchase status for {gift_name} is invalid.")


# Load a valid saved list into the planner and refresh the interface.
def open_list(window, planner, people_list, gifts_table, refresh_budget):
    filename = filedialog.askopenfilename(
        parent=window,
        title="Open Gift List",
        filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
    )
    if not filename:
        return False

    try:
        data = json.loads(Path(filename).read_text(encoding="utf-8"))
        validate_saved_list(data)
    except (OSError, ValueError) as error:
        messagebox.showerror("Open Failed", str(error), parent=window)
        return False

    # Replace the current planner only after the whole file passes validation.
    planner["budget_cents"] = data["budget_cents"]
    planner["people"] = data["people"]

    # Populate the People list in planner order so selection indexes match the data.
    people_list.delete(0, tk.END)
    for person in planner["people"]:
        people_list.insert(tk.END, format_recipient_label(person))

    if planner["people"]:
        people_list.selection_set(0)

    refresh_gifts(planner, people_list, gifts_table)
    refresh_budget()
    return True


# Rounded button styles

# Register the planner's button colors and optional rounded images.
def configure_button_styles(window, style):
    # Set colors and spacing even if Pillow is unavailable.
    palettes = {
        "Primary": (EVERGREEN, WHITE, "#2C624B", "#173D2E", EVERGREEN),
        "Secondary": (WHITE, EVERGREEN, "#F1F6F2", SAGE, "#B8C9BD"),
        "HeaderSave": (IVORY, EVERGREEN, WHITE, "#EADFCB", IVORY),
        "HeaderOpen": (EVERGREEN, WHITE, "#2C624B", "#173D2E", "#94B5A0"),
    }

    for name, (fill, text, hover, pressed, outline) in palettes.items():
        style_name = f"{name}.TButton"
        style.configure(
            style_name,
            background=fill,
            foreground=text,
            font=BOLD_FONT,
            padding=(12, 7),
            anchor=tk.CENTER,
        )
        style.map(
            style_name,
            background=[("pressed", pressed), ("active", hover)],
            foreground=[("disabled", "#66736B")],
        )

    try:
        from PIL import Image, ImageDraw, ImageTk
    except ImportError:
        return

    # Draw a rounded button background for a single state.
    def make_background(fill, outline, focus=False):
        # Draw at 3× resolution for smoother corners.
        image = Image.new("RGBA", (72, 72))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle(
            (0, 0, 71, 71), radius=24, fill=fill, outline=outline, width=3
        )
        if focus:
            draw.rounded_rectangle(
                (6, 6, 65, 65), radius=18, outline="#A96C0C", width=5
            )

        image = image.resize((24, 24), Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(image, master=window)

    button_images = []

    for name, (fill, _text, hover, pressed, outline) in palettes.items():
        normal_image = make_background(fill, outline)
        hover_image = make_background(hover, outline)
        pressed_image = make_background(pressed, outline)
        focus_image = make_background(fill, outline, focus=True)
        disabled_image = make_background("#E8ECE8", BORDER)

        button_images.extend(
            [normal_image, hover_image, pressed_image, focus_image, disabled_image]
        )

        # Stretch the center of the image and preserve the rounded edges.
        # The image element uses the first matching state to draw the button.
        element = f"{name}.RoundedBackground"
        style.element_create(
            element,
            "image",
            normal_image,
            ("disabled", disabled_image),
            ("pressed", pressed_image),
            ("focus", focus_image),
            ("active", hover_image),
            border=9,
            sticky="nsew",
        )
        style.layout(
            f"{name}.TButton",
            [
                (
                    element,
                    {
                        "sticky": "nsew",
                        "children": [
                            (
                                "Button.padding",
                                {
                                    "sticky": "nsew",
                                    "children": [
                                        ("Button.label", {"sticky": "nsew"})
                                    ],
                                },
                            )
                        ],
                    },
                )
            ],
        )

    # Tk needs these image objects for as long as the buttons are visible.
    window.button_images = button_images


# Budget cards and header logo

# Create a budget card and return its frame, caption, and amount label.
def make_budget_card(parent, title, column):
    card = tk.Frame(
        parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER
    )
    card.grid(row=0, column=column, sticky="nsew", padx=(0, 10))

    caption = tk.Label(card, text=title, bg=WHITE, fg=MUTED, font=BOLD_FONT)
    caption.pack(anchor=tk.W, padx=14, pady=(10, 0))

    amount = tk.Label(
        card, bg=WHITE, fg=CHARCOAL, font=("Segoe UI", 20, "bold")
    )
    amount.pack(anchor=tk.W, padx=14, pady=(0, 10))

    return card, caption, amount


# Crop the project logo and display it beside the window title when available.
def add_header_logo(header, window):
    try:
        from PIL import Image, ImageTk

        with Image.open(ASSETS / "HGP_LOGO.jpeg") as source:
            width, height = source.size
            margin_x = width // 5
            margin_y = height // 5
            logo = source.crop(
                (margin_x, margin_y, width - margin_x, height - margin_y)
            )

        logo.thumbnail((44, 44), Image.Resampling.LANCZOS)
        logo_image = ImageTk.PhotoImage(logo, master=window)
    except (ImportError, OSError):
        return

    logo_label = ttk.Label(header, image=logo_image, style="Header.TLabel")
    # Retain the Python image reference for the lifetime of the label.
    logo_label.image = logo_image
    logo_label.pack(side=tk.LEFT, padx=(0, 10))


# Opening animation

# Play the startup animation once, then reveal the planner window.
def show_splash(window):
    try:
        from PIL import Image, ImageSequence, ImageTk

        frames = []
        with Image.open(ASSETS / "HGP_LOGO_GIF.gif") as animation:
            # Load each frame with its own delay and keep the images for playback.
            for frame in ImageSequence.Iterator(animation):
                duration = frame.info.get("duration") or 100
                image = ImageTk.PhotoImage(frame.convert("RGBA"), master=window)
                frames.append((image, duration))
    # An unavailable or invalid animation should still let the planner launch.
    except (ImportError, OSError, ValueError):
        window.deiconify()
        return

    splash = tk.Toplevel(window)
    splash.overrideredirect(True)

    first_frame, _ = frames[0]
    width = first_frame.width()
    height = first_frame.height()
    x = max((splash.winfo_screenwidth() - width) // 2, 0)
    y = max((splash.winfo_screenheight() - height) // 2, 0)
    splash.geometry(f"{width}x{height}+{x}+{y}")

    image_label = tk.Label(
        splash, background=IVORY, borderwidth=0, highlightthickness=0
    )
    image_label.pack(fill=tk.BOTH, expand=True)

    next_frame_job = None

    # Stop playback, close the splash, and reveal the main window.
    def finish_splash(event=None):
        # Cancel the pending frame when a click or Escape skips the splash.
        if next_frame_job is not None:
            splash.after_cancel(next_frame_job)

        splash.destroy()
        window.deiconify()

    # Display the next frame and schedule playback using its recorded duration.
    def show_frame(index):
        nonlocal next_frame_job
        next_frame_job = None

        if index == len(frames):
            finish_splash()
            return

        image, duration = frames[index]
        image_label.configure(image=image)
        # Schedule playback in Tk's event loop so the splash stays responsive.
        next_frame_job = splash.after(duration, show_frame, index + 1)

    splash.bind("<Button-1>", finish_splash)
    splash.bind("<Escape>", finish_splash)
    splash.after_idle(splash.focus_force)
    show_frame(0)


# Main window and layout

# Create the window, connect the planner actions, and start the Tk event loop.
def main():
    window = tk.Tk()
    window.withdraw()
    window.title("Holiday Gift Planner")
    window.geometry("920x560")
    window.minsize(760, 450)
    window.configure(background=IVORY)

    # The planner dictionary holds the budget and a list of people and their gifts.
    # A separate deep copy detects changes inside nested gift lists.
    planner = {"budget_cents": 0, "people": []}
    saved_planner = deepcopy(planner)

    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure("TFrame", background=IVORY)
    style.configure("Header.TFrame", background=EVERGREEN)
    style.configure("Panel.TFrame", background=WHITE)
    style.configure(
        "Header.TLabel",
        background=EVERGREEN,
        foreground=WHITE,
        font=("Segoe UI", 18, "bold"),
    )
    style.configure(
        "PanelTitle.TLabel",
        background=WHITE,
        foreground=CHARCOAL,
        font=("Segoe UI", 13, "bold"),
    )
    style.configure(
        "Treeview",
        background=WHITE,
        fieldbackground=WHITE,
        foreground=CHARCOAL,
        font=FONT,
        rowheight=32,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#F0F5F1",
        foreground=EVERGREEN,
        font=BOLD_FONT,
        padding=(8, 6),
    )
    style.map(
        "Treeview",
        background=[("selected", EVERGREEN)],
        foreground=[("selected", WHITE)],
    )
    configure_button_styles(window, style)

    # Header with logo, title, and file actions
    header = ttk.Frame(window, style="Header.TFrame", padding=(18, 12))
    header.pack(fill=tk.X)
    add_header_logo(header, window)
    ttk.Label(
        header, text="Holiday Gift Planner", style="Header.TLabel"
    ).pack(side=tk.LEFT)

    # Budget cards across the top
    budget_bar = ttk.Frame(window, padding=(18, 16, 18, 14))
    budget_bar.pack(fill=tk.X)

    for column in range(3):
        budget_bar.columnconfigure(column, weight=1, uniform="budget")

    _, _, budget_value = make_budget_card(budget_bar, "Budget", 0)
    _, _, planned_value = make_budget_card(budget_bar, "Planned", 1)
    balance_card, balance_title, balance_value = make_budget_card(
        budget_bar, "Remaining", 2
    )

    # Recalculate spending from all gifts and update the three budget cards.
    def refresh_budget():
        budget = planner["budget_cents"]
        # Purchased gifts still count toward the planned total.
        planned = sum(
            gift["price_cents"]
            for person in planner["people"]
            for gift in person["gifts"]
        )
        remaining = budget - planned
        over_budget = remaining < 0
        balance_fill = PALE_CRANBERRY if over_budget else WHITE

        budget_value.configure(text=format_money(budget))
        planned_value.configure(text=format_money(planned))
        balance_card.configure(
            bg=balance_fill,
            highlightbackground="#E8B8C2" if over_budget else BORDER,
        )
        balance_title.configure(
            text="Over budget by" if over_budget else "Remaining",
            bg=balance_fill,
            fg=CRANBERRY if over_budget else MUTED,
        )
        balance_value.configure(
            text=format_money(abs(remaining)),
            bg=balance_fill,
            fg=CRANBERRY if over_budget else CHARCOAL,
        )

    ttk.Button(
        budget_bar,
        text="Set Budget",
        style="Secondary.TButton",
        command=lambda: set_budget(window, planner, refresh_budget),
    ).grid(row=0, column=3)
    refresh_budget()

    # Side-by-side People and Gifts panels
    panels = ttk.Frame(window, padding=(18, 0, 18, 18))
    panels.pack(fill=tk.BOTH, expand=True)
    panels.columnconfigure(1, weight=1)
    panels.rowconfigure(0, weight=1)

    people_section = ttk.Frame(panels, style="Panel.TFrame", padding=12)
    people_section.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
    ttk.Label(
        people_section, text="People", style="PanelTitle.TLabel"
    ).pack(anchor=tk.W, pady=(0, 10))

    people_list = tk.Listbox(
        people_section,
        width=21,
        # Keep the recipient selected when focus moves to the gifts table.
        exportselection=False,
        font=FONT,
        background=WHITE,
        foreground=CHARCOAL,
        selectbackground=SAGE,
        selectforeground=EVERGREEN,
        selectborderwidth=0,
        borderwidth=0,
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=EVERGREEN,
        activestyle="none",
    )
    people_list.pack(fill=tk.BOTH, expand=True)

    ttk.Button(
        people_section,
        text="+ Add Person",
        style="Primary.TButton",
        command=lambda: add_person(window, planner, people_list),
    ).pack(fill=tk.X, pady=(10, 0))

    gifts_section = ttk.Frame(panels, style="Panel.TFrame", padding=12)
    gifts_section.grid(row=0, column=1, sticky="nsew")
    ttk.Label(
        gifts_section, text="Gifts", style="PanelTitle.TLabel"
    ).pack(anchor=tk.W, pady=(0, 10))

    gift_actions = ttk.Frame(gifts_section, style="Panel.TFrame")
    gift_actions.pack(side=tk.BOTTOM, fill=tk.X, pady=(10, 0))

    table_frame = ttk.Frame(gifts_section, style="Panel.TFrame")
    table_frame.pack(fill=tk.BOTH, expand=True)

    gifts_table = ttk.Treeview(
        table_frame,
        columns=("gift", "price", "status"),
        show="headings",
        selectmode="browse",
    )
    gifts_table.heading("gift", text="Gift", anchor=tk.W)
    gifts_table.heading("price", text="Price", anchor=tk.E)
    gifts_table.heading("status", text="Status", anchor=tk.W)
    gifts_table.column("gift", width=220, minwidth=100, anchor=tk.W)
    gifts_table.column("price", width=95, anchor=tk.E, stretch=False)
    gifts_table.column("status", width=130, anchor=tk.W, stretch=False)
    gifts_table.tag_configure("purchased", background=SAGE)

    scrollbar = ttk.Scrollbar(
        table_frame, orient=tk.VERTICAL, command=gifts_table.yview
    )
    gifts_table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    gifts_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    ttk.Button(
        gift_actions,
        text="+ Add Gift",
        style="Primary.TButton",
        command=lambda: add_gift(
            window, planner, people_list, gifts_table, refresh_budget
        ),
    ).pack(side=tk.LEFT)

    ttk.Button(
        gift_actions,
        text="Edit Gift",
        style="Secondary.TButton",
        command=lambda: edit_gift(
            window, planner, people_list, gifts_table, refresh_budget
        ),
    ).pack(side=tk.LEFT, padx=(8, 0))

    ttk.Button(
        gift_actions,
        text="Toggle Purchased",
        style="Secondary.TButton",
        command=lambda: toggle_purchased(window, planner, people_list, gifts_table),
    ).pack(side=tk.LEFT, padx=(8, 0))

    # Unsaved changes and file actions
    # Save the list and update the snapshot used to detect unsaved changes.
    def save_current_list():
        nonlocal saved_planner
        if not save_list(window, planner):
            return False

        saved_planner = deepcopy(planner)
        return True

    # Return whether the current list can be closed or replaced.
    def confirm_unsaved_changes():
        # A saved or freshly opened list can be replaced or closed without a prompt.
        if planner == saved_planner:
            return True

        choice = messagebox.askyesnocancel(
            "Unsaved Changes",
            "Save your changes before continuing?\n\n"
            "Yes: Save the current list\n"
            "No: Continue without saving\n"
            "Cancel: Keep the current list open",
            parent=window,
        )
        if choice is None:
            return False
        if choice:
            return save_current_list()
        return True

    # Resolve unsaved changes before loading a different list.
    def open_current_list():
        nonlocal saved_planner
        # Reset the saved snapshot after a successful open. A canceled open keeps it.
        if confirm_unsaved_changes() and open_list(
            window, planner, people_list, gifts_table, refresh_budget
        ):
            saved_planner = deepcopy(planner)

    # Close the main window after the unsaved-changes check succeeds.
    def close_window():
        if confirm_unsaved_changes():
            window.destroy()

    ttk.Button(
        header, text="Save List", style="HeaderSave.TButton", command=save_current_list
    ).pack(side=tk.RIGHT)
    ttk.Button(
        header, text="Open List", style="HeaderOpen.TButton", command=open_current_list
    ).pack(side=tk.RIGHT, padx=(0, 8))

    # Route the window close button through the same unsaved-changes check as Open.
    window.protocol("WM_DELETE_WINDOW", close_window)
    people_list.bind(
        "<<ListboxSelect>>",
        lambda event: refresh_gifts(planner, people_list, gifts_table),
    )

    show_splash(window)
    window.mainloop()


if __name__ == "__main__":
    main()