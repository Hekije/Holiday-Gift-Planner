import re
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk


# Money validation and display

def parse_money(text):
    match = re.fullmatch(r"\$?([0-9]+)(?:\.([0-9]{1,2}))?", text.strip())
    if not match:
        return None

    dollars, cents = match.groups()
    return int(dollars) * 100 + int((cents or "").ljust(2, "0"))


def format_money(amount_cents):
    sign = "-" if amount_cents < 0 else ""
    dollars, cents = divmod(abs(amount_cents), 100)
    return f"{sign}${dollars:,}.{cents:02d}"


# Budget controls and totals

def update_budget(planner, budget_text):
    # Count gifts for every recipient, regardless of who is selected.
    planned_cents = sum(
        gift["price_cents"]
        for person in planner["people"]
        for gift in person["gifts"]
    )
    budget_cents = planner["budget_cents"]
    remaining_cents = budget_cents - planned_cents

    budget_text.set(
        f"Budget {format_money(budget_cents)}  |  "
        f"Planned {format_money(planned_cents)}  |  "
        f"Remaining {format_money(remaining_cents)}"
    )


def set_budget(window, planner, budget_text):
    amount = simpledialog.askstring("Set Budget", "Enter a budget:", parent=window)
    if amount is None:
        return

    budget_cents = parse_money(amount)
    if budget_cents is None:
        messagebox.showerror(
            "Invalid Budget", "Enter a budget like 50 or $50.00.", parent=window
        )
        return

    planner["budget_cents"] = budget_cents
    update_budget(planner, budget_text)


# People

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


# Gifts

def refresh_gifts(planner, people_list, gifts_list):
    gifts_list.delete(0, tk.END)

    selected = people_list.curselection()
    if not selected:
        return

    person = planner["people"][selected[0]]
    for gift in person["gifts"]:
        price = format_money(gift["price_cents"])
        gifts_list.insert(tk.END, f"{gift['name']} ({price})")


def add_gift(window, planner, people_list, gifts_list, budget_text):
    selected = people_list.curselection()
    if not selected:
        messagebox.showinfo("Select a Person", "Choose a person first.", parent=window)
        return

    name = simpledialog.askstring("Add Gift", "Enter a gift name:", parent=window)
    if name is None:
        return

    name = name.strip()
    if not name:
        messagebox.showerror(
            "Name Required", "Please enter a gift name.", parent=window
        )
        return

    price = simpledialog.askstring("Gift Price", "Enter a price:", parent=window)
    if price is None:
        return

    price_cents = parse_money(price)
    if price_cents is None:
        messagebox.showerror(
            "Invalid Price", "Enter a price like 15 or $19.99.", parent=window
        )
        return

    person = planner["people"][selected[0]]
    person["gifts"].append(
        {"name": name, "price_cents": price_cents, "purchased": False}
    )
    refresh_gifts(planner, people_list, gifts_list)
    update_budget(planner, budget_text)


# Main window and layout

def main():
    window = tk.Tk()
    window.title("Holiday Gift Planner")
    window.geometry("700x450")
    planner = {"budget_cents": 0, "people": []}

    # Budget bar across the top
    budget_bar = ttk.Frame(window, padding=(12, 8))
    budget_bar.pack(side=tk.TOP, fill=tk.X)

    budget_text = tk.StringVar(master=window)
    ttk.Label(budget_bar, textvariable=budget_text).pack(side=tk.LEFT)
    ttk.Button(
        budget_bar,
        text="Set Budget",
        command=lambda: set_budget(window, planner, budget_text),
    ).pack(side=tk.RIGHT)
    update_budget(planner, budget_text)

    # People panel on the left
    people_section = ttk.LabelFrame(window, text="People", padding=10)
    people_section.pack(side=tk.LEFT, fill=tk.Y, padx=12, pady=12)

    people_list = tk.Listbox(people_section, width=25, exportselection=False)
    people_list.pack(fill=tk.BOTH, expand=True)

    ttk.Button(
        people_section,
        text="Add Person",
        command=lambda: add_person(window, planner, people_list),
    ).pack(fill=tk.X, pady=(8, 0))

    # Gifts panel on the right
    gifts_section = ttk.LabelFrame(window, text="Gifts", padding=10)
    gifts_section.pack(fill=tk.BOTH, expand=True, padx=(0, 12), pady=12)

    gifts_list = tk.Listbox(gifts_section, exportselection=False)
    gifts_list.pack(fill=tk.BOTH, expand=True)

    ttk.Button(
        gifts_section,
        text="Add Gift",
        command=lambda: add_gift(
            window, planner, people_list, gifts_list, budget_text
        ),
    ).pack(fill=tk.X, pady=(8, 0))

    # Refresh the gift list when the selected recipient changes.
    people_list.bind(
        "<<ListboxSelect>>",
        lambda event: refresh_gifts(planner, people_list, gifts_list),
    )
    window.mainloop()


if __name__ == "__main__":
    main()