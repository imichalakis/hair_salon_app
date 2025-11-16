import tkinter as tk
from tkinter import ttk
import app

# Create the main window
root = tk.Tk()
root.title("💇 Maria Michalaki Hair Studio")
root.geometry("1024x800")
root.resizable(True, True)

# Ensure only one window shows up
root.withdraw()  # Hide initially
root.update_idletasks()  # Process pending tasks
root.deiconify()  # Show the window

# Set modern background color
root.configure(bg=app.COLORS['bg'])

# Create a main frame for content with modern styling
content_frame = tk.Frame(root, bg=app.COLORS['bg'])
content_frame.pack(fill=tk.BOTH, expand=True)

# Create footer frame at the bottom with gradient-like styling
footer_frame = tk.Frame(root, bg=app.COLORS['dark'], height=80)
footer_frame.pack(side=tk.BOTTOM, fill=tk.X)
footer_frame.pack_propagate(False)


def create_main_menu(root, form_frame):
    """Create and display the main menu with scrollable button area"""
    # Clear previous widgets
    for widget in content_frame.winfo_children():
        widget.destroy()
    
    # Create title frame with modern styling
    title_frame = tk.Frame(content_frame, bg=app.COLORS['bg'])
    title_frame.pack(fill=tk.X, padx=20, pady=20)
    
    # Main title with modern styling
    title_label = tk.Label(
        title_frame, 
        text="💇 Maria Michalaki Hair Studio",
        font=("Segoe UI", 24, "bold"),
        bg=app.COLORS['bg'],
        fg=app.COLORS['primary']
    )
    title_label.pack()
    
    subtitle_label = tk.Label(
        title_frame,
        text="Σύστημα Διαχείρισης Πελατών",
        font=("Segoe UI", 12),
        bg=app.COLORS['bg'],
        fg=app.COLORS['text_light']
    )
    subtitle_label.pack(pady=(5, 0))
    
    # Create scrollable frame for buttons
    canvas = tk.Canvas(content_frame, bg=app.COLORS['bg'], highlightthickness=0)
    scrollbar = ttk.Scrollbar(content_frame, orient=tk.VERTICAL, command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=app.COLORS['bg'])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    # Enable mousewheel scrolling
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    # Pack canvas and scrollbar
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20, pady=5)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10))
    
    # --- Modern Menu Buttons ---
    
    # CUSTOMER MANAGEMENT SECTION
    section_label = tk.Label(
        scrollable_frame,
        text="👥 ΔΙΑΧΕΙΡΙΣΗ ΠΕΛΑΤΩΝ",
        font=("Segoe UI", 11, "bold"),
        bg=app.COLORS['bg'],
        fg=app.COLORS['text']
    )
    section_label.pack(pady=(10, 5), anchor=tk.W, padx=10)
    
    app.create_modern_button(scrollable_frame, "➕ Προσθήκη Πελάτη", 
                            lambda: app.open_customer_form(root, form_frame),
                            color='primary', width=35).pack(pady=5, padx=10, fill=tk.X)
    
    app.create_modern_button(scrollable_frame, "👥 Εμφάνιση Όλων των Πελατών", 
                            lambda: app.view_all_customers(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "🔍 Αναζήτηση Πελάτη", 
                            lambda: app.search_customer_view(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "🗑️ Διαγραφή Πελάτη", 
                            lambda: app.delete_customer_view(root, form_frame),
                            color='danger', width=35).pack(pady=5, padx=10, fill=tk.X)

    # Separator
    tk.Frame(scrollable_frame, bg=app.COLORS['border'], height=2).pack(fill=tk.X, padx=10, pady=15)
    
    # VISIT TRACKING SECTION
    section_label2 = tk.Label(
        scrollable_frame,
        text="📊 ΠΑΡΑΚΟΛΟΥΘΗΣΗ ΕΠΙΣΚΕΨΕΩΝ",
        font=("Segoe UI", 11, "bold"),
        bg=app.COLORS['bg'],
        fg=app.COLORS['text']
    )
    section_label2.pack(pady=(5, 5), anchor=tk.W, padx=10)
    
    app.create_modern_button(scrollable_frame, "✅ Γρήγορο Check-In", 
                            lambda: app.quick_check_in_view(root, form_frame),
                            color='success', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "📋 Ιστορικό Επισκέψεων", 
                            lambda: app.visit_history_view(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "🔔 Έξυπνες Υπενθυμίσεις", 
                            lambda: app.smart_reminders_view(root, form_frame),
                            color='warning', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "📊 Αναλυτικά Στοιχεία", 
                            lambda: app.analytics_dashboard_view(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)
    
    # Separator
    tk.Frame(scrollable_frame, bg=app.COLORS['border'], height=2).pack(fill=tk.X, padx=10, pady=15)
    
    # CLOUD & COMMUNICATION SECTION
    section_label3 = tk.Label(
        scrollable_frame,
        text="☁️ CLOUD & ΕΠΙΚΟΙΝΩΝΙΑ",
        font=("Segoe UI", 11, "bold"),
        bg=app.COLORS['bg'],
        fg=app.COLORS['text']
    )
    section_label3.pack(pady=(5, 5), anchor=tk.W, padx=10)

    app.create_modern_button(scrollable_frame, "☁️ Αποθήκευση στο Cloud", 
                            lambda: app.backup_to_cloud_view(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "⬇️ Επαναφορά από Cloud", 
                            lambda: app.restore_from_cloud_view(root, form_frame),
                            color='info', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "📱 Αποστολή SMS", 
                            lambda: app.send_sms_view(root, form_frame),
                            color='secondary', width=35).pack(pady=5, padx=10, fill=tk.X)
    
    # Separator
    tk.Frame(scrollable_frame, bg=app.COLORS['border'], height=2).pack(fill=tk.X, padx=10, pady=15)
    
    # SYSTEM SECTION
    section_label4 = tk.Label(
        scrollable_frame,
        text="⚙️ ΣΥΣΤΗΜΑ",
        font=("Segoe UI", 11, "bold"),
        bg=app.COLORS['bg'],
        fg=app.COLORS['text']
    )
    section_label4.pack(pady=(5, 5), anchor=tk.W, padx=10)

    app.create_modern_button(scrollable_frame, "⚙️ Ρυθμίσεις (Admin)", 
                            lambda: app.settings_view(root, form_frame),
                            color='dark', width=35).pack(pady=5, padx=10, fill=tk.X)

    app.create_modern_button(scrollable_frame, "🚪 Έξοδος", 
                            root.quit,
                            color='danger', width=35).pack(pady=5, padx=10, fill=tk.X)


# Create footer content
def create_footer():
    """Create professional footer with company and contact info"""
    # Clear footer
    for widget in footer_frame.winfo_children():
        widget.destroy()
    
    # Footer content frame
    footer_content = tk.Frame(footer_frame, bg=app.COLORS['dark'])
    footer_content.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    # Company and developer info
    company_label = tk.Label(
        footer_content,
        text="Powered by Engineering Intelligence (EI)",
        font=("Segoe UI", 10, "bold"),
        bg=app.COLORS['dark'],
        fg=app.COLORS['white']
    )
    company_label.pack()
    
    developer_label = tk.Label(
        footer_content,
        text="Developed by Ioannis Michalakis",
        font=("Segoe UI", 9),
        bg=app.COLORS['dark'],
        fg=app.COLORS['light']
    )
    developer_label.pack()
    
    contact_label = tk.Label(
        footer_content,
        text="📞 Support: +30 698 034 4281 | 📧 Contact Support for Assistance",
        font=("Segoe UI", 8),
        bg=app.COLORS['dark'],
        fg=app.COLORS['light']
    )
    contact_label.pack()
    
    version_label = tk.Label(
        footer_content,
        text="Hair Salon Manager v2.0 | © 2025 All Rights Reserved",
        font=("Segoe UI", 7),
        bg=app.COLORS['dark'],
        fg=app.COLORS['text_light']
    )
    version_label.pack()


# Set the create_main_menu function in app module to avoid circular imports
app.create_main_menu = create_main_menu

# Create footer
create_footer()

# Show main menu initially
create_main_menu(root, content_frame)

root.mainloop()
