import tkinter as tk
from tkinter import ttk
import app

root = tk.Tk()
root.title("Maria Michalaki Hair Studio")
root.geometry("800x400")

# Create a main frame for content
content_frame = ttk.Frame(root)
content_frame.pack(fill=tk.BOTH, expand=True)


def create_main_menu(root, form_frame):
    """Create and display the main menu"""
    # Clear previous widgets
    for widget in content_frame.winfo_children():
        widget.destroy()
    
    label = ttk.Label(content_frame, text="Καλωσήρθες στο κομμωτήριο!", font=("Arial", 16))
    label.pack(pady=20)

    # --- Κουμπιά Μενού ---
    btn_add_customer = ttk.Button(content_frame, text="➕ Προσθήκη Πελάτη", 
                                   command=lambda: app.open_customer_form(root, form_frame))
    btn_add_customer.pack(pady=10)
    btn_view_all = ttk.Button(content_frame, text="👥 Εμφάνιση Όλων των Πελατών", 
                              command=lambda: app.view_all_customers(root, form_frame))
    btn_view_all.pack(pady=10)

    btn_search = ttk.Button(content_frame, text="🔍 Αναζήτηση Πελάτη", 
                           command=lambda: app.search_customer_view(root, form_frame))
    btn_search.pack(pady=10)

    btn_delete = ttk.Button(content_frame, text="🗑️ Διαγραφή Πελάτη", 
                           command=lambda: app.delete_customer_view(root, form_frame))
    btn_delete.pack(pady=10)

    btn_exit = ttk.Button(content_frame, text="Έξοδος", command=root.quit)
    btn_exit.pack(pady=10)


# Set the create_main_menu function in app module to avoid circular imports
app.create_main_menu = create_main_menu

# Show main menu initially
create_main_menu(root, content_frame)

root.mainloop()
