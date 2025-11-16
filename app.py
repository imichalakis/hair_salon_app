import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import os
import datetime
from database import insert_customer, get_all_customers, delete_customer, search_customers, get_connection, update_customer, backup_to_aws_s3, restore_from_aws_s3, list_backups_on_aws, delete_backup_from_aws_s3, delete_all_backups_from_aws_s3, get_aws_config, save_aws_config, test_aws_connection, get_sms_config, save_sms_config, test_sms_connection, send_sms, get_sms_log, log_visit, get_visit_history, get_due_for_visit, get_customer_analytics

# Will be set by main.py to avoid circular imports
create_main_menu = None

# ===== MODERN STYLING CONFIGURATION =====
COLORS = {
    'primary': '#6C63FF',      # Modern purple
    'primary_dark': '#5548E0',
    'secondary': '#FF6584',    # Coral pink
    'success': '#2ECC71',      # Green
    'danger': '#E74C3C',       # Red
    'warning': '#F39C12',      # Orange
    'info': '#3498DB',         # Blue
    'dark': '#2C3E50',         # Dark blue-gray
    'light': '#ECF0F1',        # Light gray
    'white': '#FFFFFF',
    'bg': '#F8F9FA',           # Background
    'text': '#2C3E50',         # Text color
    'text_light': '#7F8C8D',   # Light text
    'border': '#DFE6E9',       # Border color
}

def apply_modern_style():
    """Apply modern styling to ttk widgets"""
    style = ttk.Style()
    style.theme_use('clam')
    
    # Configure Treeview with modern look
    style.configure('Treeview',
                    background=COLORS['white'],
                    foreground=COLORS['text'],
                    rowheight=30,
                    fieldbackground=COLORS['white'],
                    borderwidth=0)
    style.map('Treeview', background=[('selected', COLORS['primary'])])
    style.configure('Treeview.Heading',
                    background=COLORS['primary'],
                    foreground=COLORS['white'],
                    borderwidth=0,
                    font=('Segoe UI', 10, 'bold'))
    style.map('Treeview.Heading',
              background=[('active', COLORS['primary_dark'])])
    
    # Modern Entry fields
    style.configure('Modern.TEntry',
                    fieldbackground=COLORS['white'],
                    borderwidth=2,
                    relief='flat')
    
    # Modern LabelFrame
    style.configure('Modern.TLabelframe',
                    background=COLORS['bg'],
                    borderwidth=0)
    style.configure('Modern.TLabelframe.Label',
                    background=COLORS['bg'],
                    foreground=COLORS['text'],
                    font=('Segoe UI', 11, 'bold'))
    
    # Modern Frame
    style.configure('Modern.TFrame',
                    background=COLORS['bg'])

def create_modern_button(parent, text, command, color='primary', width=None):
    """Create a modern styled button with rounded appearance"""
    bg_color = COLORS.get(color, COLORS['primary'])
    
    # Determine text color based on button color
    if color in ['primary', 'primary_dark', 'secondary', 'success', 'danger', 'dark', 'info']:
        fg_color = COLORS['white']
    else:
        fg_color = COLORS['text']
    
    button = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg_color,
        fg=fg_color,
        font=('Segoe UI', 10, 'bold'),
        relief=tk.FLAT,
        borderwidth=0,
        padx=20,
        pady=10,
        cursor='hand2',
        activebackground=COLORS.get(f'{color}_dark', bg_color),
        activeforeground=fg_color
    )
    
    if width:
        button.config(width=width)
    
    # Hover effect
    def on_enter(e):
        button.config(bg=COLORS.get(f'{color}_dark', bg_color))
    
    def on_leave(e):
        button.config(bg=bg_color)
    
    button.bind('<Enter>', on_enter)
    button.bind('<Leave>', on_leave)
    
    return button

def create_modern_label(parent, text, font_size=10, bold=False, color='text'):
    """Create a modern styled label"""
    font_weight = 'bold' if bold else 'normal'
    return tk.Label(
        parent,
        text=text,
        font=('Segoe UI', font_size, font_weight),
        bg=COLORS['bg'],
        fg=COLORS.get(color, COLORS['text'])
    )

def create_modern_entry(parent, width=40):
    """Create a modern styled entry field"""
    entry = tk.Entry(
        parent,
        font=('Segoe UI', 10),
        bg=COLORS['white'],
        fg=COLORS['text'],
        relief=tk.FLAT,
        borderwidth=2,
        highlightthickness=1,
        highlightbackground=COLORS['border'],
        highlightcolor=COLORS['primary'],
        width=width
    )
    return entry

# Apply modern style on module load
try:
    apply_modern_style()
except:
    pass  # Fallback if styling fails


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
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # Create a card-like container
    card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT, borderwidth=0)
    card.pack(pady=30, padx=50, fill=tk.BOTH, expand=True)
    
    # Add shadow effect with multiple frames
    shadow1 = tk.Frame(form_frame, bg=COLORS['border'], height=2)
    shadow1.place(in_=card, relx=0.02, rely=0.02, relwidth=1, relheight=1)
    card.lift()
    
    # --- Title ---
    title_label = create_modern_label(card, "➕ Προσθήκη Πελάτη", font_size=18, bold=True, color='primary')
    title_label.pack(pady=(20, 30))
    
    # --- Form Fields ---
    create_modern_label(card, "Ονοματεπώνυμο:", font_size=10, bold=True).pack(pady=(10, 5), anchor=tk.W, padx=30)
    entry_name = create_modern_entry(card, width=50)
    entry_name.pack(pady=(0, 10), padx=30, fill=tk.X)

    create_modern_label(card, "Τηλέφωνο:", font_size=10, bold=True).pack(pady=(10, 5), anchor=tk.W, padx=30)
    entry_phone = create_modern_entry(card, width=50)
    entry_phone.pack(pady=(0, 10), padx=30, fill=tk.X)

    create_modern_label(card, "Ημ/νία τελευταίας επίσκεψης (dd-mm-yyyy):", font_size=10, bold=True).pack(pady=(10, 5), anchor=tk.W, padx=30)
    entry_date = create_modern_entry(card, width=50)
    entry_date.pack(pady=(0, 10), padx=30, fill=tk.X)

    create_modern_label(card, "Ημ/νία γέννησης (dd-mm-yyyy):", font_size=10, bold=True).pack(pady=(10, 5), anchor=tk.W, padx=30)
    entry_birth = create_modern_entry(card, width=50)
    entry_birth.pack(pady=(0, 10), padx=30, fill=tk.X)

    create_modern_label(card, "Τι έκανε/Υπηρεσία:", font_size=10, bold=True).pack(pady=(10, 5), anchor=tk.W, padx=30)
    entry_service = create_modern_entry(card, width=50)
    entry_service.pack(pady=(0, 20), padx=30, fill=tk.X)

    # --- Buttons ---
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
        messagebox.showinfo("Επιτυχία", "Ο πελάτης προστέθηκε επιτυχώς!")
        show_main_menu(root, form_frame)

    button_frame = tk.Frame(card, bg=COLORS['white'])
    button_frame.pack(pady=20)
    
    create_modern_button(button_frame, "💾 Αποθήκευση", save_customer, color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "❌ Ακύρωση", lambda: show_main_menu(root, form_frame), color='danger').pack(side=tk.LEFT, padx=5)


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
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "👥 Όλοι οι Πελάτες", font_size=18, bold=True, color='primary')
    title_label.pack(pady=20)
    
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
    # Make columns with fixed width to enable horizontal scrolling for long service text
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden internal ID
    tree.column("Όνομα", anchor=tk.W, width=150, minwidth=150, stretch=False)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=130, minwidth=130, stretch=False)
    tree.column("Γέννηση", anchor=tk.CENTER, width=130, minwidth=130, stretch=False)
    tree.column("Τελευταία Επίσκεψη", anchor=tk.CENTER, width=150, minwidth=150, stretch=False)
    tree.column("Υπηρεσία", anchor=tk.W, width=400, minwidth=300, stretch=False)
    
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

    def refresh_list():
        """Refresh the customer list from database"""
        view_all_customers(root, form_frame)

    button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    button_frame.pack(pady=20)
    create_modern_button(button_frame, "✏️ Επεξεργασία", edit_selected, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "🗑️ Διαγραφή", delete_selected, color='danger').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "🔄 Ανανέωση", refresh_list, color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "📄 Εξαγωγή PDF", export_to_pdf, color='secondary').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "🚨 Διαγραφή Όλων", delete_all_confirm, color='danger').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)


def search_customer_view(root, form_frame):
    """Search for customers"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "🔍 Αναζήτηση Πελάτη", font_size=18, bold=True, color='primary')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Search card ---
    search_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    search_card.pack(pady=(0, 20), padx=30, fill=tk.X)
    
    search_label = create_modern_label(search_card, "Αναζήτηση κατά όνομα ή τηλέφωνο:", font_size=10, bold=True)
    search_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
    
    search_entry = create_modern_entry(search_card, width=60)
    search_entry.pack(pady=(0, 15), padx=20, fill=tk.X)
    
    # --- Results treeview ---
    results_frame = ttk.Frame(form_frame)
    results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(results_frame, orient=tk.VERTICAL)
    hsb = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL)
    tree = ttk.Treeview(results_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο", "Γέννηση", "Τελευταία Επίσκεψη", "Υπηρεσία"), 
                        height=10, yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    vsb.config(command=tree.yview)
    hsb.config(command=tree.xview)
    
    tree['show'] = 'headings'
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden internal ID
    tree.column("Όνομα", anchor=tk.W, width=150, minwidth=150, stretch=False)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=130, minwidth=130, stretch=False)
    tree.column("Γέννηση", anchor=tk.CENTER, width=130, minwidth=130, stretch=False)
    tree.column("Τελευταία Επίσκεψη", anchor=tk.CENTER, width=150, minwidth=150, stretch=False)
    tree.column("Υπηρεσία", anchor=tk.W, width=400, minwidth=300, stretch=False)
    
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
    hsb.grid(row=1, column=0, sticky="ew")
    results_frame.grid_rowconfigure(0, weight=1)
    results_frame.grid_columnconfigure(0, weight=1)
    
    # --- Search function ---
    def perform_search():
        # Clear previous results
        for item in tree.get_children():
            tree.delete(item)
        
        query = search_entry.get().strip()
        if not query:
            # Load all customers if search is empty
            results = get_all_customers()
        else:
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
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔍 Αναζήτηση", perform_search, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Bind Enter key to search
    search_entry.bind('<Return>', lambda e: perform_search())
    
    # Load all customers by default
    perform_search()
    search_entry.focus()


def delete_customer_view(root, form_frame):
    """Delete a customer by name search"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "🗑️ Διαγραφή Πελάτη", font_size=18, bold=True, color='danger')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 10))
    
    # Warning card
    warning_card = tk.Frame(form_frame, bg='#FFF3CD', relief=tk.FLAT)
    warning_card.pack(pady=(0, 20), padx=30, fill=tk.X)
    warning_label = tk.Label(warning_card, text="⚠️ Προσοχή: Η διαγραφή είναι μόνιμη!", 
                            font=('Segoe UI', 10, 'bold'), bg='#FFF3CD', fg='#856404')
    warning_label.pack(pady=10)
    
    # --- Search card ---
    search_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    search_card.pack(pady=(0, 20), padx=30, fill=tk.X)
    
    search_label = create_modern_label(search_card, "Αναζήτηση πελάτη:", font_size=10, bold=True)
    search_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
    
    search_entry = create_modern_entry(search_card, width=60)
    search_entry.pack(pady=(0, 15), padx=20, fill=tk.X)
    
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
        
        query = search_entry.get().strip()
        if not query:
            # Load all customers if search is empty
            results = get_all_customers()
        else:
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
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔍 Αναζήτηση", perform_search, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🗑️ Διαγραφή Επιλεγμένου", confirm_delete, color='danger').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Bind Enter key to search
    search_entry.bind('<Return>', lambda e: perform_search())
    
    # Load all customers by default
    perform_search()
    search_entry.focus()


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


# ============ CLOUD BACKUP VIEWS ============

def backup_to_cloud_view(root, form_frame):
    """Upload database to AWS S3"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "☁️ Αποθήκευση στο Cloud", font_size=18, bold=True, color='info')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Info Card ---
    info_card = tk.Frame(form_frame, bg='#E3F2FD', relief=tk.FLAT)
    info_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    info_label = tk.Label(info_card, text="💡 Δημιουργία αντιγράφου ασφαλείας της βάσης δεδομένων στο AWS S3", 
                         font=('Segoe UI', 9), bg='#E3F2FD', fg='#1565C0')
    info_label.pack(pady=10, padx=20)
    
    # --- Status Card ---
    status_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    status_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    status_title = create_modern_label(status_card, "📊 Κατάσταση Backup", font_size=12, bold=True)
    status_title.pack(pady=(15, 10), padx=20, anchor=tk.W)
    
    status_label = tk.Label(status_card, text="Έτοιμο για backup...", 
                           font=('Segoe UI', 10), bg=COLORS['white'], fg=COLORS['text_light'])
    status_label.pack(pady=(5, 15), padx=20)
    
    def perform_backup():
        status_label.config(text="⏳ Αποστολή δεδομένων στο cloud...", fg=COLORS['info'])
        form_frame.update()
        
        success, message, backup_key = backup_to_aws_s3()
        
        if success:
            messagebox.showinfo("Επιτυχία", f"✓ Backup αποθηκεύτηκε με επιτυχία\n\n{message}")
            status_label.config(text=f"✓ Backup αποθηκεύτηκε: {backup_key}", fg=COLORS['success'])
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα backup\n\n{message}")
            status_label.config(text=f"✗ Σφάλμα: {message}", fg=COLORS['danger'])
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "☁️ Backup Τώρα", perform_backup, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)


def restore_from_cloud_view(root, form_frame):
    """Download and restore database from AWS S3"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "⬇️ Επαναφορά από Cloud", font_size=18, bold=True, color='primary')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Warning Card ---
    warning_card = tk.Frame(form_frame, bg='#FFF3CD', relief=tk.FLAT)
    warning_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    warning_label = tk.Label(warning_card, text="⚠️ Προσοχή: Η επαναφορά θα αντικαταστήσει όλα τα τρέχοντα δεδομένα!", 
                            font=('Segoe UI', 10, 'bold'), bg='#FFF3CD', fg='#856404')
    warning_label.pack(pady=10)
    
    # --- Backups list ---
    backups_label = create_modern_label(form_frame, "Διαθέσιμα Backups:", font_size=11, bold=True)
    backups_label.pack(pady=(0, 5), padx=30, anchor=tk.W)
    
    list_frame = ttk.Frame(form_frame)
    list_frame.pack(fill=tk.X, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL)
    tree = ttk.Treeview(list_frame, columns=("Ημερομηνία", "Μέγεθος"), 
                        height=10, yscrollcommand=vsb.set)
    vsb.config(command=tree.yview)
    
    tree['show'] = 'headings'
    tree.column("Ημερομηνία", anchor=tk.CENTER, width=150)
    tree.column("Μέγεθος", anchor=tk.CENTER, width=100)
    
    tree.heading("#0", text="")
    tree.heading("Ημερομηνία", text="Ημερομηνία")
    tree.heading("Μέγεθος", text="Μέγεθος (KB)")
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    list_frame.grid_rowconfigure(0, weight=1)
    list_frame.grid_columnconfigure(0, weight=1)
    
    # --- Status Card ---
    status_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    status_card.pack(pady=(10, 15), padx=30, fill=tk.X)
    
    status_label = tk.Label(status_card, text="", font=('Segoe UI', 9),
                           bg=COLORS['white'], fg=COLORS['text_light'])
    status_label.pack(pady=10, padx=20)
    
    def load_backups():
        for item in tree.get_children():
            tree.delete(item)
        
        status_label.config(text="⏳ Φόρτωση backups από cloud...", fg=COLORS['info'])
        form_frame.update()  # Force UI refresh to show loading message
        
        success, backups = list_backups_on_aws()
        if success and backups:
            for backup in backups:
                size_kb = backup['size'] / 1024
                tree.insert("", tk.END, iid=backup['key'], 
                           values=(backup['date'], f"{size_kb:.1f}"))
            status_label.config(text=f"✓ Βρέθηκαν {len(backups)} backup(s) στο cloud", fg=COLORS['success'])
        elif not success:
            status_label.config(text="✗ Σφάλμα σύνδεσης με AWS. Ελέγξτε aws_config.py", fg=COLORS['danger'])
            messagebox.showerror("Σφάλμα", "Δεν ήταν δυνατή η σύνδεση με AWS.\n\nΕλέγξτε ότι:\n1. boto3 είναι εγκατεστημένο\n2. aws_config.py έχει σωστά credentials\n3. S3 bucket υπάρχει και είναι προσβάσιμο")
        else:
            status_label.config(text="ℹ️ Δεν υπάρχουν backups στο cloud ακόμα", fg=COLORS['warning'])
            messagebox.showinfo("Πληροφορία", "Δεν υπάρχουν διαθέσιμα backups.\n\nΠρώτα δημιουργήστε ένα backup με 'Αποθήκευση στο Cloud'")
    
    
    def perform_restore():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε ένα backup")
            return
        
        backup_key = sel[0]
        
        if messagebox.askyesno("Επιβεβαίωση", "Αυτή η ενέργεια θα αντικαταστήσει τα τρέχοντα δεδομένα.\nΕίστε σίγουρος;"):
            success, message = restore_from_aws_s3(backup_key)
            
            if success:
                messagebox.showinfo("Επιτυχία", f"✓ Δεδομένα ανακτήθηκαν με επιτυχία\n\n{message}\n\nΗ εφαρμογή θα κλείσει. Ξαναανοίξτε την για να δείτε τα δεδομένα.")
                import sys
                sys.exit(0)
            else:
                messagebox.showerror("Σφάλμα", f"✗ Σφάλμα επαναφοράς\n\n{message}")
    
    def delete_selected_backup():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε ένα backup για διαγραφή")
            return
        
        backup_key = sel[0]
        if messagebox.askyesno("Επιβεβαίωση", f"Είστε σίγουρος ότι θέλετε να διαγράψετε αυτό το backup;\n\n{backup_key}"):
            success, message = delete_backup_from_aws_s3(backup_key)
            if success:
                messagebox.showinfo("Επιτυχία", f"✓ Backup διαγράφηκε\n\n{message}")
                load_backups()  # Refresh list
            else:
                messagebox.showerror("Σφάλμα", f"✗ Σφάλμα διαγραφής\n\n{message}")
    
    def delete_all_backups():
        if not messagebox.askyesno("Προειδοποίηση", "Θέλετε να διαγράψετε ΟΛΑ τα backups από το cloud;\n\nΑυτή η ενέργεια δεν αναιρείται!"):
            return
        
        resp = simpledialog.askstring("Επιβεβαίωση", "Για επιβεβαίωση, πληκτρολογήστε: DELETE")
        if resp != "DELETE":
            messagebox.showinfo("Ακύρωση", "Μη έγκυρη επιβεβαίωση. Η διαγραφή ακυρώθηκε.")
            return
        
        success, message, deleted_count = delete_all_backups_from_aws_s3()
        if success:
            messagebox.showinfo("Επιτυχία", f"✓ Διαγράφηκαν {deleted_count} backup(s)\n\n{message}")
            load_backups()  # Refresh list
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα διαγραφής όλων\n\n{message}")
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔄 Ανανέωση Λίστας", load_backups, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "⬇️ Επαναφορά", perform_restore, color='primary').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🗑️ Διαγραφή", delete_selected_backup, color='warning').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "⛔ Διαγραφή Όλων", delete_all_backups, color='danger').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Apply modern styling to treeview
    apply_modern_style()
    
    # Load backups on view open
    load_backups()


def send_sms_view(root, form_frame):
    """SMS sending interface"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Header with Title and Buttons ---
    header_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    header_frame.pack(fill=tk.X, pady=(20, 10))
    
    title_label = create_modern_label(header_frame, "📱 Αποστολή SMS", font_size=18, bold=True, color='secondary')
    title_label.pack()
    
    # Buttons at top for easy access
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Search Customer Card ---
    search_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    search_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    section_label = create_modern_label(search_card, "1️⃣ Επιλογή Πελάτη", font_size=12, bold=True)
    section_label.pack(pady=(15, 10), padx=20, anchor=tk.W)
    
    search_label = create_modern_label(search_card, "Αναζήτηση πελάτη:", font_size=10, bold=True)
    search_label.pack(pady=(5, 5), padx=20, anchor=tk.W)
    search_entry = create_modern_entry(search_card, width=60)
    search_entry.pack(pady=(0, 10), padx=20, fill=tk.X)
    
    customer_var = tk.StringVar()
    customer_label = tk.Label(search_card, text="", font=('Segoe UI', 10), bg=COLORS['white'], fg=COLORS['text_light'])
    customer_label.pack(pady=(0, 15), padx=20)
    
    # Get all customers for selection
    customers = get_all_customers()
    
    def update_customer_info():
        query = search_entry.get().strip().lower()
        if not query:
            customer_label.config(text="", fg=COLORS['text_light'])
            customer_var.set("")
            return
        
        # Search by name or phone
        for c in customers:
            if query in c[2].lower() or query in c[3].lower():
                customer_var.set(c[3])  # Store phone number
                customer_label.config(text=f"✓ Επιλεγμένος: {c[2]} ({c[3]})", fg=COLORS['success'])
                return
        
        customer_label.config(text="✗ Πελάτης δεν βρέθηκε", fg=COLORS['danger'])
        customer_var.set("")
    
    search_entry.bind('<KeyRelease>', lambda e: update_customer_info())
    
    # --- Message Card ---
    message_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    message_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    msg_section_label = create_modern_label(message_card, "2️⃣ Σύνθεση Μηνύματος", font_size=12, bold=True)
    msg_section_label.pack(pady=(15, 10), padx=20, anchor=tk.W)
    
    message_label = create_modern_label(message_card, "Μήνυμα:", font_size=10, bold=True)
    message_label.pack(pady=(5, 5), padx=20, anchor=tk.W)
    
    message_text = tk.Text(message_card, height=6, width=60, font=('Segoe UI', 10),
                          bg=COLORS['white'], fg=COLORS['text'],
                          relief=tk.FLAT, borderwidth=2,
                          highlightthickness=1, highlightbackground=COLORS['border'],
                          highlightcolor=COLORS['primary'])
    message_text.pack(pady=(0, 10), padx=20, fill=tk.X)
    
    char_count_label = tk.Label(message_card, text="Χαρακτήρες: 0", font=('Segoe UI', 8),
                                bg=COLORS['white'], fg=COLORS['text_light'])
    char_count_label.pack(pady=(0, 15), padx=20, anchor=tk.E)
    
    def update_char_count(event=None):
        count = len(message_text.get("1.0", tk.END)) - 1  # -1 for newline
        char_count_label.config(text=f"Χαρακτήρες: {count}")
    
    message_text.bind('<KeyRelease>', update_char_count)
    
    # --- Status Card ---
    status_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    status_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    status_section_label = create_modern_label(status_card, "3️⃣ Αποστολή", font_size=12, bold=True)
    status_section_label.pack(pady=(15, 10), padx=20, anchor=tk.W)
    
    status_label = tk.Label(status_card, text="", font=('Segoe UI', 9),
                           bg=COLORS['white'], fg=COLORS['text_light'])
    status_label.pack(pady=(5, 15), padx=20)
    
    # Info note
    note_card = tk.Frame(form_frame, bg='#E3F2FD', relief=tk.FLAT)
    note_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    note_label = tk.Label(note_card, text="💡 Βεβαιωθείτε ότι ο αριθμός τηλεφώνου είναι πλήρης (π.χ. +306980344281)", 
                         font=('Segoe UI', 9), bg='#E3F2FD', fg='#1565C0')
    note_label.pack(pady=10, padx=20)
    
    def send_sms_message():
        phone = customer_var.get().strip()
        message = message_text.get("1.0", tk.END).strip()
        
        if not phone:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε πελάτη")
            return
        
        if not message:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ γράψτε ένα μήνυμα")
            return
        
        if len(message) > 160:
            if not messagebox.askyesno("Προειδοποίηση", f"Το μήνυμα είναι {len(message)} χαρακτήρες (θα χρεωθεί περισσότερο).\\nΣυνέχεια;"):
                return
        
        status_label.config(text="⏳ Αποστολή μηνύματος...", fg=COLORS['info'])
        form_frame.update()
        
        success, message_result, sms_sid = send_sms(phone, message)
        
        if success:
            messagebox.showinfo("Επιτυχία", f"✓ Μήνυμα αποστάλη!\\n\\nΑριθμός: {phone}\\nSID: {sms_sid}")
            status_label.config(text=f"✓ Αποστολή επιτυχής στις {datetime.datetime.now().strftime('%H:%M:%S')}", fg=COLORS['success'])
            # Clear form
            message_text.delete("1.0", tk.END)
            search_entry.delete(0, tk.END)
            customer_var.set("")
            customer_label.config(text="")
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα αποστολής\\n\\n{message_result}")
            status_label.config(text=f"✗ Σφάλμα: {message_result}", fg=COLORS['danger'])
    
    # Add action buttons to the top button frame
    create_modern_button(top_button_frame, "📨 Αποστολή SMS", send_sms_message, color='secondary').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Focus on search
    search_entry.focus()

def settings_view(root, form_frame):
    """Settings panel for AWS and SMS configuration (Admin only)"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    title_frame.pack(fill=tk.X, pady=(20, 10))
    
    title_label = create_modern_label(title_frame, "⚙️ Ρυθμίσεις Συστήματος", font_size=18, bold=True, color='dark')
    title_label.pack()
    
    # Back button at top for easy access
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(fill=tk.X, pady=(0, 10))
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack()
    
    # --- Tabs ---
    notebook = ttk.Notebook(form_frame)
    notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
    
    # AWS Tab
    aws_frame = ttk.Frame(notebook)
    notebook.add(aws_frame, text="☁️ AWS Cloud")
    
    # Get current AWS config
    current_aws_config = get_aws_config()
    
    # --- AWS Form ---
    aws_settings_frame = ttk.Frame(aws_frame)
    aws_settings_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    # Access Key ID
    ttk.Label(aws_settings_frame, text="AWS Access Key ID:", font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=8)
    entry_access_key = ttk.Entry(aws_settings_frame, width=50)
    entry_access_key.insert(0, current_aws_config['access_key_id'])
    entry_access_key.grid(row=0, column=1, sticky=tk.W, padx=10, pady=8)
    
    # Secret Access Key
    ttk.Label(aws_settings_frame, text="AWS Secret Access Key:", font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=8)
    entry_secret_key = ttk.Entry(aws_settings_frame, width=50, show="*")
    entry_secret_key.insert(0, current_aws_config['secret_access_key'])
    entry_secret_key.grid(row=1, column=1, sticky=tk.W, padx=10, pady=8)
    
    # Bucket Name
    ttk.Label(aws_settings_frame, text="S3 Bucket Name:", font=("Arial", 10)).grid(row=2, column=0, sticky=tk.W, pady=8)
    entry_bucket = ttk.Entry(aws_settings_frame, width=50)
    entry_bucket.insert(0, current_aws_config['bucket_name'])
    entry_bucket.grid(row=2, column=1, sticky=tk.W, padx=10, pady=8)
    
    # Region
    ttk.Label(aws_settings_frame, text="AWS Region:", font=("Arial", 10)).grid(row=3, column=0, sticky=tk.W, pady=8)
    region_var = tk.StringVar(value=current_aws_config['region'])
    region_combo = ttk.Combobox(aws_settings_frame, textvariable=region_var, width=47, state='readonly')
    region_combo['values'] = (
        'eu-north-1', 'eu-west-1', 'eu-central-1',
        'us-east-1', 'us-west-1', 'ap-southeast-1'
    )
    region_combo.grid(row=3, column=1, sticky=tk.W, padx=10, pady=8)
    
    # AWS Status label
    aws_status_label = ttk.Label(aws_frame, text="", font=("Arial", 9))
    aws_status_label.pack(pady=5)
    
    def test_aws_connection_func():
        aws_status_label.config(text="⏳ Testing AWS connection...", foreground="blue")
        form_frame.update()
        success, message = test_aws_connection()
        if success:
            aws_status_label.config(text=message, foreground="green")
        else:
            aws_status_label.config(text=f"✗ {message}", foreground="red")
    
    def save_aws_settings():
        access_key = entry_access_key.get().strip()
        secret_key = entry_secret_key.get().strip()
        bucket = entry_bucket.get().strip()
        region = region_var.get()
        
        if not all([access_key, secret_key, bucket, region]):
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ συμπληρώστε όλα τα AWS πεδία")
            return
        
        success, message = save_aws_config(access_key, secret_key, bucket, region)
        if success:
            messagebox.showinfo("Επιτυχία", f"✓ AWS ρυθμίσεις αποθηκεύτηκαν\n\n{message}")
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα αποθήκευσης\n\n{message}")
    
    # AWS Buttons
    aws_button_frame = ttk.Frame(aws_frame)
    aws_button_frame.pack(pady=10)
    ttk.Button(aws_button_frame, text="🔗 Δοκιμή", command=test_aws_connection_func).pack(side=tk.LEFT, padx=5)
    ttk.Button(aws_button_frame, text="💾 Αποθήκευση", command=save_aws_settings).pack(side=tk.LEFT, padx=5)
    
    # SMS Tab
    sms_frame = ttk.Frame(notebook)
    notebook.add(sms_frame, text="📱 SMS (Twilio)")
    
    # Get current SMS config
    current_sms_config = get_sms_config()
    
    # --- SMS Form ---
    sms_settings_frame = ttk.Frame(sms_frame)
    sms_settings_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    # Account SID
    ttk.Label(sms_settings_frame, text="Twilio Account SID:", font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=8)
    entry_account_sid = ttk.Entry(sms_settings_frame, width=50)
    entry_account_sid.insert(0, current_sms_config['account_sid'])
    entry_account_sid.grid(row=0, column=1, sticky=tk.W, padx=10, pady=8)
    
    # Auth Token
    ttk.Label(sms_settings_frame, text="Twilio Auth Token:", font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=8)
    entry_auth_token = ttk.Entry(sms_settings_frame, width=50, show="*")
    entry_auth_token.insert(0, current_sms_config['auth_token'])
    entry_auth_token.grid(row=1, column=1, sticky=tk.W, padx=10, pady=8)
    
    # Twilio Phone Number
    ttk.Label(sms_settings_frame, text="Twilio Phone Number:", font=("Arial", 10)).grid(row=2, column=0, sticky=tk.W, pady=8)
    entry_twilio_phone = ttk.Entry(sms_settings_frame, width=50)
    entry_twilio_phone.insert(0, current_sms_config['phone_number'])
    entry_twilio_phone.grid(row=2, column=1, sticky=tk.W, padx=10, pady=8)
    
    # SMS Status label
    sms_status_label = ttk.Label(sms_frame, text="", font=("Arial", 9))
    sms_status_label.pack(pady=5)
    
    def test_sms_connection_func():
        sms_status_label.config(text="⏳ Testing SMS connection...", foreground="blue")
        form_frame.update()
        success, message = test_sms_connection()
        if success:
            sms_status_label.config(text=message, foreground="green")
        else:
            sms_status_label.config(text=f"✗ {message}", foreground="red")
    
    def save_sms_settings():
        account_sid = entry_account_sid.get().strip()
        auth_token = entry_auth_token.get().strip()
        twilio_phone = entry_twilio_phone.get().strip()
        
        if not all([account_sid, auth_token, twilio_phone]):
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ συμπληρώστε όλα τα SMS πεδία")
            return
        
        success, message = save_sms_config(account_sid, auth_token, twilio_phone)
        if success:
            messagebox.showinfo("Επιτυχία", f"✓ SMS ρυθμίσεις αποθηκεύτηκαν\n\n{message}")
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα αποθήκευσης\n\n{message}")
    
    # SMS Buttons
    sms_button_frame = ttk.Frame(sms_frame)
    sms_button_frame.pack(pady=10)
    ttk.Button(sms_button_frame, text="🔗 Δοκιμή", command=test_sms_connection_func).pack(side=tk.LEFT, padx=5)
    ttk.Button(sms_button_frame, text="💾 Αποθήκευση", command=save_sms_settings).pack(side=tk.LEFT, padx=5)
    
    # SMS Info
    sms_info_text = """
    Λάβετε τα στοιχεία σας από:
    1. Πάνε στο https://www.twilio.com/console
    2. Βρείτε Account SID και Auth Token
    3. Πάρτε ένα Twilio phone number (ή χρησιμοποιήστε trial)
    4. Αντιγράψτε τα στοιχεία εδώ
    
    ⚠️ Κρατήστε τα credentials ασφαλή!
    """
    ttk.Label(sms_frame, text=sms_info_text, font=("Arial", 8), foreground="gray", justify=tk.LEFT).pack(pady=10)


# ============ VISIT TRACKING VIEWS ============

def quick_check_in_view(root, form_frame):
    """Quick Check-In: Log a visit for a customer with one click"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "✅ Γρήγορο Check-In", font_size=18, bold=True, color='success')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Search card ---
    search_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    search_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    search_label = create_modern_label(search_card, "Αναζήτηση πελάτη:", font_size=10, bold=True)
    search_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
    search_entry = create_modern_entry(search_card, width=60)
    search_entry.pack(pady=(0, 15), padx=20, fill=tk.X)
    
    # --- Results treeview ---
    results_frame = ttk.Frame(form_frame)
    results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(results_frame, orient=tk.VERTICAL)
    tree = ttk.Treeview(results_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο", "Τελευταία Επίσκεψη"), 
                        height=8, yscrollcommand=vsb.set)
    vsb.config(command=tree.yview)
    
    tree['show'] = 'headings'
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden
    tree.column("Όνομα", anchor=tk.W, width=200, minwidth=100, stretch=True)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Τελευταία Επίσκεψη", anchor=tk.CENTER, width=150, minwidth=100, stretch=True)
    
    tree.heading("#0", text="", anchor=tk.W)
    tree.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    tree.heading("Τελευταία Επίσκεψη", text="Τελευταία Επίσκεψη", anchor=tk.CENTER)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    results_frame.grid_rowconfigure(0, weight=1)
    results_frame.grid_columnconfigure(0, weight=1)
    
    # --- Service card ---
    service_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    service_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    service_label = create_modern_label(service_card, "Υπηρεσία/Τι έκανε:", font_size=10, bold=True)
    service_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
    service_entry = create_modern_entry(service_card, width=60)
    service_entry.pack(pady=(0, 10), padx=20, fill=tk.X)

    date_label = create_modern_label(service_card, "Ημερομηνία επίσκεψης (προαιρετικό):", font_size=10, bold=True)
    date_label.pack(pady=(5, 5), padx=20, anchor=tk.W)
    date_entry = create_modern_entry(service_card, width=60)
    date_entry.pack(pady=(0, 15), padx=20, fill=tk.X)
    
    # --- Search function ---
    def perform_search():
        for item in tree.get_children():
            tree.delete(item)
        
        query = search_entry.get().strip()
        if not query:
            # Load all customers if search is empty
            results = get_all_customers()
        else:
            results = search_customers(query)
        
        if not results:
            messagebox.showinfo("Αποτέλεσμα", "Δεν βρέθηκε κανένας πελάτης")
        else:
            for customer in results:
                last_visit_val = format_for_display(customer[5])
                tree.insert("", tk.END, values=(customer[1], customer[0], customer[2], customer[3], last_visit_val))
    
    # --- Check-in function ---
    def check_in_customer():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη")
            return
        
        item = sel[0]
        vals = tree.item(item, 'values')
        try:
            customer_id = int(vals[1])
            customer_name = vals[2]
        except Exception:
            return
        
        service = service_entry.get().strip()
        if not service:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ εισάγετε την υπηρεσία")
            return
        
        # Log the visit with either supplied date (older) or today's date
        try:
            visit_date_input = None
            # optional date field below service
            try:
                visit_date_input = date_entry.get().strip()
                if visit_date_input == "":
                    visit_date_input = None
            except Exception:
                visit_date_input = None

            ok, msg = log_visit(customer_id, service, "", visit_date_input)
            today = visit_date_input if visit_date_input else datetime.datetime.now().strftime("%d-%m-%Y")
            if not ok:
                messagebox.showerror("Σφάλμα", f"✗ Σφάλμα κατά την καταγραφή: {msg}")
            else:
                messagebox.showinfo("Επιτυχία", f"✓ Check-in καταγράφηκε για {customer_name}\n\nΗμερομηνία: {today}\nΥπηρεσία: {service}")
            # Clear form
            search_entry.delete(0, tk.END)
            service_entry.delete(0, tk.END)
            try:
                date_entry.delete(0, tk.END)
            except Exception:
                pass
            for item in tree.get_children():
                tree.delete(item)
        except Exception as e:
            messagebox.showerror("Σφάλμα", f"Σφάλμα κατά την καταγραφή: {e}")
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔍 Αναζήτηση", perform_search, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "✅ Check-In Επιλεγμένου", check_in_customer, color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Bind Enter key to search
    search_entry.bind('<Return>', lambda e: perform_search())
    
    # Load all customers by default
    perform_search()
    search_entry.focus()

    # NOTE: had a date field here, moved above for better layout


def visit_history_view(root, form_frame):
    """Visit History: View all visits for a customer"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "📋 Ιστορικό Επισκέψεων", font_size=18, bold=True, color='info')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    
    # --- Search card ---
    search_card = tk.Frame(form_frame, bg=COLORS['white'], relief=tk.FLAT)
    search_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    
    search_label = create_modern_label(search_card, "Αναζήτηση πελάτη:", font_size=10, bold=True)
    search_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
    search_entry = create_modern_entry(search_card, width=60)
    search_entry.pack(pady=(0, 15), padx=20, fill=tk.X)
    
    # --- Customer selection treeview ---
    customer_frame = ttk.LabelFrame(form_frame, text="Επιλογή Πελάτη")
    customer_frame.pack(fill=tk.BOTH, padx=10, pady=10)
    
    vsb_cust = ttk.Scrollbar(customer_frame, orient=tk.VERTICAL)
    tree_cust = ttk.Treeview(customer_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο"), 
                             height=5, yscrollcommand=vsb_cust.set)
    vsb_cust.config(command=tree_cust.yview)
    
    tree_cust['show'] = 'headings'
    tree_cust.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree_cust.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden
    tree_cust.column("Όνομα", anchor=tk.W, width=150, minwidth=100, stretch=True)
    tree_cust.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    
    tree_cust.heading("#0", text="", anchor=tk.W)
    tree_cust.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree_cust.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree_cust.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree_cust.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    
    tree_cust.grid(row=0, column=0, sticky="nsew")
    vsb_cust.grid(row=0, column=1, sticky="ns")
    customer_frame.grid_rowconfigure(0, weight=1)
    customer_frame.grid_columnconfigure(0, weight=1)
    
    # --- Visits history treeview ---
    history_frame = ttk.LabelFrame(form_frame, text="Ιστορικό Επισκέψεων")
    history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb_hist = ttk.Scrollbar(history_frame, orient=tk.VERTICAL)
    tree_hist = ttk.Treeview(history_frame, columns=("Ημερομηνία", "Υπηρεσία", "Σημειώσεις"), 
                             height=10, yscrollcommand=vsb_hist.set)
    vsb_hist.config(command=tree_hist.yview)
    
    tree_hist['show'] = 'headings'
    tree_hist.column("Ημερομηνία", anchor=tk.CENTER, width=130, minwidth=130, stretch=False)
    tree_hist.column("Υπηρεσία", anchor=tk.W, width=200, minwidth=100, stretch=True)
    tree_hist.column("Σημειώσεις", anchor=tk.W, width=300, minwidth=100, stretch=True)
    
    tree_hist.heading("#0", text="", anchor=tk.W)
    tree_hist.heading("Ημερομηνία", text="Ημερομηνία", anchor=tk.CENTER)
    tree_hist.heading("Υπηρεσία", text="Υπηρεσία", anchor=tk.W)
    tree_hist.heading("Σημειώσεις", text="Σημειώσεις", anchor=tk.W)
    
    tree_hist.grid(row=0, column=0, sticky="nsew")
    vsb_hist.grid(row=0, column=1, sticky="ns")
    history_frame.grid_rowconfigure(0, weight=1)
    history_frame.grid_columnconfigure(0, weight=1)
    
    # --- Search function ---
    def perform_search():
        for item in tree_cust.get_children():
            tree_cust.delete(item)
        for item in tree_hist.get_children():
            tree_hist.delete(item)
        
        query = search_entry.get().strip()
        if not query:
            # Load all customers if search is empty
            results = get_all_customers()
        else:
            results = search_customers(query)
        
        if not results:
            messagebox.showinfo("Αποτέλεσμα", "Δεν βρέθηκε κανένας πελάτης")
        else:
            for customer in results:
                tree_cust.insert("", tk.END, values=(customer[1], customer[0], customer[2], customer[3]))
    
    # --- Load history function ---
    def load_history():
        sel = tree_cust.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη")
            return
        
        item = sel[0]
        vals = tree_cust.item(item, 'values')
        try:
            customer_id = int(vals[1])
        except Exception:
            return
        
        # Clear previous history
        for item in tree_hist.get_children():
            tree_hist.delete(item)
        
        # Get visit history
        visits = get_visit_history(customer_id)
        if not visits:
            messagebox.showinfo("Πληροφορία", "Δεν υπάρχουν καταγραμμένες επισκέψεις για αυτόν τον πελάτη")
        else:
            for visit in visits:
                # visit: (id, customer_id, visit_date, service, notes)
                # Indices: 0, 1, 2, 3, 4
                visit_date = format_for_display(visit[2])
                service = visit[3] or "-"
                notes = visit[4] or "-"
                tree_hist.insert("", tk.END, values=(visit_date, service, notes))
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔍 Αναζήτηση", perform_search, color='info').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "📖 Φόρτωση Ιστορικού", load_history, color='primary').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "➕ Προσθήκη Επίσκεψης", lambda: add_visit_for_customer(), color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Bind Enter key to search
    search_entry.bind('<Return>', lambda e: perform_search())
    
    # Load all customers by default
    perform_search()
    search_entry.focus()

    # Add visit helper function - prompts for date/service/notes
    def add_visit_for_customer():
        sel = tree_cust.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη")
            return

        item = sel[0]
        vals = tree_cust.item(item, 'values')
        try:
            customer_id = int(vals[1])
            customer_name = vals[2]
        except Exception:
            return

        dlg_date = simpledialog.askstring("Ημερομηνία", "Εισάγετε την ημερομηνία επίσκεψης (π.χ. 25-10-2025):", parent=form_frame)
        if dlg_date is None:
            return
        dlg_service = simpledialog.askstring("Υπηρεσία", "Τι υπηρεσία παρείχατε;", parent=form_frame)
        if dlg_service is None:
            dlg_service = ""
        dlg_notes = simpledialog.askstring("Σημειώσεις", "Προσθέστε προαιρετικές σημειώσεις:", parent=form_frame)
        if dlg_notes is None:
            dlg_notes = ""

        ok, message = log_visit(customer_id, dlg_service, dlg_notes, dlg_date)
        if ok:
            messagebox.showinfo("Επιτυχία", f"✓ Προστέθηκε επίσκεψη για {customer_name} στις {dlg_date}")
            load_history()
        else:
            messagebox.showerror("Σφάλμα", f"✗ Σφάλμα κατά την προσθήκη: {message}")


def smart_reminders_view(root, form_frame):
    """Smart Reminders: Show customers due for appointment and send SMS reminders"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "🔔 Έξυπνες Υπενθυμίσεις", font_size=18, bold=True, color='warning')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 10))
    
    # Info card
    info_card = tk.Frame(form_frame, bg='#E8F5E9', relief=tk.FLAT)
    info_card.pack(pady=(0, 15), padx=30, fill=tk.X)
    info_label = tk.Label(info_card, text="💡 Πελάτες που χρειάζονται επίσκεψη με βάση την ιστορική τους συχνότητα", 
                          font=('Segoe UI', 9), bg='#E8F5E9', fg='#2E7D32')
    info_label.pack(pady=10)
    
    # --- Info frame ---
    info_frame = ttk.LabelFrame(form_frame, text="Πελάτες Οφειλόμενοι για Επίσκεψη")
    info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb = ttk.Scrollbar(info_frame, orient=tk.VERTICAL)
    tree = ttk.Treeview(info_frame, columns=("Α/Α", "_ID", "Όνομα", "Τηλέφωνο", "Τελ. Επίσκεψη", "Μ. Συχνότητα (ημ.)"), 
                        height=10, yscrollcommand=vsb.set)
    vsb.config(command=tree.yview)
    
    tree['show'] = 'headings'
    tree.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree.column("_ID", anchor=tk.CENTER, width=0, minwidth=0, stretch=False)  # Hidden
    tree.column("Όνομα", anchor=tk.W, width=150, minwidth=100, stretch=True)
    tree.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree.column("Τελ. Επίσκεψη", anchor=tk.CENTER, width=130, minwidth=100, stretch=True)
    tree.column("Μ. Συχνότητα (ημ.)", anchor=tk.CENTER, width=130, minwidth=100, stretch=True)
    
    tree.heading("#0", text="", anchor=tk.W)
    tree.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree.heading("_ID", text="", anchor=tk.CENTER)  # Hidden
    tree.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    tree.heading("Τελ. Επίσκεψη", text="Τελ. Επίσκεψη", anchor=tk.CENTER)
    tree.heading("Μ. Συχνότητα (ημ.)", text="Μέση Συχνότητα", anchor=tk.CENTER)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    info_frame.grid_rowconfigure(0, weight=1)
    info_frame.grid_columnconfigure(0, weight=1)
    
    # Status label
    status_label = ttk.Label(form_frame, text="", font=("Arial", 9))
    status_label.pack(pady=5)
    
    # --- Load reminders function ---
    def load_reminders():
        for item in tree.get_children():
            tree.delete(item)
        
        status_label.config(text="⏳ Φόρτωση δεδομένων...", foreground="blue")
        form_frame.update()
        
        try:
            # Get customers due for visit (default threshold 30 days)
            due_customers = get_due_for_visit(30)
            if not due_customers:
                status_label.config(text="✓ Δεν υπάρχουν πελάτες οφειλόμενοι αυτή τη στιγμή (ή δεν έχουν επισκέψεις)", foreground="green")
            else:
                for customer in due_customers:
                    # customer: (id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency)
                    # Indices: 0, 1, 2, 3, 4, 5, 6, 7, 8
                    seq = customer[1]
                    name = customer[2]
                    phone = customer[3]
                    last_visit_val = format_for_display(customer[5]) if customer[5] else "-"
                    avg_freq = customer[8] if customer[8] and customer[8] > 0 else "-"
                    cust_id = customer[0]
                    tree.insert("", tk.END, values=(seq, cust_id, name, phone, last_visit_val, avg_freq))
                
                status_label.config(text=f"✓ Βρέθηκαν {len(due_customers)} πελάτες οφειλόμενοι για επίσκεψη", foreground="green")
        except Exception as e:
            status_label.config(text=f"✗ Σφάλμα: {e}", foreground="red")
            messagebox.showerror("Σφάλμα", f"Σφάλμα φόρτωσης υπενθυμίσεων: {e}")
    
    # --- Send reminder SMS ---
    def send_reminder_sms():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Προειδοποίηση", "Παρακαλώ επιλέξτε έναν πελάτη")
            return
        
        item = sel[0]
        vals = tree.item(item, 'values')
        try:
            customer_name = vals[2]
            customer_phone = vals[3]
        except Exception:
            return
        
        # Create reminder message
        message = f"Καλώς ήρθατε! Σας έχουμε να σας ξεχάσουμε για λίγο. Θα σας περιμέναμε για την επόμενη συνεδρία σας. Δείτε τα διαθέσιμα ραντεβού μας."
        
        if messagebox.askyesno("Επιβεβαίωση", f"Αποστολή υπενθύμισης SMS στον/την {customer_name};\n\nΤηλέφωνο: {customer_phone}"):
            success, message_result, sms_sid = send_sms(customer_phone, message)
            if success:
                messagebox.showinfo("Επιτυχία", f"✓ SMS αποστάλη στον/την {customer_name}")
                status_label.config(text=f"✓ SMS αποστάλη επιτυχώς στις {datetime.datetime.now().strftime('%H:%M:%S')}", foreground="green")
            else:
                messagebox.showerror("Σφάλμα", f"✗ Σφάλμα αποστολής\n\n{message_result}")
    
    # Add buttons to top frame
    create_modern_button(top_button_frame, "🔄 Ανανέωση Λίστας", load_reminders, color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "📱 Αποστολή SMS", send_reminder_sms, color='secondary').pack(side=tk.LEFT, padx=5)
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Load reminders on view open
    load_reminders()


def analytics_dashboard_view(root, form_frame):
    """Analytics Dashboard: Show customer statistics and segments"""
    # Clear previous widgets
    for widget in form_frame.winfo_children():
        widget.destroy()
    
    # Set background
    form_frame.config(bg=COLORS['bg'])
    
    # --- Title ---
    title_label = create_modern_label(form_frame, "📊 Αναλυτικά Στοιχεία", font_size=18, bold=True, color='info')
    title_label.pack(pady=20)
    
    # --- Buttons at top ---
    top_button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    top_button_frame.pack(pady=(0, 15))
    create_modern_button(top_button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack()
    
    # --- Stats cards ---
    stats_container = tk.Frame(form_frame, bg=COLORS['bg'])
    stats_container.pack(fill=tk.X, padx=30, pady=(0, 20))
    
    # Get analytics
    try:
        analytics = get_customer_analytics()
        
        # Create KPI cards
        kpi_cards = tk.Frame(stats_container, bg=COLORS['bg'])
        kpi_cards.pack(fill=tk.X)
        
        # Total customers card
        total_card = tk.Frame(kpi_cards, bg=COLORS['primary'], relief=tk.FLAT, padx=20, pady=15)
        total_card.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)
        tk.Label(total_card, text="Σύνολο Πελατών", font=('Segoe UI', 10), bg=COLORS['primary'], fg=COLORS['white']).pack()
        tk.Label(total_card, text=str(analytics.get('total_customers', 0)), font=('Segoe UI', 24, 'bold'), bg=COLORS['primary'], fg=COLORS['white']).pack()
        
        # Active customers card
        active_card = tk.Frame(kpi_cards, bg=COLORS['success'], relief=tk.FLAT, padx=20, pady=15)
        active_card.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)
        tk.Label(active_card, text="Ενεργοί Πελάτες", font=('Segoe UI', 10), bg=COLORS['success'], fg=COLORS['white']).pack()
        tk.Label(active_card, text=str(analytics.get('active_customers', 0)), font=('Segoe UI', 24, 'bold'), bg=COLORS['success'], fg=COLORS['white']).pack()
        
        # Inactive customers card
        inactive_card = tk.Frame(kpi_cards, bg=COLORS['danger'], relief=tk.FLAT, padx=20, pady=15)
        inactive_card.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)
        tk.Label(inactive_card, text="Ανενεργοί Πελάτες", font=('Segoe UI', 10), bg=COLORS['danger'], fg=COLORS['white']).pack()
        tk.Label(inactive_card, text=str(analytics.get('inactive_customers', 0)), font=('Segoe UI', 24, 'bold'), bg=COLORS['danger'], fg=COLORS['white']).pack()
        
        # Average frequency card
        avg_freq = analytics.get('avg_frequency', 0)
        freq_card = tk.Frame(kpi_cards, bg=COLORS['info'], relief=tk.FLAT, padx=20, pady=15)
        freq_card.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)
        tk.Label(freq_card, text="Μέση Συχνότητα", font=('Segoe UI', 10), bg=COLORS['info'], fg=COLORS['white']).pack()
        tk.Label(freq_card, text=f"{avg_freq:.0f} ημ.", font=('Segoe UI', 24, 'bold'), bg=COLORS['info'], fg=COLORS['white']).pack()
        
    except Exception as e:
        error_label = tk.Label(stats_container, text=f"✗ Σφάλμα φόρτωσης στατιστικών: {e}", 
                              font=('Segoe UI', 10), bg=COLORS['bg'], fg=COLORS['danger'])
        error_label.pack(pady=10)
    
    # --- Top customers frame ---
    top_frame = ttk.LabelFrame(form_frame, text="⭐ Κορυφαίοι Πελάτες (Top 5)")
    top_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb_top = ttk.Scrollbar(top_frame, orient=tk.VERTICAL)
    tree_top = ttk.Treeview(top_frame, columns=("Α/Α", "Όνομα", "Επισκέψεις", "Συχνότητα (ημ.)"), 
                            height=5, yscrollcommand=vsb_top.set)
    vsb_top.config(command=tree_top.yview)
    
    tree_top['show'] = 'headings'
    tree_top.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree_top.column("Όνομα", anchor=tk.W, width=200, minwidth=100, stretch=True)
    tree_top.column("Επισκέψεις", anchor=tk.CENTER, width=100, minwidth=80, stretch=False)
    tree_top.column("Συχνότητα (ημ.)", anchor=tk.CENTER, width=130, minwidth=100, stretch=False)
    
    tree_top.heading("#0", text="", anchor=tk.W)
    tree_top.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree_top.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree_top.heading("Επισκέψεις", text="Επισκέψεις", anchor=tk.CENTER)
    tree_top.heading("Συχνότητα (ημ.)", text="Μέση Συχνότητα", anchor=tk.CENTER)
    
    tree_top.grid(row=0, column=0, sticky="nsew")
    vsb_top.grid(row=0, column=1, sticky="ns")
    top_frame.grid_rowconfigure(0, weight=1)
    top_frame.grid_columnconfigure(0, weight=1)
    
    # --- At-risk customers frame ---
    risk_frame = ttk.LabelFrame(form_frame, text="⚠️ Πελάτες σε Κίνδυνο (Παλιές Επισκέψεις)")
    risk_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    vsb_risk = ttk.Scrollbar(risk_frame, orient=tk.VERTICAL)
    tree_risk = ttk.Treeview(risk_frame, columns=("Α/Α", "Όνομα", "Τηλέφωνο", "Τελ. Επίσκεψη"), 
                             height=5, yscrollcommand=vsb_risk.set)
    vsb_risk.config(command=tree_risk.yview)
    
    tree_risk['show'] = 'headings'
    tree_risk.column("Α/Α", anchor=tk.CENTER, width=50, minwidth=50, stretch=False)
    tree_risk.column("Όνομα", anchor=tk.W, width=200, minwidth=100, stretch=True)
    tree_risk.column("Τηλέφωνο", anchor=tk.CENTER, width=120, minwidth=80, stretch=True)
    tree_risk.column("Τελ. Επίσκεψη", anchor=tk.CENTER, width=130, minwidth=100, stretch=False)
    
    tree_risk.heading("#0", text="", anchor=tk.W)
    tree_risk.heading("Α/Α", text="Α/Α", anchor=tk.CENTER)
    tree_risk.heading("Όνομα", text="Όνομα", anchor=tk.W)
    tree_risk.heading("Τηλέφωνο", text="Τηλέφωνο", anchor=tk.CENTER)
    tree_risk.heading("Τελ. Επίσκεψη", text="Τελ. Επίσκεψη", anchor=tk.CENTER)
    
    tree_risk.grid(row=0, column=0, sticky="nsew")
    vsb_risk.grid(row=0, column=1, sticky="ns")
    risk_frame.grid_rowconfigure(0, weight=1)
    risk_frame.grid_columnconfigure(0, weight=1)
    
    # --- Load analytics function ---
    def load_analytics():
        for item in tree_top.get_children():
            tree_top.delete(item)
        for item in tree_risk.get_children():
            tree_risk.delete(item)
        
        try:
            analytics = get_customer_analytics()
            
            # Load top customers
            top_customers = analytics.get('top_customers', [])
            for seq, customer in enumerate(top_customers, 1):
                # customer: (id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency)
                tree_top.insert("", tk.END, values=(customer[1], customer[2], customer[7], customer[8] or "-"))
            
            # Load at-risk customers
            at_risk = analytics.get('at_risk', [])
            for customer in at_risk:
                last_visit_val = format_for_display(customer[5]) if customer[5] else "-"
                tree_risk.insert("", tk.END, values=(customer[1], customer[2], customer[3], last_visit_val))
        
        except Exception as e:
            messagebox.showerror("Σφάλμα", f"Σφάλμα φόρτωσης αναλυτικών: {e}")
    
    # --- Buttons ---
    button_frame = tk.Frame(form_frame, bg=COLORS['bg'])
    button_frame.pack(pady=20)
    create_modern_button(button_frame, "🔄 Ανανέωση Στατιστικών", load_analytics, color='success').pack(side=tk.LEFT, padx=5)
    create_modern_button(button_frame, "🏠 Πίσω στην Αρχική", lambda: show_main_menu(root, form_frame), color='dark').pack(side=tk.LEFT, padx=5)
    
    # Load analytics on view open
    load_analytics()


