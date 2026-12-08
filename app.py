'''
Diego Eusse
CS 319
Professor: Ankit Agrawal 
Decemeber 7, 2026
School IT Equipment Inventory Tracker
A simple softare application to track the inventory of IT equipment in a school district. 
The program allows users to register new equipment, view the inventory, and search for specific items by asset tag. It also provides a summary of equipment counts by school and allows for the unassignment and deletion of equipment records.
'''

#First importing SQLite3 and Tkinter libraries to use in the program.
import sqlite3
import tkinter as tk

from tkinter import messagebox, ttk
# Importing people search classes for DIP SOLID Principle
from people_search import PeopleSearchService, SQLitePeopleSearch

people_service = PeopleSearchService(SQLitePeopleSearch())

from database import (SCHOOLS, create_table, add_equipment, view_equipment,
                      school_counts, add_demo_equipment, unassign_equipment,
                      delete_equipment, search_equipment, search_people,
                      assign_equipment, update_equipment)

#saving the equipment information entered by the user into the database.
def save_equipment():
    asset_tag = asset_entry.get().strip()
    equipment_type = type_choice.get()
    model = model_entry.get().strip()
    school = school_choice.get()

    if asset_tag == "" or model == "":
        messagebox.showerror("Missing information", "Enter an asset tag and model.")
        return

    try:
        add_equipment(asset_tag, equipment_type, model, school)
    except sqlite3.IntegrityError:
        messagebox.showerror("Duplicate", "That asset tag already exists.")
        return

    asset_entry.delete(0, tk.END)
    model_entry.delete(0, tk.END)
    refresh_screen()
    messagebox.showinfo("Saved", "Equipment registered successfully!")

#displaying the equipment information in the table on the GUI.
def show_equipment():
    for item in equipment_table.get_children():
        equipment_table.delete(item)

    selected_school = filter_choice.get()
    selected_type = type_filter.get()
    
#Alternate row colors for better visuals
    for index, record in enumerate(view_equipment(selected_school, selected_type)):
        if index % 2 == 0:
             tag = "even"
        else:
             tag = "odd"

        equipment_table.insert("", tk.END, values=record, tags=(tag,))


def find_equipment():
    asset_tag = search_entry.get().strip()
    
    #displays error not eentering a asset tag to search for.
    if asset_tag == "":
        messagebox.showerror("Missing information", "Enter an asset tag to search.")
        return

    record = search_equipment(asset_tag)

    if record is None:
        messagebox.showinfo("Not found", "No equipment found with that asset tag.")
        return

    filter_choice.set("All Schools")
    type_filter.set("All Types")

    for item in equipment_table.get_children():
        equipment_table.delete(item)

    equipment_table.insert("", tk.END, values=record)


def clear_search():
    search_entry.delete(0, tk.END)
    person_search_entry.delete(0, tk.END)
    show_equipment()
    
#displayng the equiment records in the inverntory table  (SOLID Principle "SRP")
def display_result(records):
    
    #clear the existing equipment list
    for item in equipment_table.get_children():
        equipment_table.delete(item)
        
    #display new records
    for record in records:
        equipment_table.insert("", tk.END, values=record)
    
def find_person():
    name_or_id = person_search_entry.get().strip()
    
    if name_or_id =="":
        messagebox.showerror("Missing information", "Enter a name or ID to search.")
        return
    
    records = people_service.find(name_or_id)
    
    if len(records) == 0:
        messagebox.showinfo("Not found", "No equipment found assigned to that person.")
        return
    
    display_result(records)
  
    
def show_school_counts():
    for index, row in enumerate(school_counts()):
        school, total, available, assigned, repair = row
        count_labels[index].config(text=f"{total:>5}      {available:>8}      {assigned:>8}      {repair:>6}")


def refresh_screen():
    show_equipment()
    show_school_counts()


def load_demo_data():
    add_demo_equipment()
    refresh_screen()
    messagebox.showinfo("Demo records", "Demo equipment records were added for six schools.")


def get_selected_asset_tag():
    selected = equipment_table.selection()
    if not selected:
        messagebox.showwarning("Select equipment", "Select a row in the equipment list first.")
        return None
    return equipment_table.item(selected[0], "values")[0]

# Opens a window to assign equipment to a staff member or student
def open_assignment_window():
    asset_tag = get_selected_asset_tag()

    if asset_tag is None:
        return

    #Check that the selected equipment is available
    record = search_equipment(asset_tag)

    if record is None or record[4] != "Available":
        messagebox.showerror("Not available", "Only available equipment can be assigned.")
        return

    # Create the assignment pop-up window
    assignment_window = tk.Toplevel(window)
    assignment_window.title("Assign Equipment")
    assignment_window.geometry("350x320")
    assignment_window.resizable(False, False)
    assignment_window.transient(window)
    assignment_window.grab_set()

    #Displays the selected equipment asset tag
    tk.Label(assignment_window, text="Assign Equipment",
             font=("Arial", 16, "bold")).pack(pady=10)

    tk.Label(assignment_window, text=f"Asset Tag: {asset_tag}").pack()

    # Promtps to enter the student or staff member's name
    tk.Label(assignment_window, text="Student/Staff Name:").pack(pady=(10, 0))
    name_entry = tk.Entry(assignment_window, width=30)
    name_entry.pack()

    # input  the student or staff member's ID
    tk.Label(assignment_window, text="Student/Staff ID:").pack(pady=(10, 0))
    id_entry = tk.Entry(assignment_window, width=30)
    id_entry.pack()

    # Select whether the person is a student or staff member
    tk.Label(assignment_window, text="Role:").pack(pady=(10, 0))
    role_choice = tk.StringVar(value="Student")
    tk.OptionMenu(assignment_window, role_choice, "Student", "Staff").pack()

    # Save the assignment information to the database
    def save_assignment():
        name = name_entry.get().strip()
        person_id = id_entry.get().strip()
        role = role_choice.get()

        if name == "" or person_id == "":
            messagebox.showerror("Missing information",
                                 "Enter a name and ID.",
                                 parent=assignment_window)
            return

        if assign_equipment(asset_tag, name, role, person_id):
            assignment_window.destroy()
            refresh_screen()
            messagebox.showinfo("Assigned", "Equipment assigned successfully.")
        else:
            messagebox.showerror("Assignment failed",
                                 "Unable to assign equipment.",
                                 parent=assignment_window)

    # Buttons to save or cancel the assignment
    buttons = tk.Frame(assignment_window)
    buttons.pack(pady=15)

    tk.Button(buttons, text="Assign Equipment",
              command=save_assignment).pack(side="left", padx=5)

    tk.Button(buttons, text="Cancel",
              command=assignment_window.destroy).pack(side="left", padx=5)

# Opens a window to update existing equipment
def open_edit_window():
    asset_tag = get_selected_asset_tag()

    if asset_tag is None:
        return

    record = search_equipment(asset_tag)

#check if the equiemnt is available or in repair before allowing the user to edit it.
    if record is None or record[4] not in ("Available", "Repair"):
        messagebox.showerror("Cannot edit", "Unassign equipment before editing.")
        return

    edit_window = tk.Toplevel(window)
    edit_window.title("Edit Equipment")
    edit_window.geometry("350x320")
    edit_window.transient(window)
    edit_window.grab_set()

    tk.Label(edit_window, text=f"Asset Tag: {asset_tag}",
             font=("Arial", 14, "bold")).pack(pady=10)

    #dispaying the existing equipment model
    tk.Label(edit_window, text="Model:").pack()
    edit_model = tk.Entry(edit_window, width=30)
    edit_model.insert(0, record[2])
    edit_model.pack(pady=5)

    # Select the school location
    tk.Label(edit_window, text="School:").pack()
    edit_school = tk.StringVar(value=record[3])
    tk.OptionMenu(edit_window, edit_school, *SCHOOLS).pack(pady=5)

    # Select the equipment status
    tk.Label(edit_window, text="Status:").pack()
    edit_status = tk.StringVar(value=record[4])
    tk.OptionMenu(edit_window, edit_status, "Available", "Repair").pack(pady=5)

    #now save the updated equipment information
    def save_changes():
        if update_equipment(asset_tag, edit_model.get(),
                            edit_school.get(), edit_status.get()):
            edit_window.destroy()
            refresh_screen()
            messagebox.showinfo("Updated", "Equipment updated successfully.")
        else:
            messagebox.showerror("Error", "Unable to update equipment.",
                                 parent=edit_window)

    tk.Button(edit_window, text="Save Changes",
              command=save_changes).pack(pady=10)

def remove_assignment():
    asset_tag = get_selected_asset_tag()
    if asset_tag is None:
        return

    if unassign_equipment(asset_tag):
        refresh_screen()
        messagebox.showinfo("Assignment removed", "Equipment is now Available.")
    else:
        messagebox.showerror("Not assigned", "This equipment is not currently assigned.")


def remove_equipment():
    asset_tag = get_selected_asset_tag()
    if asset_tag is None:
        return

    confirmed = messagebox.askyesno(
        "Delete equipment", f"Permanently remove {asset_tag} from the database?"
    )
    if not confirmed:
        return

    if delete_equipment(asset_tag):
        refresh_screen()
        messagebox.showinfo("Equipment deleted", f"{asset_tag} was removed.")
    else:
        messagebox.showerror("Not found", "This equipment record was not found.")

#Now creating the main window of the applicaiton
create_table()

# Updates the main window of the application and sets its title and size.
window = tk.Tk()
window.title("School IT Equipment Inventory Tracker")
window.geometry("1250x800")
window.configure(bg="#E9EEF4")

# Creates a styled header for the application
heading = tk.Frame(window, bg="#203A59")
heading.pack(fill="x", pady=(0, 12))

tk.Label(heading, text="School IT Equipment Inventory Tracker",
         font=("Arial", 20, "bold"), bg="#203A59",
         fg="white").pack(pady=(15, 5))

tk.Label(heading, text="District Technology Department | Inventory Management",
         font=("Arial", 10), bg="#203A59",
         fg="#DCE6F1").pack(pady=(0, 15))

#top section of the application
top = tk.Frame(window)
top.pack(fill="x", padx=15)

#equipment registration section.
registration = tk.LabelFrame(top, text="Register Equipment", padx=15, pady=8)
registration.pack(side="left", fill="both", padx=(0, 12))

# Allows the user to enter the equipment's asset tag.
tk.Label(registration, text="Asset Tag:").pack(anchor="w")
asset_entry = tk.Entry(registration, width=31)
asset_entry.pack(pady=(0, 8))

# Creates a dropdown menu for selecting the equipment type.
tk.Label(registration, text="Equipment Type:").pack(anchor="w")
type_choice = tk.StringVar(value="Chromebook")
tk.OptionMenu(registration, type_choice, "Chromebook", "Laptop", "Projector", "Camera", "Other").pack(anchor="w", pady=(0, 8))


#Allows user to select model of the equipment and the school it belongs to.
tk.Label(registration, text="Model (e.g. Dell 3100, HP, ASUS):").pack(anchor="w")
model_entry = tk.Entry(registration, width=31)
model_entry.pack(pady=(0, 8))

#Dropdown menu
tk.Label(registration, text="School:").pack(anchor="w")
school_choice = tk.StringVar(value=SCHOOLS[0])
tk.OptionMenu(registration, school_choice, *SCHOOLS).pack(anchor="w", pady=(0, 8))

tk.Button(registration, text="Add Equipment", command=save_equipment).pack(anchor="w", pady=4)

summary = tk.LabelFrame(top, text="Chromebooks by School", padx=12, pady=10)
summary.pack(side="left", fill="both", expand=True)

tk.Label(summary, text="School", font=("Arial", 10, "bold"), width=15, anchor="w").grid(row=0, column=0, sticky="w")
tk.Label(summary, text="Total       Available       Assigned       Repair", font=("Consolas", 10, "bold")).grid(row=0, column=1, sticky="w")

#loops throught the list of schools in order to display 
count_labels = []
for index, school in enumerate(SCHOOLS):
    tk.Label(summary, text=school, width=15, anchor="w").grid(row=index + 1, column=0, pady=9, sticky="w")
    label = tk.Label(summary, text="", font=("Consolas", 10), anchor="w")
    label.grid(row=index + 1, column=1, sticky="w")
    count_labels.append(label)

tk.Label(summary, text="Totals count Chromebooks only; other equipment appears below.", fg="gray").grid(
    row=7, column=0, columnspan=2, pady=(10, 0), sticky="w")

#Window section for displaing the inventory 
inventory = tk.LabelFrame(window, text="Equipment Inventory", padx=10, pady=8)
inventory.pack(fill="both", expand=True, padx=15, pady=12)

#Allows the user to filter equipment by school.
controls = tk.Frame(inventory)
controls.pack(fill="x", pady=(0, 8))

tk.Label(controls, text="Show school:").pack(side="left")
filter_choice = tk.StringVar(value="All Schools")
filter_menu = ttk.Combobox(controls, textvariable=filter_choice, values=["All Schools"] + SCHOOLS + ["Unassigned"], state="readonly", width=16)
filter_menu.pack(side="left", padx=7)
filter_menu.bind("<<ComboboxSelected>>", lambda event: show_equipment())

tk.Label(controls, text="Equipment:").pack(side="left", padx=(10, 0))
type_filter = tk.StringVar(value="All Types")
type_menu = ttk.Combobox(controls, textvariable=type_filter,
                         values=["All Types", "Chromebook", "Laptop", "Projector", "Camera", "Other"],
                         state="readonly", width=14)
type_menu.pack(side="left", padx=7)
type_menu.bind("<<ComboboxSelected>>", lambda event: show_equipment())

#Buttons for refreshing the screen, unassigning selected equipment, deleting selected equipment, and adding demo records.
tk.Button(controls, text="Refresh", command=refresh_screen).pack(side="left", padx=5)
tk.Button(controls, text="Assign Selected", command=open_assignment_window).pack(side="left", padx=5)
tk.Button(controls, text="Edit Selected", command=open_edit_window).pack(side="left", padx=5)
tk.Button(controls, text="Unassign Selected", command=remove_assignment).pack(side="left", padx=5)
tk.Button(controls, text="Delete Selected", command=remove_equipment).pack(side="left", padx=5)
tk.Button(controls, text="Add Demo Records", command=load_demo_data).pack(side="right")

search_area = tk.Frame(inventory)
search_area.pack(fill="x", pady=(0, 8))
tk.Label(search_area, text="Search Asset Tag:").pack(side="left")
search_entry = tk.Entry(search_area, width=25)
search_entry.pack(side="left", padx=7)
tk.Button(search_area, text="Search", command=find_equipment).pack(side="left", padx=4)
tk.Button(search_area, text="Show All", command=clear_search).pack(side="left", padx=4)

# Search for students or staff using their name or ID
people_area = tk.Frame(inventory)
people_area.pack(fill="x", pady=(0, 8))

tk.Label(people_area, text="Search Student/Staff:").pack(side="left")

person_search_entry = tk.Entry(people_area, width=25)
person_search_entry.pack(side="left", padx=7)

tk.Button(people_area, text="Search Person", command=find_person).pack(side="left", padx=4)

columns = ("Asset Tag", "Type", "Model", "School", "Status", "Assigned To", "Role", "Assigned ID")

#Improve the appearance of the equipment inventory table
style = ttk.Style()
style.theme_use("clam")

style.configure("Treeview", rowheight=27,
                font=("Arial", 10))

style.configure("Treeview.Heading",
                background="#203A59",
                foreground="white",
                font=("Arial", 10, "bold"))

style.map("Treeview",
          background=[("selected", "#2563A6")],
          foreground=[("selected", "white")])

equipment_table = ttk.Treeview(inventory, columns=columns, show="headings", height=11)

#Adding alternating colors to the inventory table
equipment_table.tag_configure("even", background="#FFFFFF")
equipment_table.tag_configure("odd", background="#E9EEF4")

widths = (145, 100, 190, 110, 95, 160, 100, 110)
for index, column in enumerate(columns):
    equipment_table.heading(column, text=column)
    equipment_table.column(column, width=widths[index], minwidth=70)
    
 #Adding a vertical scrollbar
scrollbar = ttk.Scrollbar(inventory, orient="vertical",
                          command=equipment_table.yview)

equipment_table.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
equipment_table.pack(side="left", fill="both", expand=True)

refresh_screen()
window.mainloop()
