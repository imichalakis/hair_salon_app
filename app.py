import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import os
from database import insert_customer, get_all_customers, delete_customer, search_customers, get_connection, update_customer

# Will be set by main.py to avoid circular imports
create_main_menu = None


def normalize_input_date(s):
    """Normalize user input date to 'd-m-yyyy' (no leading zeros).
    Accepts 'd-m-yyyy', 'dd-mm-yyyy', or 'yyyy-mm-dd'. Raises ValueError on bad format.
    """
    if not s:
        return ""
    s = s.strip()
    s = s.replace('/', '-').replace('.', '-')
    parts = s.split('-')
    if len(parts) != 3:
        raise ValueError('Invalid date format')
    # detect yyyy-mm-dd
    if len(parts[0]) == 4 and parts[0].isdigit():
        y = parts[0]
        m = parts[1]
        d = parts[2]
    else:
        d = parts[0]
        m = parts[1]
        y = parts[2]
    if not (y.isdigit() and m.isdigit() and d.isdigit()):
        raise ValueError('Invalid date parts')
    yi = int(y)
    mi = int(m)
    di = int(d)
    if yi < 1900 or yi > 9999:
        raise ValueError('Invalid year')
    if mi < 1 or mi > 12:
        raise ValueError('Invalid month')
    if di < 1 or di > 31:
        raise ValueError('Invalid day')
    return f"{di}-{mi}-{yi}"


def format_for_display(s):
    """Format stored date (any of yyyy-mm-dd or d-m-yyyy) to 'd-m-yyyy' for UI.
    Returns '-' for empty/None.
    """
    if not s:
        return "-"
    try:
        return normalize_input_date(s)
    except ValueError:
        # If normalization fails, return original string
        return s

def create_customer_form(root, form_frame):
    """Create customer form widgets in the given frame"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # --- Title ---
    ttk.Label(form_frame, text="Προσθήκη Πελάτη", font=("Arial", 14, "bold")).pack(pady=10)
    
    # --- Πεδία Φόρμας ---
    ttk.Label(form_frame, text="Ονοματεπώνυμο:").pack(pady=5)
    entry_name = ttk.Entry(form_frame, width=40)
    entry_name.pack()

    ttk.Label(form_frame, text="Τηλέφωνο:").pack(pady=5)
    entry_phone = ttk.Entry(form_frame, width=40)
    entry_phone.pack()

    ttk.Label(form_frame, text="Ημ/νία τελευταίας επίσκεψης (dd-mm-yyyy — ευέλικτη εισαγωγή)").pack(pady=5)
    entry_date = ttk.Entry(form_frame, width=40)
    entry_date.pack()

    ttk.Label(form_frame, text="Ημ/νία γέννησης (dd-mm-yyyy — ευέλικτη εισαγωγή)").pack(pady=5)
    entry_birth = ttk.Entry(form_frame, width=40)
    entry_birth.pack()

    ttk.Label(form_frame, text="Τι έκανε/Υπηρεσία:").pack(pady=5)
    entry_service = ttk.Entry(form_frame, width=40)
    entry_service.pack()

    # --- Κουμπιά ---
    def save_customer():
        # Normalize dates to dd-mm-yyyy (no leading zeros) and validate
        try:
            last_visit_norm = normalize_input_date(entry_date.get())
            birth_norm = normalize_input_date(entry_birth.get())
        except ValueError as e:
            messagebox.showerror("Σφάλμα ημερομηνίας", f"Μη έγκυρη ημερομηνία: {e}")
            return

        insert_customer(
            entry_name.get(),
            entry_phone.get(),
            last_visit_norm,
            entry_service.get(),
            birth_norm
        )
        show_main_menu(root, form_frame)

    button_frame = ttk.Frame(form_frame)
    button_frame.pack(pady=20)
    
    ttk.Button(button_frame, text="Αποθήκευση", command=save_customer).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="Ακύρωση", command=lambda: show_main_menu(root, form_frame)).pack(side=tk.LEFT, padx=5)


def open_customer_form(root, form_frame):
    """Show the customer form"""
    create_customer_form(root, form_frame)
    form_frame.pack(fill=tk.BOTH, expand=True)


def show_main_menu(root, form_frame):
    """Hide the form and show main menu"""
    # Hide current contents then ensure the container is shown and
    # recreate the main menu inside it so the UI becomes visible again.
    form_frame.pack_forget()
    form_frame.pack(fill=tk.BOTH, expand=True)
    if callable(create_main_menu):
        create_main_menu(root, form_frame)


def view_all_customers(root, form_frame):
    """Display all customers in a treeview"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # --- Title ---
    ttk.Label(form_frame, text="Όλοι οι Πελάτες", font=("Arial", 14, "bold")).pack(pady=10)
    
    # --- Treeview for customers ---
    tree_frame = ttk.Frame(form_frame)
    tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # Create scrollbars
    vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
    hsb = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
    
    tree = ttk.Treeview(tree_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο", "Γέννηση", "Τελευταία Επίσκεψη", "Υπηρεσία"), 
                        height=12, yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    vsb.config(command=tree.yview)
    hsb.config(command=tree.xview)
    
    # Define column headings and widths
    # Hide the tree's first column and show only headings
    tree['show'] = 'headings'
    # Make columns resizable and slightly wider so service text is visible
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=30, stretch=True)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden internal ID
    tree.column("Όνομα", anchor=tk.W, width=160, minwidth=80, stretch=True)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Γέννηση", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Τελευταία Επίσκεψη", anchor=tk.CENTER, width=140, minwidth=80, stretch=True)
    tree.column("Υπηρεσία", anchor=tk.W, width=200, minwidth=120, stretch=True)
    
    tree.heading("#0", text="", anchor=tk.W)
    tree.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    tree.heading("Γέννηση", text="Ημ. Γέννησης", anchor=tk.CENTER)
    tree.heading("Τελευταία Επίσκεψη", text="Τελευταία Επίσκεψη", anchor=tk.CENTER)
    tree.heading("Υπηρεσία", text="Υπηρεσία", anchor=tk.W)
    
    # Fetch and display all customers
    customers = get_all_customers()
    for customer in customers:
        # customers selected as: id, seq, full_name, phone, birthdate, last_visit, service
        birth_val = format_for_display(customer[4])
        last_visit_val = format_for_display(customer[5])
        service_val = customer[6] if customer[6] is not None and customer[6] != "" else "-"
        # show seq (Α/Α) then id then name, phone, birth, last_visit, service
        tree.insert("", tk.END, values=(customer[1], customer[0], customer[2], customer[3], birth_val, last_visit_val, service_val))

    # Allow double-click on a row to view/edit details inside the same frame
    def on_row_double_click(event):
        sel = tree.selection()
        if not sel:
            return
        item = sel[0]
        vals = tree.item(item, 'values')
        try:
            # id is the second column now
            cid = int(vals[1])
        except Exception:
            return
        edit_customer_view(root, form_frame, cid)

    tree.bind('<Double-1>', on_row_double_click)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    tree_frame.grid_rowconfigure(0, weight=1)
    tree_frame.grid_columnconfigure(0, weight=1)
    
    # --- Action buttons (Edit / Delete / Back / Export / Delete All) ---
    button_frame = ttk.Frame(form_frame)
    button_frame.pack(pady=10)

    def get_selected_id():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη από τη λίστα")
            return None
        item = sel[0]
        vals = tree.item(item, 'values')
        try:
            # id is the second column (index 1)
            return int(vals[1])
        except Exception:
            return None

    def edit_selected():
        cid = get_selected_id()
        if cid is not None:
            edit_customer_view(root, form_frame, cid)

    def delete_selected():
        cid = get_selected_id()
        if cid is None:
            return
        if messagebox.askyesno("Επιβεβαίωση", "Είστε σίγουρος ότι θέλετε να διαγράψετε αυτόν τον πελάτη;"):
            delete_customer(cid)
            messagebox.showinfo("Επιτυχία", "Ο πελάτης διαγράφηκε επιτυχώς")
            # Refresh list
            view_all_customers(root, form_frame)

    # Export to PDF helper
    def export_to_pdf():
        customers = get_all_customers()
        if not customers:
            messagebox.showinfo("Πληροφορία", "Δεν υπάρχουν πελάτες για εξαγωγή.")
            return

        filename = filedialog.asksaveasfilename(defaultextension=".pdf",
                                                filetypes=[("PDF files", "*.pdf")],
                                                initialfile="customers.pdf")
        if not filename:
            return

        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
        except ImportError:
            messagebox.showerror("Απαιτούμενο πακέτο",
                                 "Η εξαγωγή σε PDF απαιτεί το πακέτο reportlab.\nΕγκαταστήστε το με:\n\npip install reportlab")
            return

        # try to find a TTF that supports Greek; fallback to Helvetica
        font_path_candidates = [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\ARIALUNI.TTF",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf"
        ]
        font_path = next((p for p in font_path_candidates if os.path.exists(p)), None)
        pdf_font = "Helvetica"
        if font_path:
            try:
                pdfmetrics.registerFont(TTFont('AppFont', font_path))
                pdf_font = 'AppFont'
            except Exception:
                pdf_font = "Helvetica"

        c = canvas.Canvas(filename, pagesize=A4)
        w, h = A4
        y = h - 50
        c.setFont(pdf_font, 14)
        c.drawString(50, y, "Λίστα Πελατών")
        y -= 30
        c.setFont(pdf_font, 9)
        header = "Α/Α  Όνομα  Τηλέφωνο  Ημ. Γέννησης  Τελευταία Επίσκεψη  Υπηρεσία"
        c.drawString(50, y, header)
        y -= 18

        for cust in customers:
            if y < 80:
                c.showPage()
                y = h - 50
                c.setFont(pdf_font, 9)
            # cust: id, seq, full_name, phone, birthdate, last_visit, service
            birth_val = format_for_display(cust[4])
            last_val = format_for_display(cust[5])
            service_val = cust[6] if cust[6] else "-"
            line = f"{cust[1]}  {cust[2]}  {cust[3]}  {birth_val}  {last_val}  {service_val}"
            # truncate if too long to avoid overflow
            max_len = 160
            if len(line) > max_len:
                line = line[:max_len-3] + "..."
            c.drawString(50, y, line)
            y -= 14

        c.save()
        messagebox.showinfo("Επιτυχία", f"Η λίστα αποθηκεύτηκε σε PDF:\n{filename}")
        try:
            # open containing folder on Windows
            os.startfile(os.path.dirname(filename))
        except Exception:
            pass

    # Delete all helper (destructive)
    def delete_all_confirm():
        ans = messagebox.askyesno("Προειδοποίηση", "Θέλετε να διαγράψετε ΟΛΟΥΣ τους πελάτες; Αυτή η ενέργεια δεν αναιρείται.")
        if not ans:
            return
        resp = simpledialog.askstring("Επιβεβαίωση", "Για επιβεβαίωση, πληκτρολογήστε: DELETE")
        if resp != "DELETE":
            messagebox.showinfo("Ακύρωση", "Μη έγκυρη επιβεβαίωση. Η διαγραφή ακυρώθηκε.")
            return
        # perform clear and reset
        from database import clear_customers_and_reset_sequence
        clear_customers_and_reset_sequence()
        messagebox.showinfo("Επιτυχία", "Όλοι οι πελάτες διαγράφηκαν και το ID επαναφέρθηκε.")
        view_all_customers(root, form_frame)

    ttk.Button(button_frame, text="✏️ Επεξεργασία", command=edit_selected).pack(side=tk.LEFT, padx=6)
    ttk.Button(button_frame, text="🗑️ Διαγραφή", command=delete_selected).pack(side=tk.LEFT, padx=6)
    ttk.Button(button_frame, text="← Πίσω", command=lambda: show_main_menu(root, form_frame)).pack(side=tk.LEFT, padx=6)
    # PDF export button
    ttk.Button(button_frame, text="Αποθήκευση PDF", command=export_to_pdf).pack(side=tk.LEFT, padx=6)
    # Delete all button (red)
    tk.Button(button_frame, text="Διαγραφή όλων", bg="red", fg="white", command=delete_all_confirm).pack(side=tk.LEFT, padx=6)


def search_customer_view(root, form_frame):
    """Search for customers"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # --- Title ---
    ttk.Label(form_frame, text="Αναζήτηση Πελάτη", font=("Arial", 14, "bold")).pack(pady=10)
    
    # --- Search input ---
    ttk.Label(form_frame, text="Αναζήτηση κατά όνομα ή τηλέφωνο:").pack(pady=5)
    search_entry = ttk.Entry(form_frame, width=40)
    search_entry.pack(pady=5)
    
    # --- Results treeview ---
    results_frame = ttk.Frame(form_frame)
    results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(results_frame, orient=tk.VERTICAL)
    tree = ttk.Treeview(results_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο", "Γέννηση", "Τελευταία Επίσκεψη", "Υπηρεσία"), 
                        height=10, yscrollcommand=vsb.set)
    vsb.config(command=tree.yview)
    
    tree['show'] = 'headings'
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=30, stretch=True)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden internal ID
    tree.column("Όνομα", anchor=tk.W, width=160, minwidth=80, stretch=True)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Γέννηση", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Τελευταία Επίσκεψη", anchor=tk.CENTER, width=140, minwidth=80, stretch=True)
    tree.column("Υπηρεσία", anchor=tk.W, width=200, minwidth=120, stretch=True)
    
    tree.heading("#0", text="", anchor=tk.W)
    tree.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    tree.heading("Γέννηση", text="Ημ. Γέννησης", anchor=tk.CENTER)
    tree.heading("Τελευταία Επίσκεψη", text="Τελευταία Επίσκεψη", anchor=tk.CENTER)
    tree.heading("Υπηρεσία", text="Υπηρεσία", anchor=tk.W)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    results_frame.grid_rowconfigure(0, weight=1)
    results_frame.grid_columnconfigure(0, weight=1)
    
    # --- Search function ---
    def perform_search():
        # Clear previous results
        for item in tree.get_children():
            tree.delete(item)
        
        query = search_entry.get()
        if not query:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ εισάγετε όνομα ή τηλέφωνο")
            return
        
        results = search_customers(query)
        if not results:
            messagebox.showinfo("Αποτέλεσμα", "Δεν βρέθηκε κανένας πελάτης")
        else:
            for customer in results:
                # results selected as: id, seq, full_name, phone, birthdate, last_visit, service
                birth_val = format_for_display(customer[4])
                last_visit_val = format_for_display(customer[5])
                service_val = customer[6] if customer[6] is not None and customer[6] != "" else "-"
                tree.insert("", tk.END, values=(customer[1], customer[0], customer[2], customer[3], birth_val, last_visit_val, service_val))

            # Bind double-click to edit in-place as well
            def on_search_row_double_click(event):
                sel = tree.selection()
                if not sel:
                    return
                item = sel[0]
                vals = tree.item(item, 'values')
                try:
                    cid = int(vals[1])
                except Exception:
                    return
                edit_customer_view(root, form_frame, cid)

            tree.bind('<Double-1>', on_search_row_double_click)
    
    # --- Buttons ---
    button_frame = ttk.Frame(form_frame)
    button_frame.pack(pady=10)
    ttk.Button(button_frame, text="🔍 Αναζήτηση", command=perform_search).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="← Πίσω", command=lambda: show_main_menu(root, form_frame)).pack(side=tk.LEFT, padx=5)


def delete_customer_view(root, form_frame):
    """Delete a customer by name search"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # --- Title ---
    ttk.Label(form_frame, text="Διαγραφή Πελάτη", font=("Arial", 14, "bold")).pack(pady=10)
    
    # --- Search by name ---
    ttk.Label(form_frame, text="Αναζήτηση πελάτη κατά όνομα:").pack(pady=5)
    search_entry = ttk.Entry(form_frame, width=40)
    search_entry.pack(pady=5)
    
    # --- Results treeview ---
    results_frame = ttk.Frame(form_frame)
    results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(results_frame, orient=tk.VERTICAL)
    tree = ttk.Treeview(results_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο"), 
                        height=8, yscrollcommand=vsb.set)
    vsb.config(command=tree.yview)
    
    tree['show'] = 'headings'
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=30, stretch=True)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden
    tree.column("Όνομα", anchor=tk.W, width=200, minwidth=100, stretch=True)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    
    tree.heading("#0", text="", anchor=tk.W)
    tree.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    results_frame.grid_rowconfigure(0, weight=1)
    results_frame.grid_columnconfigure(0, weight=1)
    
    # --- Search function ---
    def perform_search():
        # Clear previous results
        for item in tree.get_children():
            tree.delete(item)
        
        query = search_entry.get()
        if not query:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ εισάγετε όνομα")
            return
        
        results = search_customers(query)
        if not results:
            messagebox.showinfo("Αποτέλεσμα", "Δεν βρέθηκε κανένας πελάτης")
        else:
            for customer in results:
                # results selected as: id, seq, full_name, phone, birthdate, last_visit, service
                tree.insert("", tk.END, values=(customer[1], customer[0], customer[2], customer[3]))
    
    # --- Delete function ---
    def confirm_delete():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη από τη λίστα")
            return
        
        item = sel[0]
        vals = tree.item(item, 'values')
        try:
            cid = int(vals[1])  # id is the second column
            name = vals[2]
        except Exception:
            return
        
        if messagebox.askyesno("Επιβεβαίωση", f"Είστε σίγουρος ότι θέλετε να διαγράψετε τον/την {name};"):
            delete_customer(cid)
            messagebox.showinfo("Επιτυχία", "Ο πελάτης διαγράφηκε επιτυχώς")
            show_main_menu(root, form_frame)
    
    # --- Buttons ---
    button_frame = ttk.Frame(form_frame)
    button_frame.pack(pady=10)
    ttk.Button(button_frame, text="🔍 Αναζήτηση", command=perform_search).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="🗑️ Διαγραφή", command=confirm_delete).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="← Πίσω", command=lambda: show_main_menu(root, form_frame)).pack(side=tk.LEFT, padx=5)


def edit_customer_view(root, form_frame, customer_id):
    """Show an edit/details form for a single customer inside the same form_frame"""
    # Fetch customer from DB to ensure latest data
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, seq, full_name, phone, birthdate, last_visit, service FROM customers WHERE id = ?", (customer_id,))
    customer = cursor.fetchone()
    conn.close()

    if not customer:
        messagebox.showerror("Σφάλμα", "Δεν βρέθηκε πελάτης με αυτό το ID")
        return

    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()

    ttk.Label(form_frame, text=f"Πελάτης — Α/Α {customer[1]}", font=("Arial", 14, "bold")).pack(pady=10)

    ttk.Label(form_frame, text="Ονοματεπώνυμο:").pack(pady=3)
    entry_name = ttk.Entry(form_frame, width=50)
    entry_name.pack()
    entry_name.insert(0, customer[2] or "")

    ttk.Label(form_frame, text="Τηλέφωνο:").pack(pady=3)
    entry_phone = ttk.Entry(form_frame, width=50)
    entry_phone.pack()
    entry_phone.insert(0, customer[3] or "")

    ttk.Label(form_frame, text="Ημ/νία τελευταίας επίσκεψης (dd-mm-yyyy — ευέλικτη εισαγωγή)").pack(pady=3)
    entry_date = ttk.Entry(form_frame, width=50)
    entry_date.pack()
    entry_date.insert(0, format_for_display(customer[5]) if customer[5] else "")

    ttk.Label(form_frame, text="Ημ/νία γέννησης (dd-mm-yyyy — ευέλικτη εισαγωγή)").pack(pady=3)
    entry_birth = ttk.Entry(form_frame, width=50)
    entry_birth.pack()
    entry_birth.insert(0, format_for_display(customer[4]) if customer[4] else "")

    ttk.Label(form_frame, text="Υπηρεσία / Τι έκανε:").pack(pady=3)
    entry_service = ttk.Entry(form_frame, width=50)
    entry_service.pack()
    entry_service.insert(0, customer[6] or "")

    def save_changes():
        # Normalize dates before saving
        try:
            last_visit_norm = normalize_input_date(entry_date.get())
            birth_norm = normalize_input_date(entry_birth.get())
        except ValueError as e:
            messagebox.showerror("Σφάλμα ημερομηνίας", f"Μη έγκυρη ημερομηνία: {e}")
            return

        update_customer(customer[0], entry_name.get(), entry_phone.get(), last_visit_norm, entry_service.get(), birth_norm)
        messagebox.showinfo("Επιτυχία", "Οι αλλαγές αποθηκεύτηκαν")
        # Refresh the view to show updated data
        view_all_customers(root, form_frame)

    btn_frame = ttk.Frame(form_frame)
    btn_frame.pack(pady=12)
    ttk.Button(btn_frame, text="Αποθήκευση αλλαγών", command=save_changes).pack(side=tk.LEFT, padx=6)
    ttk.Button(btn_frame, text="Ακύρωση", command=lambda: view_all_customers(root, form_frame)).pack(side=tk.LEFT, padx=6)
