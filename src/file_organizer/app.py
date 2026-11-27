"""
FILE ORGANIZER - Application moderne de gestion de fichiers
Permet de déplacer des fichiers vers des destinations prédéfinies via drag & drop
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import json
import os
import shutil
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from tkinterdnd2 import DND_FILES, TkinterDnD
import threading
import time


from file_organizer import VERSION
from file_organizer import paths

# Imports pour détection fichier actif (Visionneuse/Explorateur)
try:
    import psutil
    import win32gui
    import win32process
    import win32com.client
    import win32clipboard
    import pythoncom
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False


# Configuration CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Palette de couleurs rétro (basée sur l'image fournie + compléments harmonieux)
COLORS = [
    "#5B4428",  # 1. Brun foncé (de l'image)
    "#736449",  # 2. Beige taupe (de l'image)
    "#415B4A",  # 3. Vert sapin (de l'image)
    "#2D484A",  # 4. Bleu-vert pétrole (de l'image)
    "#1F2742",  # 5. Bleu marine profond (de l'image)
    "#702833",  # 6. Rouge bordeaux (de l'image)
    "#8B6F47",  # 7. Ocre doré (complément)
    "#4A5C4F",  # 8. Vert olive foncé (complément)
    "#3D4A5C",  # 9. Bleu ardoise (complément)
    "#5C3D42",  # 10. Prune foncé (complément)
    "#6B5647",  # 11. Brun moyen (complément)
    "#3A4F4A",  # 12. Vert-gris (complément)
]

def generate_text_color(bg_color):
    """Générer une couleur de texte plus lumineuse basée sur la couleur de fond"""
    # Convertir hex en RGB
    hex_color = bg_color.lstrip('#')
    r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    # Augmenter la luminosité (facteur 2.8 pour être bien visible)
    r = min(255, int(r * 2.8))
    g = min(255, int(g * 2.8))
    b = min(255, int(b * 2.8))
    
    # Retourner en hex
    return f'#{r:02x}{g:02x}{b:02x}'

# Générer automatiquement les couleurs de texte (même teinte, plus lumineuse)
TEXT_COLORS = [generate_text_color(color) for color in COLORS]

class DropZone(ctk.CTkFrame):
    """Zone de dépôt pour drag & drop"""
    
    def __init__(self, parent, index, color, text_color, on_drop_callback, on_edit_callback, on_delete_callback, on_reorder_callback):
        super().__init__(parent, fg_color=color, corner_radius=8, cursor="hand2")
        
        self.index = index
        self.color = color
        self.text_color = text_color
        self.original_color = color
        self.on_drop_callback = on_drop_callback
        self.on_edit_callback = on_edit_callback
        self.on_delete_callback = on_delete_callback
        self.on_reorder_callback = on_reorder_callback
        self.target_path = None
        
        # Taille fixe
        self.configure(width=150, height=150)
        self.grid_propagate(False)
        
        # Variable pour l'animation
        self.is_drag_over = False
        
        # Label pour le nom du dossier avec numéro
        self.label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(family="Segoe UI Semibold", size=18, weight="bold"),
            text_color=text_color,
            wraplength=130
        )
        self.label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Menu contextuel
        self.context_menu = tk.Menu(self, tearoff=0, bg="#2B2B2B", fg="white", 
                                     activebackground="#404040", activeforeground="white",
                                     bd=0, font=("Segoe UI", 10))
        self.context_menu.add_command(label="✏️ Modifier", command=self.edit)
        self.context_menu.add_command(label="🗑️ Supprimer", command=self.delete)
        
        # Bindings
        self.bind("<Button-3>", self.show_context_menu)
        self.label.bind("<Button-3>", self.show_context_menu)
        
        # Bouton du milieu : Ouvrir l'Explorateur au chemin de la cible
        self.bind("<Button-2>", self.open_in_explorer)
        self.label.bind("<Button-2>", self.open_in_explorer)
        
        # Drag & drop interne (réorganisation)
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_start_time = 0
        self.is_dragging = False
        
        # Bindings sur le carré ET sur le label
        self.bind("<ButtonPress-1>", self.on_drag_start)
        self.bind("<B1-Motion>", self.on_drag_motion)
        self.bind("<ButtonRelease-1>", self.on_drag_release)
        
        self.label.bind("<ButtonPress-1>", self.on_drag_start)
        self.label.bind("<B1-Motion>", self.on_drag_motion)
        self.label.bind("<ButtonRelease-1>", self.on_drag_release)
        
    def set_target(self, path):
        """Définir le chemin cible"""
        self.target_path = path
        if path:
            # Ajouter le numéro de la cible (1-12)
            number = f"[{self.index + 1}]"
            
            # Créer la hiérarchie du chemin
            path_obj = Path(path)
            parts = path_obj.parts
            
            # Formater la hiérarchie sur plusieurs lignes
            lines = [number]
            
            if len(parts) > 0:
                # Disque (ex: C:)
                drive = parts[0]
                lines.append(self.truncate(drive, 12))
            
            if len(parts) > 1:
                # Dossiers intermédiaires (on garde les 2 derniers niveaux max)
                if len(parts) > 3:
                    # Si beaucoup de niveaux, montrer seulement les derniers
                    lines.append("...")
                    lines.append(self.truncate(parts[-2], 12))
                else:
                    # Sinon montrer tous les dossiers intermédiaires
                    for part in parts[1:-1]:
                        lines.append(self.truncate(part, 12))
                
                # Dossier final (nom)
                lines.append(self.truncate(parts[-1], 12))
            
            display_text = "\n".join(lines)
            # Police 18px (équilibrée)
            self.label.configure(text=display_text, font=ctk.CTkFont(family="Segoe UI Semibold", size=18, weight="bold"))
        else:
            self.label.configure(text="")
    
    def truncate(self, text, max_len):
        """Tronquer un texte si trop long"""
        if len(text) > max_len:
            return text[:max_len-2] + ".."
        return text
    
    def show_context_menu(self, event):
        """Afficher le menu contextuel"""
        if self.target_path:
            self.context_menu.tk_popup(event.x_root, event.y_root)
    
    def open_in_explorer(self, event):
        """Ouvrir l'Explorateur Windows au chemin de la cible (bouton du milieu)"""
        if self.target_path:
            try:
                import os
                # Vérifier que le chemin existe
                if os.path.exists(self.target_path):
                    # Utiliser os.startfile pour ouvrir le dossier
                    os.startfile(self.target_path)
                    print(f"DEBUG - Explorateur ouvert : {self.target_path}")
                else:
                    print(f"ERREUR - Chemin inexistant : {self.target_path}")
            except Exception as e:
                print(f"ERREUR - Impossible d'ouvrir l'Explorateur : {e}")
    
    def edit(self):
        """Éditer la cible"""
        self.on_edit_callback(self.index)
    
    def delete(self):
        """Supprimer la cible"""
        self.on_delete_callback(self.index)
    
    def highlight(self):
        """Animation de highlight lors du drop"""
        original = self.original_color
        # Éclaircir la couleur
        self.configure(fg_color="#FFFFFF")
        self.after(100, lambda: self.configure(fg_color=original))
        self.after(200, lambda: self.configure(fg_color="#FFFFFF"))
        self.after(300, lambda: self.configure(fg_color=original))
    
    def success_flash(self, color=None):
        """Flash de succès (vert pour déplacement, bleu pour copie)"""
        original = self.original_color
        flash_color = color if color else "#4A7C59"  # Vert par défaut, bleu si copie
        self.configure(fg_color=flash_color)
        self.after(500, lambda: self.configure(fg_color=original))
    
    def on_drag_start(self, event):
        """Début du drag interne"""
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self.drag_start_time = time.time()
        self.is_dragging = False
    
    def on_drag_motion(self, event):
        """Mouvement du drag interne"""
        # Seulement si appui long (>0.3s) et mouvement significatif
        if time.time() - self.drag_start_time > 0.3:
            distance = ((event.x - self.drag_start_x)**2 + (event.y - self.drag_start_y)**2)**0.5
            if distance > 10:
                self.is_dragging = True
                self.configure(cursor="fleur")
                # Effet visuel de drag
                self.configure(border_width=2, border_color="#FFFFFF")
    
    def on_drag_release(self, event):
        """Fin du drag interne"""
        self.configure(cursor="hand2", border_width=0)
        
        if self.is_dragging:
            print(f"DEBUG - Drag release détecté depuis zone {self.index}")
            
            if not hasattr(self, 'on_reorder_callback') or self.on_reorder_callback is None:
                print(f"ERREUR - on_reorder_callback non défini pour zone {self.index}")
                self.is_dragging = False
                return
            
            # Trouver le widget sous la souris
            x_root, y_root = event.x_root, event.y_root
            target_widget = self.winfo_containing(x_root, y_root)
            
            print(f"DEBUG - Widget sous souris : {target_widget}")
            
            # Parcourir les parents jusqu'à trouver une DropZone
            current = target_widget
            found_zone = None
            attempts = 0
            
            while current and attempts < 10:  # Sécurité : max 10 niveaux
                if current != self and isinstance(current, DropZone):
                    found_zone = current
                    print(f"DEBUG - DropZone trouvée : index {current.index}")
                    break
                try:
                    current = current.master
                except:
                    break
                attempts += 1
            
            # Si on a trouvé une autre DropZone, échanger
            if found_zone:
                print(f"DEBUG - Échange {self.index} <-> {found_zone.index}")
                self.on_reorder_callback(self.index, found_zone.index)
            else:
                print("DEBUG - Aucune DropZone cible trouvée")
        
        self.is_dragging = False
    
    def on_drag_enter(self, event):
        """Quand un fichier survole la zone"""
        if not self.is_drag_over:
            self.is_drag_over = True
            # Effet de grossissement plus visible
            self.configure(width=170, height=170)
            # Éclaircir davantage + bordure
            self.configure(
                fg_color=self.lighten_color(self.original_color, 1.4),
                border_width=3,
                border_color="#FFFFFF"
            )
            # Agrandir le texte
            self.label.configure(font=ctk.CTkFont(family="Segoe UI Semibold", size=20, weight="bold"))
    
    def on_drag_leave(self, event):
        """Quand un fichier quitte la zone"""
        if self.is_drag_over:
            self.is_drag_over = False
            # Retour à la taille normale
            self.configure(width=150, height=150)
            # Retour à la couleur originale + pas de bordure
            self.configure(
                fg_color=self.original_color,
                border_width=0
            )
            # Retour à la taille de texte normale
            self.label.configure(font=ctk.CTkFont(family="Segoe UI Semibold", size=18, weight="bold"))
    
    def lighten_color(self, hex_color, factor=1.2):
        """Éclaircir une couleur hexadécimale"""
        # Convertir hex en RGB
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        # Éclaircir selon le facteur
        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))
        # Retourner en hex
        return f'#{r:02x}{g:02x}{b:02x}'


class AddTargetButton(ctk.CTkFrame):
    """Bouton pour ajouter une nouvelle cible"""
    
    def __init__(self, parent, on_click_callback):
        super().__init__(parent, fg_color="#2B2B2B", corner_radius=8, cursor="hand2")
        
        self.on_click_callback = on_click_callback
        
        # Taille fixe
        self.configure(width=150, height=150)
        self.grid_propagate(False)
        
        # Label avec icône +
        self.label = ctk.CTkLabel(
            self,
            text="➕\nAjouter\nune cible",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color="#888888"
        )
        self.label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Bindings
        self.bind("<Button-1>", lambda e: self.on_click_callback())
        self.label.bind("<Button-1>", lambda e: self.on_click_callback())
        
        # Hover effect
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.label.bind("<Enter>", self.on_enter)
        self.label.bind("<Leave>", self.on_leave)
    
    def on_enter(self, event):
        self.configure(fg_color="#3B3B3B")
    
    def on_leave(self, event):
        self.configure(fg_color="#2B2B2B")


class FileOrganizerApp(TkinterDnD.Tk):
    """Application principale FILE ORGANIZER"""
    
    def __init__(self):
        super().__init__()
        
        self.title(f"FILE ORGANIZER v{VERSION}")
        self.geometry("520x400")  # Optimisé pour 3 carrés
        self.minsize(180, 250)  # Minimum pour 1 carré
        
        # Icône de l'application
        try:
            icon_path = paths.asset("app.ico")
            if icon_path.exists():
                self.iconbitmap(default=str(icon_path))
        except Exception as e:
            print(f"DEBUG - Icône non chargée : {e}")
        
        # Configuration
        self.config_file = paths.config_file()
        self.log_file = paths.log_file()
        self.history_file = paths.history_file()
        
        # Données
        self.targets = {}  # {index: {"path": "", "color": "", "text_color": ""}}
        self.drop_zones = {}
        self.auto_rename = tk.BooleanVar(value=True)
        self.always_on_top = tk.BooleanVar(value=False)  # Toujours au premier plan
        self.dopusrt_path = tk.StringVar(value="")  # Chemin de dopusrt.exe (Directory Opus)
        
        # Historique des opérations (max 50)
        self.history = []  # Liste de {type, source, dest, timestamp, zone_index, copy_mode}
        self.max_history = 50
        
        # Charger la configuration
        self.load_config()
        
        # Charger l'historique persistant
        self.load_history()
        
        # Appliquer always_on_top si activé
        self.apply_always_on_top()
        
        # Interface
        self.setup_ui()
        
        # Bindings pour historique
        self.bind("<Control-z>", lambda e: self.undo_last_operation())
        self.bind("<Alt-h>", lambda e: self.show_history())
        
        # Hooks clavier globaux
        self.setup_keyboard_hooks()
        
        # Vérifier keyboard et afficher un message
        self.after(1000, self.check_keyboard_status)
        
        # Protocole de fermeture
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def check_keyboard_status(self):
        """Vérifier le status de keyboard et informer l'utilisateur"""
        if hasattr(self, 'keyboard_hooks') and self.keyboard_hooks:
            # Afficher brièvement
            temp_label = ctk.CTkLabel(
                self.main_frame,
                text="⌨️ Raccourcis globaux actifs | Alt+1-12 : Déplacer | Ctrl+Alt+1-12 : Copier",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                fg_color="#4A7C59",
                corner_radius=8,
                text_color="white",
                padx=15,
                pady=8
            )
            temp_label.place(relx=0.5, rely=0.95, anchor="s")
            self.after(3000, temp_label.destroy)
            
            self.log("INFO - Message de confirmation affiché")
        else:
            self.log("INFO - keyboard non disponible ou aucun raccourci enregistré")
    
    def setup_ui(self):
        """Créer l'interface utilisateur"""
        # Frame principal (marges réduites pour plus d'espace)
        self.main_frame = ctk.CTkFrame(self, fg_color="#1A1A1A")
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header
        header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="📁 FILE ORGANIZER",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        )
        title_label.pack(side="left")
        
        # Bouton Paramètres (roue crantée)
        settings_button = ctk.CTkButton(
            header_frame,
            text="⚙️",
            width=40,
            height=32,
            font=ctk.CTkFont(size=20),
            command=self.open_settings,
            fg_color="#2B2B2B",
            hover_color="#3B3B3B"
        )
        settings_button.pack(side="right", padx=5)
        
        # Bouton Aide
        help_button = ctk.CTkButton(
            header_frame,
            text="❓",
            width=40,
            height=32,
            font=ctk.CTkFont(size=20),
            command=self.show_help,
            fg_color="#2B2B2B",
            hover_color="#3B3B3B"
        )
        help_button.pack(side="right", padx=0)
        
        # Container pour les zones de drop (grille fluide)
        self.grid_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True)
        
        # Bind resize pour réorganiser la grille
        self.bind("<Configure>", self.reorganize_grid)
        
        # Créer les zones initiales
        self.update_drop_zones()
    
    def open_settings(self):
        """Afficher les paramètres dans la même fenêtre"""
        # Masquer le contenu principal
        self.main_frame.pack_forget()
        
        # Créer le frame des paramètres
        self.settings_frame = ctk.CTkFrame(self, fg_color="#1A1A1A")
        self.settings_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header avec bouton Retour
        header_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Bouton Retour
        back_button = ctk.CTkButton(
            header_frame,
            text="← Retour",
            width=100,
            height=32,
            font=ctk.CTkFont(size=14),
            command=self.close_settings,
            fg_color="#2B2B2B",
            hover_color="#3B3B3B"
        )
        back_button.pack(side="left")
        
        # Titre
        title_label = ctk.CTkLabel(
            header_frame,
            text="⚙️ PARAMÈTRES",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        )
        title_label.pack(side="left", padx=20)
        
        # Scrollable frame pour le contenu
        scrollable = ctk.CTkScrollableFrame(
            self.settings_frame,
            fg_color="transparent"
        )
        scrollable.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Section 1 : Options générales
        section1_label = ctk.CTkLabel(
            scrollable,
            text="📋 Options générales",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            anchor="w"
        )
        section1_label.pack(anchor="w", pady=(10, 10))
        
        # Checkbox auto-renommage
        auto_rename_check = ctk.CTkCheckBox(
            scrollable,
            text="Auto-incrémenter si fichier existe",
            variable=self.auto_rename,
            font=ctk.CTkFont(family="Segoe UI", size=13)
        )
        auto_rename_check.pack(anchor="w", pady=5, padx=20)
        
        # Checkbox always on top
        always_on_top_check = ctk.CTkCheckBox(
            scrollable,
            text="📌 Toujours au premier plan (pratique avec Visionneuse)",
            variable=self.always_on_top,
            command=self.toggle_always_on_top,
            font=ctk.CTkFont(family="Segoe UI", size=13)
        )
        always_on_top_check.pack(anchor="w", pady=5, padx=20)
        
        # Séparateur
        separator1 = ctk.CTkFrame(scrollable, height=2, fg_color="#3B3B3B")
        separator1.pack(fill="x", pady=20)
        
        # Section Directory Opus
        dopus_section_label = ctk.CTkLabel(
            scrollable,
            text="🗂️ Directory Opus (optionnel)",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            anchor="w"
        )
        dopus_section_label.pack(anchor="w", pady=(10, 10))
        
        dopus_desc = ctk.CTkLabel(
            scrollable,
            text="Si vous utilisez Directory Opus, indiquez le chemin de dopusrt.exe.\n"
                 "Les raccourcis Alt+1-12 récupéreront alors les fichiers sélectionnés dans DOpus.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            anchor="w", justify="left",
            text_color="#888888"
        )
        dopus_desc.pack(anchor="w", pady=5, padx=20)
        
        # Frame pour le champ + bouton
        dopus_frame = ctk.CTkFrame(scrollable, fg_color="transparent")
        dopus_frame.pack(fill="x", padx=20, pady=10)
        
        self.dopus_entry = ctk.CTkEntry(
            dopus_frame,
            textvariable=self.dopusrt_path,
            placeholder_text="C:\\Program Files\\GPSoftware\\Directory Opus\\dopusrt.exe",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=35
        )
        self.dopus_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        dopus_browse_btn = ctk.CTkButton(
            dopus_frame,
            text="📁 Parcourir",
            command=self.browse_dopusrt,
            width=110,
            height=35,
            font=ctk.CTkFont(size=12)
        )
        dopus_browse_btn.pack(side="left", padx=2)
        
        dopus_clear_btn = ctk.CTkButton(
            dopus_frame,
            text="✖",
            command=self.clear_dopusrt,
            width=35,
            height=35,
            font=ctk.CTkFont(size=14),
            fg_color="#5C3D42",
            hover_color="#7C4D52"
        )
        dopus_clear_btn.pack(side="left", padx=2)
        
        # Séparateur
        separator_dopus = ctk.CTkFrame(scrollable, height=2, fg_color="#3B3B3B")
        separator_dopus.pack(fill="x", pady=20)
        
        # Section 2 : Sauvegarde/Restauration
        section2_label = ctk.CTkLabel(
            scrollable,
            text="💾 Sauvegarde et Restauration",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            anchor="w"
        )
        section2_label.pack(anchor="w", pady=(10, 10))
        
        # Frame pour les boutons Export/Import
        export_import_frame = ctk.CTkFrame(scrollable, fg_color="transparent")
        export_import_frame.pack(fill="x", padx=20, pady=10)
        
        # Bouton Exporter
        export_button = ctk.CTkButton(
            export_import_frame,
            text="📤 Exporter la configuration",
            command=self.export_config,
            width=200,
            height=40,
            font=ctk.CTkFont(size=13)
        )
        export_button.pack(side="left", padx=5)
        
        # Bouton Importer
        import_button = ctk.CTkButton(
            export_import_frame,
            text="📥 Importer une configuration",
            command=self.import_config,
            width=200,
            height=40,
            font=ctk.CTkFont(size=13)
        )
        import_button.pack(side="left", padx=5)
        
        # Description
        export_desc = ctk.CTkLabel(
            scrollable,
            text="Exportez votre configuration pour la sauvegarder ou la transférer.\n"
                 "Importez une configuration pour restaurer vos tuiles.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            anchor="w",
            justify="left",
            text_color="#888888"
        )
        export_desc.pack(anchor="w", pady=5, padx=20)
        
        # Séparateur
        separator2 = ctk.CTkFrame(scrollable, height=2, fg_color="#3B3B3B")
        separator2.pack(fill="x", pady=20)
        
        # Section 3 : Raccourcis
        section3_label = ctk.CTkLabel(
            scrollable,
            text="⌨️ Raccourcis clavier",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            anchor="w"
        )
        section3_label.pack(anchor="w", pady=(10, 10))
        
        shortcuts_text = (
            "• Alt+1 à Alt+= : Déplacer vers [1]-[12]\n"
            "• Ctrl+Alt+1 à Ctrl+= : Copier vers [1]-[12]\n"
            "\n"
            "• Drag & Drop : Déplacer fichiers/dossiers\n"
            "• Ctrl + Drag & Drop : Copier fichiers/dossiers\n"
            "\n"
            "• Ctrl+Z : Annuler la dernière opération\n"
            "• Alt+H : Ouvrir / fermer l'historique\n"
            "\n"
            "• Clic milieu : Ouvrir dossier dans Explorer"
        )
        
        shortcuts_label = ctk.CTkLabel(
            scrollable,
            text=shortcuts_text,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            anchor="w",
            justify="left"
        )
        shortcuts_label.pack(anchor="w", pady=5, padx=20)
        
        # Séparateur avant footer
        separator_footer = ctk.CTkFrame(scrollable, height=2, fg_color="#3B3B3B")
        separator_footer.pack(fill="x", pady=20)
        
        # Footer : Version + Signature
        footer_frame = ctk.CTkFrame(scrollable, fg_color="transparent")
        footer_frame.pack(fill="x", pady=(10, 20))
        
        # Version
        version_footer_label = ctk.CTkLabel(
            footer_frame,
            text=f"Version {VERSION}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#888888"
        )
        version_footer_label.pack(pady=2)
        
        # Signature
        signature_label = ctk.CTkLabel(
            footer_frame,
            text="Coded with ❤️ in Tours",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#888888"
        )
        signature_label.pack(pady=2)
    
    def close_settings(self):
        """Fermer les paramètres et revenir à la vue principale"""
        # Détruire le frame des paramètres
        if hasattr(self, 'settings_frame'):
            self.settings_frame.destroy()
            del self.settings_frame
        
        # Réafficher le contenu principal
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Sauvegarder la configuration
        self.save_config()
    
    def show_help(self):
        """Afficher l'aide intégrée dans la même fenêtre"""
        # Masquer le contenu principal
        self.main_frame.pack_forget()
        
        # Créer le frame d'aide
        self.help_frame = ctk.CTkFrame(self, fg_color="#1A1A1A")
        self.help_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header avec bouton Retour
        header_frame = ctk.CTkFrame(self.help_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 10))
        
        back_button = ctk.CTkButton(
            header_frame,
            text="← Retour",
            width=100,
            height=32,
            font=ctk.CTkFont(size=14),
            command=self.close_help,
            fg_color="#2B2B2B",
            hover_color="#3B3B3B"
        )
        back_button.pack(side="left")
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="❓ AIDE",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        )
        title_label.pack(side="left", padx=20)
        
        # Scrollable frame pour le contenu
        scrollable = ctk.CTkScrollableFrame(self.help_frame, fg_color="transparent")
        scrollable.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Fonction utilitaire pour ajouter des sections
        def add_title(text):
            ctk.CTkLabel(
                scrollable, text=text,
                font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
                anchor="w"
            ).pack(anchor="w", pady=(18, 6))
        
        def add_subtitle(text):
            ctk.CTkLabel(
                scrollable, text=text,
                font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                text_color="#AAAAAA", anchor="w"
            ).pack(anchor="w", pady=(12, 4))
        
        def add_text(text):
            ctk.CTkLabel(
                scrollable, text=text,
                font=ctk.CTkFont(family="Segoe UI", size=13),
                anchor="w", justify="left", wraplength=460
            ).pack(anchor="w", pady=2, padx=10)
        
        def add_tip(text):
            tip_frame = ctk.CTkFrame(scrollable, fg_color="#2B3B2B", corner_radius=6)
            tip_frame.pack(fill="x", pady=6, padx=10)
            ctk.CTkLabel(
                tip_frame, text=f"💡 {text}",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                anchor="w", justify="left", wraplength=430,
                text_color="#A0D0A0"
            ).pack(anchor="w", padx=10, pady=6)
        
        def add_separator():
            ctk.CTkFrame(scrollable, height=1, fg_color="#3B3B3B").pack(fill="x", pady=12)
        
        # ── CONTENU DE L'AIDE ──
        
        add_title("📁 Présentation")
        add_text(
            "FILE ORGANIZER permet de déplacer ou copier rapidement des fichiers "
            "vers des dossiers de destination prédéfinis, en utilisant le glisser-déposer "
            "ou des raccourcis clavier globaux."
        )
        add_text(
            "L'application fonctionne selon deux modes :"
        )
        add_text("• Mode Explorer — sélection directe de fichiers dans l'Explorateur")
        add_text("• Mode Visionneuse — tri d'images depuis une visionneuse (XnView, Photos...)")
        
        add_separator()
        
        # ── MODE 1 ──
        add_title("🗂️ Mode 1 — Explorer classique")
        add_text(
            "Sélectionnez un ou plusieurs fichiers dans l'Explorateur Windows, "
            "puis utilisez un raccourci clavier ou le glisser-déposer."
        )
        add_subtitle("Avec raccourcis clavier")
        add_text("1. Ouvrez l'Explorateur sur un dossier")
        add_text("2. Sélectionnez un ou plusieurs fichiers")
        add_text("3. Appuyez sur Alt+1 à Alt+9 pour déplacer vers la cible")
        
        add_subtitle("Avec glisser-déposer")
        add_text("Glissez des fichiers depuis l'Explorateur sur un carré coloré de FILE ORGANIZER.")
        add_tip("Maintenez Ctrl pendant le glisser-déposer pour copier au lieu de déplacer.")
        
        add_separator()
        
        # ── MODE 2 ──
        add_title("🖼️ Mode 2 — Visionneuse + Explorer")
        add_text(
            "Ce mode permet de trier des images rapidement en naviguant dans une visionneuse. "
            "Il nécessite deux fenêtres ouvertes en parallèle :"
        )
        add_text("• Une visionneuse d'images (XnView MP, Photos, Visionneuse Windows...)")
        add_text("• Un Explorateur Windows ouvert sur le MÊME dossier")
        
        add_subtitle("Mise en place")
        add_text("1. Lancez FILE ORGANIZER")
        add_text("2. Activez « 📌 Toujours au premier plan » dans Paramètres (⚙️)")
        add_text("3. Ouvrez l'Explorateur sur le dossier d'images")
        add_text("4. Double-cliquez sur une image → elle s'ouvre dans la visionneuse")
        
        add_subtitle("Utilisation")
        add_text("1. Naviguez avec les flèches ← → dans la visionneuse")
        add_text("2. Appuyez sur Alt+1 à Alt+12 pour déplacer l'image affichée")
        add_text("3. La visionneuse passe automatiquement à l'image suivante")
        
        tip_frame = ctk.CTkFrame(scrollable, fg_color="#2B2B3B", corner_radius=6)
        tip_frame.pack(fill="x", pady=6, padx=10)
        ctk.CTkLabel(
            tip_frame,
            text=(
                "⚠️ Pourquoi l'Explorer doit rester ouvert ?\n\n"
                "La visionneuse n'expose pas le chemin complet du fichier. "
                "FILE ORGANIZER lit le nom dans la barre de titre de la visionneuse, "
                "puis le cherche parmi les fichiers listés dans l'Explorateur ouvert "
                "pour retrouver le chemin complet."
            ),
            font=ctk.CTkFont(family="Segoe UI", size=12),
            anchor="w", justify="left", wraplength=430,
            text_color="#A0A0D0"
        ).pack(anchor="w", padx=10, pady=8)
        
        add_subtitle("Visionneuses supportées")
        add_text(
            "XnView MP, XnView, Visionneuse de photos Windows, Photos (Win 10/11), "
            "IrfanView, FastStone, ImageGlass, ACDSee, et toute application affichant "
            "le nom du fichier dans la barre de titre."
        )
        
        add_separator()
        
        # ── RACCOURCIS ──
        add_title("⌨️ Raccourcis clavier")
        add_text("Les raccourcis sont globaux : ils fonctionnent même quand FILE ORGANIZER n'est pas au premier plan.")
        
        add_subtitle("Déplacement")
        add_text("Alt+1 à Alt+9 → Déplacer vers cible [1] à [9]")
        add_text("Alt+à  →  Cible [10]     Alt+)  →  Cible [11]     Alt+=  →  Cible [12]")
        
        add_subtitle("Copie")
        add_text("Ctrl+Alt+1 à Ctrl+Alt+9 → Copier vers cible [1] à [9]")
        add_text("Ctrl+Alt+à → [10]     Ctrl+Alt+) → [11]     Ctrl+Alt+= → [12]")
        
        add_subtitle("Autres")
        add_text("Ctrl+Z → Annuler la dernière opération")
        add_text("Alt+H → Ouvrir / fermer l'historique")
        
        add_subtitle("Souris")
        add_text("Clic droit sur un carré → Modifier / Supprimer la cible")
        add_text("Clic molette sur un carré → Ouvrir le dossier cible dans l'Explorateur")
        add_text("Appui long + glisser un carré → Réorganiser (échanger avec un autre)")
        
        add_separator()
        
        # ── HISTORIQUE ──
        add_title("📊 Historique et annulation")
        add_text(
            "FILE ORGANIZER conserve les 50 dernières opérations, même après fermeture. "
            "Ouvrez l'historique avec Alt+H. Chaque opération peut être "
            "annulée individuellement, ou utilisez Ctrl+Z pour la plus récente."
        )
        add_text("Annuler un déplacement ramène le fichier à sa place d'origine.")
        add_text("Annuler une copie supprime la copie créée.")
        
        add_separator()
        
        # ── SÉCURITÉ ──
        add_title("🔒 Vérification d'intégrité")
        add_text(
            "Chaque fichier déplacé ou copié est vérifié par hash SHA-256. "
            "Si le fichier est corrompu pendant le transfert, l'opération est "
            "annulée automatiquement et un message d'erreur s'affiche."
        )
        
        add_separator()
        
        # ── PARAMÈTRES ──
        add_title("⚙️ Paramètres")
        add_text("• Auto-incrémenter : ajoute _1, _2, etc. si un fichier du même nom existe déjà")
        add_text("• Toujours au premier plan : indispensable pour le mode visionneuse")
        add_text("• Exporter / Importer : sauvegardez ou restaurez votre configuration")
        
        add_separator()
        
        # ── DÉPANNAGE ──
        add_title("🔧 Dépannage")
        
        add_subtitle("Les raccourcis ne fonctionnent pas")
        add_text(
            "Vérifiez qu'au démarrage le message « Raccourcis globaux actifs » apparaît. "
            "Sinon, lancez l'application en tant qu'administrateur."
        )
        
        add_subtitle("Mode visionneuse : « Aucun fichier sélectionné »")
        add_text("Vérifiez qu'un Explorer est ouvert sur le MÊME dossier que l'image affichée dans la visionneuse.")
        
        add_subtitle("Fichiers de l'application")
        add_text(f"Configuration : {paths.config_file()}")
        add_text(f"Historique : {paths.history_file()}")
        add_text(f"Logs : {paths.log_file()}")
        add_tip("Consultez les logs pour diagnostiquer un problème. Ils contiennent le détail de chaque opération.")
        
        add_separator()
        
        # Footer
        ctk.CTkLabel(
            scrollable,
            text=f"FILE ORGANIZER v{VERSION} - Coded with ❤️ in Tours",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#666666"
        ).pack(pady=(10, 20))
    
    def close_help(self):
        """Fermer l'aide et revenir à la vue principale"""
        if hasattr(self, 'help_frame'):
            self.help_frame.destroy()
            del self.help_frame
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)
    
    def export_config(self):
        """Exporter la configuration actuelle vers un fichier JSON"""
        from tkinter import filedialog
        import json
        from datetime import datetime
        
        # Demander où sauvegarder
        filename = filedialog.asksaveasfilename(
            title="Exporter la configuration",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"file_organizer_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if filename:
            try:
                # Préparer les données à exporter
                export_data = {
                    "version": VERSION,
                    "date": datetime.now().isoformat(),
                    "auto_rename": self.auto_rename.get(),
                    "always_on_top": self.always_on_top.get(),
                    "dopusrt_path": self.dopusrt_path.get(),
                    "targets": {str(k): v for k, v in self.targets.items()}
                }
                
                # Écrire le fichier
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                messagebox.showinfo(
                    "Export réussi",
                    f"Configuration exportée avec succès !\n\n"
                    f"Fichier : {Path(filename).name}\n"
                    f"Tuiles : {len(self.targets)}"
                )
                self.log(f"INFO - Configuration exportée : {filename}")
            except Exception as e:
                messagebox.showerror(
                    "Erreur d'export",
                    f"Impossible d'exporter la configuration :\n{str(e)}"
                )
                self.log(f"ERREUR - Export configuration : {str(e)}")
    
    def normalize_targets(self, raw_targets):
        """Convertir des cibles lues en JSON en dict {int: {...}} valide

        - Clés JSON (texte "0".."11") → entiers 0..11
        - Accepte aussi une liste (ancien format éventuel)
        - Complète color / text_color manquants
        - Ignore les entrées invalides (sans chemin, index hors 0-11)
        """
        if isinstance(raw_targets, list):
            raw_targets = {i: t for i, t in enumerate(raw_targets)}
        if not isinstance(raw_targets, dict):
            raise ValueError("Format 'targets' invalide")

        targets = {}
        for key, value in raw_targets.items():
            try:
                idx = int(key)
            except (TypeError, ValueError):
                self.log(f"AVERTISSEMENT - Import : clé de cible ignorée ({key})")
                continue
            if not 0 <= idx < 12:
                self.log(f"AVERTISSEMENT - Import : index hors limites ignoré ({idx})")
                continue
            if isinstance(value, str):
                value = {"path": value}
            if not isinstance(value, dict) or not value.get("path"):
                self.log(f"AVERTISSEMENT - Import : cible {idx} sans chemin ignorée")
                continue
            targets[idx] = {
                "path": value["path"],
                "color": value.get("color") or COLORS[idx],
                "text_color": value.get("text_color") or TEXT_COLORS[idx],
            }
        return targets

    def import_config(self):
        """Importer une configuration depuis un fichier JSON"""
        from tkinter import filedialog
        import json
        
        # Demander quel fichier importer
        filename = filedialog.askopenfilename(
            title="Importer une configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                # Lire le fichier
                with open(filename, 'r', encoding='utf-8') as f:
                    import_data = json.load(f)
                
                # Vérifier la structure
                if not isinstance(import_data, dict) or "targets" not in import_data:
                    raise ValueError("Fichier de configuration invalide (manque 'targets')")

                # Normaliser les cibles (clés JSON = texte → entiers 0-11)
                new_targets = self.normalize_targets(import_data["targets"])

                # Demander confirmation
                num_targets = len(new_targets)
                if not messagebox.askyesno(
                    "Confirmer l'import",
                    f"Importer {num_targets} tuile(s) ?\n\n"
                    f"⚠️ Cela remplacera votre configuration actuelle."
                ):
                    return
                
                # Importer les données
                self.targets = new_targets

                # Importer les options si présentes
                if "auto_rename" in import_data:
                    self.auto_rename.set(bool(import_data["auto_rename"]))
                if "always_on_top" in import_data:
                    self.always_on_top.set(bool(import_data["always_on_top"]))
                    self.apply_always_on_top()
                if import_data.get("dopusrt_path"):
                    self.dopusrt_path.set(str(import_data["dopusrt_path"]))
                
                # Mettre à jour l'interface
                self.update_drop_zones()
                self.save_config()
                
                messagebox.showinfo(
                    "Import réussi",
                    f"Configuration importée avec succès !\n\n"
                    f"Tuiles restaurées : {num_targets}"
                )
                self.log(f"INFO - Configuration importée : {filename}")
                
                # Fermer les paramètres et revenir à l'accueil
                self.close_settings()
                
            except Exception as e:
                messagebox.showerror(
                    "Erreur d'import",
                    f"Impossible d'importer la configuration :\n{str(e)}"
                )
                self.log(f"ERREUR - Import configuration : {str(e)}")
    
    def reorganize_grid(self, event=None):
        """Réorganiser la grille en fonction de la taille de la fenêtre"""
        if not hasattr(self, 'grid_frame'):
            return
        
        width = self.grid_frame.winfo_width()
        
        # Calculer le nombre de colonnes (max 3) - seuils ajustés
        if width < 330:  # 1 carré: 150 + marges ~180
            cols = 1
        elif width < 500:  # 2 carrés: 300 + marges ~340
            cols = 2
        else:  # 3 carrés: 450 + marges ~500
            cols = 3
        
        # Réorganiser tous les widgets
        all_widgets = []
        for idx in sorted(self.drop_zones.keys()):
            all_widgets.append(self.drop_zones[idx])
        
        # Ajouter le bouton + si moins de 12 cibles
        if len(self.targets) < 12:
            if hasattr(self, 'add_button'):
                all_widgets.append(self.add_button)
        
        # Placer dans la grille (marges réduites)
        for i, widget in enumerate(all_widgets):
            row = i // cols
            col = i % cols
            widget.grid(row=row, column=col, padx=5, pady=5)
    
    def update_drop_zones(self):
        """Mettre à jour toutes les zones de drop"""
        # Supprimer les anciennes zones
        for zone in self.drop_zones.values():
            zone.destroy()
        self.drop_zones.clear()
        
        if hasattr(self, 'add_button'):
            self.add_button.destroy()
        
        # Créer les zones pour chaque cible
        for idx in sorted(self.targets.keys()):
            target = self.targets[idx]
            zone = DropZone(
                self.grid_frame,
                idx,
                target["color"],
                target["text_color"],
                self.on_files_dropped,
                self.edit_target,
                self.delete_target,
                self.reorder_targets
            )
            zone.set_target(target["path"])
            self.drop_zones[idx] = zone
            
            # Drag & drop depuis l'explorateur
            zone.drop_target_register(DND_FILES)
            zone.dnd_bind('<<Drop>>', lambda e, z=zone: self.on_files_dropped(e.data, z.index))
            zone.dnd_bind('<<DragEnter>>', lambda e, z=zone: z.on_drag_enter(e))
            zone.dnd_bind('<<DragLeave>>', lambda e, z=zone: z.on_drag_leave(e))
        
        # Bouton d'ajout si moins de 12 cibles
        if len(self.targets) < 12:
            self.add_button = AddTargetButton(self.grid_frame, self.add_target)
        
        # Réorganiser
        self.reorganize_grid()
    
    def add_target(self):
        """Ajouter une nouvelle cible"""
        if len(self.targets) >= 12:
            messagebox.showwarning("Limite atteinte", "Maximum 12 cibles autorisées.\n\nSupprimez une cible existante pour en ajouter une nouvelle.")
            return
        
        # Choisir un dossier
        folder = filedialog.askdirectory(title="Sélectionner le dossier cible")
        if not folder:
            return
        
        # Trouver le prochain index disponible (0-11 pour 12 cibles)
        next_idx = 0
        for i in range(12):  # ✅ CORRIGÉ : Chercher dans les 12 indices au lieu de 9
            if i not in self.targets:
                next_idx = i
                break
        
        # Créer la cible
        self.targets[next_idx] = {
            "path": folder,
            "color": COLORS[next_idx],
            "text_color": TEXT_COLORS[next_idx]
        }
        
        # Mettre à jour l'interface
        self.update_drop_zones()
        self.save_config()
    
    def edit_target(self, index):
        """Éditer une cible existante"""
        folder = filedialog.askdirectory(
            title="Modifier le dossier cible",
            initialdir=self.targets[index]["path"]
        )
        if folder:
            self.targets[index]["path"] = folder
            self.drop_zones[index].set_target(folder)
            self.save_config()
    
    def delete_target(self, index):
        """Supprimer une cible"""
        if messagebox.askyesno("Confirmation", "Supprimer cette cible ?"):
            del self.targets[index]
            self.update_drop_zones()
            self.save_config()
    
    def reorder_targets(self, from_index, to_index):
        """Réorganiser les cibles par drag and drop"""
        if from_index == to_index:
            return
        
        # Vérifier que les deux indices existent
        if from_index not in self.targets or to_index not in self.targets:
            self.log(f"ERREUR - Impossible d'échanger : indices invalides ({from_index}, {to_index})")
            return
        
        self.log(f"DEBUG - Réorganisation : {from_index} → {to_index}")
        
        # Échanger les cibles
        temp = self.targets[from_index]
        self.targets[from_index] = self.targets[to_index]
        self.targets[to_index] = temp
        
        # Mettre à jour l'interface
        self.update_drop_zones()
        self.save_config()
        
        self.log(f"INFO - Cibles {from_index + 1} et {to_index + 1} échangées")
    
    def on_files_dropped(self, data, zone_index):
        """Gérer le drop de fichiers"""
        self.log(f"DEBUG - Drop détecté sur zone {zone_index + 1}")
        
        if zone_index not in self.targets:
            self.log(f"ERREUR - Zone {zone_index} n'existe pas dans les cibles")
            return
        
        # Détecter si Ctrl est enfoncé (mode copie)
        copy_mode = False
        try:
            import keyboard as kb
            copy_mode = kb.is_pressed('ctrl')
            if copy_mode:
                self.log("DEBUG - Ctrl détecté : MODE COPIE activé")
                # Afficher un banner visuel MODE COPIE
                self.show_mode_banner("🔵 MODE COPIE (Ctrl)", "#4A7CB8")
            else:
                self.log("DEBUG - MODE DÉPLACEMENT (normal)")
        except:
            self.log("DEBUG - Impossible de détecter Ctrl, mode déplacement par défaut")
        
        # Parser les fichiers (format Windows)
        files = self.parse_dropped_files(data)
        
        if not files:
            self.log("ERREUR - Aucun fichier valide détecté")
            messagebox.showerror("Erreur", "Aucun fichier valide détecté dans le drop")
            return
        
        action = "copier" if copy_mode else "déplacer"
        self.log(f"INFO - {len(files)} fichier(s) à {action}")
        
        target_path = self.targets[zone_index]["path"]
        
        # Remettre la zone à sa taille normale (au cas où)
        if zone_index in self.drop_zones:
            self.drop_zones[zone_index].on_drag_leave(None)
        
        # Animation de highlight
        if zone_index in self.drop_zones:
            self.drop_zones[zone_index].highlight()
        
        # Barre de progression si >5 fichiers
        if len(files) > 5:
            self.show_progress_window(files, target_path, zone_index, copy_mode)
        else:
            self.move_files(files, target_path, zone_index, copy_mode=copy_mode)
    
    def parse_dropped_files(self, data):
        """Parser les fichiers droppés depuis Windows"""
        # Log pour debug
        self.log(f"DEBUG - Données brutes reçues: {repr(data)}")
        
        # tkinterdnd2 peut envoyer différents formats selon Windows
        # Format 1: {C:/path/file.txt} {D:/other/file.txt}
        # Format 2: C:/path/file.txt D:/other/file.txt
        # Format 3: chemins séparés par des espaces avec guillemets si espaces dans le chemin
        
        files = []
        
        # Si c'est une liste Python directe
        if isinstance(data, (list, tuple)):
            return [str(f) for f in data]
        
        # Convertir en string
        data = str(data).strip()
        
        # Supprimer les accolades externes si présentes
        if data.startswith('{') and data.endswith('}') and data.count('{') == 1:
            data = data[1:-1].strip()
        
        # Méthode 1: Séparer par les accolades {}
        if '{' in data:
            current = ""
            in_braces = False
            for char in data:
                if char == '{':
                    in_braces = True
                    current = ""
                elif char == '}':
                    in_braces = False
                    if current.strip():
                        # Normaliser le chemin Windows
                        path = current.strip().replace('/', '\\')
                        if os.path.exists(path):
                            files.append(path)
                        else:
                            self.log(f"DEBUG - Chemin non trouvé: {path}")
                    current = ""
                elif in_braces:
                    current += char
        
        # Méthode 2: Si pas de résultat, essayer de séparer par espaces (attention aux chemins avec espaces)
        if not files:
            # Essayer de détecter si les chemins ont des guillemets
            if '"' in data or "'" in data:
                # Extraire les chemins entre guillemets
                import re
                pattern = r'["\']([^"\']+)["\']'
                matches = re.findall(pattern, data)
                for match in matches:
                    path = match.strip().replace('/', '\\')
                    if os.path.exists(path):
                        files.append(path)
            else:
                # Essayer de séparer par espaces (risqué si chemins avec espaces)
                parts = data.split()
                for part in parts:
                    part = part.strip().replace('/', '\\')
                    if os.path.exists(part):
                        files.append(part)
        
        # Méthode 3: Si toujours rien, considérer que c'est un seul chemin
        if not files and data:
            path = data.strip().replace('/', '\\')
            if os.path.exists(path):
                files.append(path)
        
        self.log(f"DEBUG - Fichiers parsés: {files}")
        return files
    
    def move_files(self, files, target_path, zone_index, progress_callback=None, copy_mode=False):
        """Déplacer ou copier les fichiers avec vérification
        
        Args:
            files: Liste des fichiers sources
            target_path: Chemin de destination
            zone_index: Index de la zone cible
            progress_callback: Callback de progression
            copy_mode: Si True, copie au lieu de déplacer
        """
        success_count = 0
        action_verb_past = "copié" if copy_mode else "déplacé"
        
        for i, source_file in enumerate(files):
            try:
                source = Path(source_file)
                if not source.exists():
                    self.log(f"ERREUR: Source introuvable: {source}")
                    continue
                
                # Détecter si c'est un fichier ou un dossier
                is_folder = source.is_dir()
                item_type = "dossier" if is_folder else "fichier"
                
                # Calculer SHA256 uniquement pour les fichiers
                sha_before = None
                if not is_folder:
                    sha_before = self.calculate_sha256(source)
                
                # Destination
                dest_item = Path(target_path) / source.name
                
                # Gérer les éléments existants
                if dest_item.exists():
                    if self.auto_rename.get():
                        # Auto-incrémenter
                        counter = 1
                        base_name = source.name
                        while dest_item.exists():
                            if is_folder:
                                dest_item = Path(target_path) / f"{base_name}_{counter}"
                            else:
                                stem = source.stem
                                suffix = source.suffix
                                dest_item = Path(target_path) / f"{stem}_{counter}{suffix}"
                            counter += 1
                    else:
                        # Même logique pour éviter l'écrasement
                        counter = 1
                        base_name = source.name
                        while dest_item.exists():
                            if is_folder:
                                dest_item = Path(target_path) / f"{base_name}_{counter}"
                            else:
                                stem = source.stem
                                suffix = source.suffix
                                dest_item = Path(target_path) / f"{stem}_{counter}{suffix}"
                            counter += 1
                
                # Copier ou déplacer
                if copy_mode:
                    if is_folder:
                        shutil.copytree(str(source), str(dest_item))
                        self.log(f"DEBUG - Copie dossier : {source} → {dest_item}")
                    else:
                        shutil.copy2(str(source), str(dest_item))
                        self.log(f"DEBUG - Copie fichier : {source} → {dest_item}")
                else:
                    shutil.move(str(source), str(dest_item))
                    self.log(f"DEBUG - Déplacement {item_type} : {source} → {dest_item}")
                
                # Vérifier uniquement pour les fichiers
                verification_ok = True
                if not is_folder and sha_before:
                    sha_after = self.calculate_sha256(dest_item)
                    if sha_before != sha_after:
                        verification_ok = False
                        self.log(f"ERREUR VÉRIFICATION: {source.name} - SHA256 différent")
                        messagebox.showerror(
                            "Erreur de vérification",
                            f"Le {item_type} {source.name} n'a pas été correctement {action_verb_past}.\n"
                            f"L'opération a été annulée."
                        )
                        # Restaurer si possible
                        if dest_item.exists():
                            if is_folder:
                                shutil.rmtree(str(dest_item))
                            else:
                                dest_item.unlink()
                            if not copy_mode and not source.exists():
                                self.log(f"CRITIQUE - {item_type.capitalize()} perdu : {source.name}")
                
                if verification_ok:
                    success_count += 1
                    self.log(f"SUCCÈS: {source.name} ({item_type}) → {target_path} ({action_verb_past})")
                    
                    # Enregistrer dans l'historique
                    self.add_to_history(
                        operation_type="copy" if copy_mode else "move",
                        source_path=str(source),
                        dest_path=str(dest_item),
                        zone_index=zone_index,
                        is_folder=is_folder
                    )
                
            except Exception as e:
                self.log(f"ERREUR: {source_file} - {str(e)}")
                messagebox.showerror("Erreur", f"Impossible de {action_verb_past.lower()} {Path(source_file).name}:\n{str(e)}")
            
            # Callback progression
            if progress_callback:
                progress_callback(i + 1, len(files))
        
        # Animation de succès (vert pour déplacement, bleu pour copie)
        if success_count > 0 and zone_index in self.drop_zones:
            flash_color = "#4A7CB8" if copy_mode else "#4A7C59"  # Bleu si copie, vert sinon
            self.drop_zones[zone_index].success_flash(flash_color)
    
    def calculate_sha256(self, file_path):
        """Calculer le hash SHA256 d'un fichier"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def add_to_history(self, operation_type, source_path, dest_path, zone_index, is_folder=False):
        """Ajouter une opération à l'historique"""
        from datetime import datetime
        
        operation = {
            "type": operation_type,  # "move" ou "copy"
            "source": source_path,
            "dest": dest_path,
            "zone_index": zone_index,
            "is_folder": is_folder,
            "timestamp": datetime.now().isoformat(),
            "display_time": datetime.now().strftime("%H:%M:%S")
        }
        
        self.history.append(operation)
        
        # Limiter à max_history opérations
        if len(self.history) > self.max_history:
            self.history.pop(0)
        
        # Persister sur disque
        self.save_history()
        
        self.log(f"INFO - Opération ajoutée à l'historique : {operation_type} {Path(source_path).name}")
    
    def undo_last_operation(self):
        """Annuler la dernière opération (Ctrl+Z)"""
        if not self.history:
            messagebox.showinfo("Historique vide", "Aucune opération à annuler.")
            return
        
        # Récupérer la dernière opération
        operation = self.history.pop()
        self.save_history()
        
        try:
            source = Path(operation["source"])
            dest = Path(operation["dest"])
            op_type = operation["type"]
            is_folder = operation.get("is_folder", False)
            
            if op_type == "copy":
                # Copie : supprimer la destination
                if dest.exists():
                    if is_folder:
                        shutil.rmtree(str(dest))
                        self.log(f"UNDO - Dossier copié supprimé : {dest}")
                    else:
                        dest.unlink()
                        self.log(f"UNDO - Fichier copié supprimé : {dest}")
                    messagebox.showinfo(
                        "Annulation réussie",
                        f"Copie annulée :\n{dest.name}"
                    )
                else:
                    messagebox.showwarning(
                        "Fichier introuvable",
                        f"Impossible d'annuler : {dest.name} n'existe plus."
                    )
            
            elif op_type == "move":
                # Déplacement : ramener destination → source
                if dest.exists():
                    if is_folder:
                        shutil.move(str(dest), str(source))
                        self.log(f"UNDO - Dossier ramené : {dest} → {source}")
                    else:
                        shutil.move(str(dest), str(source))
                        self.log(f"UNDO - Fichier ramené : {dest} → {source}")
                    messagebox.showinfo(
                        "Annulation réussie",
                        f"Déplacement annulé :\n{dest.name} → {source.parent.name}"
                    )
                else:
                    messagebox.showwarning(
                        "Fichier introuvable",
                        f"Impossible d'annuler : {dest.name} n'existe plus."
                    )
        
        except Exception as e:
            self.log(f"ERREUR - Annulation impossible : {str(e)}")
            messagebox.showerror(
                "Erreur d'annulation",
                f"Impossible d'annuler l'opération :\n{str(e)}"
            )
            # Remettre dans l'historique si échec
            self.history.append(operation)
            self.save_history()
    
    def show_history(self):
        """Afficher/masquer l'historique des opérations (Alt+H — toggle)"""
        # Toggle : si déjà ouvert, fermer
        if hasattr(self, 'history_frame') and self.history_frame.winfo_exists():
            self.close_history()
            return
        
        # Masquer le contenu principal
        if hasattr(self, 'main_frame') and self.main_frame.winfo_ismapped():
            self.main_frame.pack_forget()
        if hasattr(self, 'settings_frame') and self.settings_frame.winfo_ismapped():
            self.settings_frame.pack_forget()
        
        # Créer le frame de l'historique
        self.history_frame = ctk.CTkFrame(self, fg_color="#1A1A1A")
        self.history_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header avec bouton Retour
        header_frame = ctk.CTkFrame(self.history_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Bouton Retour
        back_button = ctk.CTkButton(
            header_frame,
            text="← Retour",
            width=100,
            height=32,
            font=ctk.CTkFont(size=14),
            command=self.close_history,
            fg_color="#2B2B2B",
            hover_color="#3B3B3B"
        )
        back_button.pack(side="left")
        
        # Titre
        title_label = ctk.CTkLabel(
            header_frame,
            text=f"📊 HISTORIQUE ({len(self.history)} opérations)",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        )
        title_label.pack(side="left", padx=20)
        
        # Scrollable frame pour l'historique
        scrollable = ctk.CTkScrollableFrame(
            self.history_frame,
            fg_color="transparent"
        )
        scrollable.pack(fill="both", expand=True, padx=20, pady=10)
        
        if not self.history:
            # Aucune opération
            empty_label = ctk.CTkLabel(
                scrollable,
                text="Aucune opération dans l'historique.\n\nLes déplacements et copies apparaîtront ici.",
                font=ctk.CTkFont(family="Segoe UI", size=14),
                text_color="#888888"
            )
            empty_label.pack(pady=50)
        else:
            # Afficher les opérations (plus récentes en premier)
            for i, op in enumerate(reversed(self.history)):
                op_index = len(self.history) - 1 - i
                
                # Frame pour chaque opération
                op_frame = ctk.CTkFrame(scrollable, fg_color="#2B2B2B")
                op_frame.pack(fill="x", pady=5)
                
                # Type et icône
                if op["type"] == "copy":
                    icon = "📄"
                    type_text = "Copié"
                    color = "#4A7CB8"
                else:
                    icon = "📦"
                    type_text = "Déplacé"
                    color = "#4A7C59"
                
                # Header de l'opération
                op_header = ctk.CTkFrame(op_frame, fg_color="transparent")
                op_header.pack(fill="x", padx=10, pady=5)
                
                # Icône + Type
                type_label = ctk.CTkLabel(
                    op_header,
                    text=f"{icon} {type_text}",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    text_color=color
                )
                type_label.pack(side="left")
                
                # Heure
                time_label = ctk.CTkLabel(
                    op_header,
                    text=op["display_time"],
                    font=ctk.CTkFont(size=11),
                    text_color="#888888"
                )
                time_label.pack(side="left", padx=10)
                
                # Bouton Annuler
                undo_button = ctk.CTkButton(
                    op_header,
                    text="↶ Annuler",
                    width=80,
                    height=28,
                    command=lambda idx=op_index: self.undo_specific_operation(idx),
                    fg_color="#3B3B3B",
                    hover_color="#4B4B4B"
                )
                undo_button.pack(side="right")
                
                # Détails
                source_name = Path(op["source"]).name
                dest_name = Path(op["dest"]).name
                zone_num = op["zone_index"] + 1
                
                detail_text = f"{source_name} → [{ zone_num}] {dest_name}"
                
                detail_label = ctk.CTkLabel(
                    op_frame,
                    text=detail_text,
                    font=ctk.CTkFont(size=12),
                    anchor="w"
                )
                detail_label.pack(fill="x", padx=10, pady=(0, 5))
    
    def undo_specific_operation(self, index):
        """Annuler une opération spécifique de l'historique"""
        if index >= len(self.history):
            messagebox.showerror("Erreur", "Opération introuvable dans l'historique.")
            return
        
        # Récupérer l'opération
        operation = self.history[index]
        
        # Confirmation
        source_name = Path(operation["source"]).name
        op_type = "copie" if operation["type"] == "copy" else "déplacement"
        
        if not messagebox.askyesno(
            "Confirmer l'annulation",
            f"Annuler ce {op_type} ?\n\n{source_name}"
        ):
            return
        
        # Retirer de l'historique
        self.history.pop(index)
        self.save_history()
        
        # Effectuer l'annulation
        try:
            source = Path(operation["source"])
            dest = Path(operation["dest"])
            op_type_code = operation["type"]
            is_folder = operation.get("is_folder", False)
            
            if op_type_code == "copy":
                if dest.exists():
                    if is_folder:
                        shutil.rmtree(str(dest))
                    else:
                        dest.unlink()
                    self.log(f"UNDO - Copie annulée : {dest}")
            
            elif op_type_code == "move":
                if dest.exists():
                    if is_folder:
                        shutil.move(str(dest), str(source))
                    else:
                        shutil.move(str(dest), str(source))
                    self.log(f"UNDO - Déplacement annulé : {dest} → {source}")
            
            # Recharger l'historique
            self.close_history()
            self.show_history()
            
        except Exception as e:
            self.log(f"ERREUR - Annulation impossible : {str(e)}")
            messagebox.showerror(
                "Erreur d'annulation",
                f"Impossible d'annuler :\n{str(e)}"
            )
            # Remettre dans l'historique
            self.history.insert(index, operation)
            self.save_history()
    
    def close_history(self):
        """Fermer l'historique et revenir à la vue principale"""
        # Détruire le frame de l'historique
        if hasattr(self, 'history_frame'):
            self.history_frame.destroy()
            del self.history_frame
        
        # Réafficher le contenu principal
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)
    
    def show_progress_window(self, files, target_path, zone_index, copy_mode=False):
        """Afficher une fenêtre de progression"""
        action_title = "Copie" if copy_mode else "Déplacement"
        action_verb = "Copie" if copy_mode else "Déplacement"
        
        progress_window = ctk.CTkToplevel(self)
        progress_window.title(f"{action_title} en cours...")
        progress_window.geometry("400x150")
        progress_window.transient(self)
        progress_window.grab_set()
        
        # Label
        label = ctk.CTkLabel(
            progress_window,
            text=f"{action_verb} de {len(files)} fichier(s)...",
            font=ctk.CTkFont(family="Segoe UI", size=14)
        )
        label.pack(pady=20)
        
        # Barre de progression
        progress_bar = ctk.CTkProgressBar(progress_window, width=350)
        progress_bar.pack(pady=10)
        progress_bar.set(0)
        
        # Label de progression
        progress_label = ctk.CTkLabel(progress_window, text="0 / 0")
        progress_label.pack()
        
        def update_progress(current, total):
            progress = current / total
            progress_bar.set(progress)
            progress_label.configure(text=f"{current} / {total}")
            if current >= total:
                progress_window.after(500, progress_window.destroy)
        
        # Lancer l'opération dans un thread
        def move_thread():
            self.move_files(files, target_path, zone_index, update_progress, copy_mode)
        
        threading.Thread(target=move_thread, daemon=True).start()
    
    def setup_keyboard_hooks(self):
        """Configurer les hooks clavier globaux (Alt+1 à Alt+12)"""
        try:
            import keyboard as kb
            
            self.log("INFO - Bibliothèque keyboard détectée, activation des raccourcis")
            
            # Enregistrer les callbacks pour Alt+1 à Alt+9
            self.keyboard_hooks = []
            
            for i in range(1, 10):
                try:
                    # Enregistrer le hotkey global (mode déplacement)
                    hotkey = f'alt+{i}'
                    kb.add_hotkey(hotkey, lambda idx=i-1: self.on_keyboard_hotkey(idx, False), suppress=True)
                    self.keyboard_hooks.append(hotkey)
                    self.log(f"INFO - Raccourci Alt+{i} enregistré avec keyboard")
                except Exception as e:
                    self.log(f"ERREUR - Impossible d'enregistrer Alt+{i} avec keyboard: {e}")
            
            # Ajouter les raccourcis pour les carrés 10, 11, 12 (touches AZERTY sans Shift)
            additional_keys = [
                ('à', 9, '10'),   # Alt+à → Carré 10 (index 9)
                (')', 10, '11'),  # Alt+) → Carré 11 (index 10)
                ('=', 11, '12'),  # Alt+= → Carré 12 (index 11)
            ]
            
            for key, index, display_num in additional_keys:
                try:
                    hotkey = f'alt+{key}'
                    kb.add_hotkey(hotkey, lambda idx=index: self.on_keyboard_hotkey(idx, False), suppress=True)
                    self.keyboard_hooks.append(hotkey)
                    self.log(f"INFO - Raccourci Alt+{key} enregistré avec keyboard (Carré {display_num})")
                except Exception as e:
                    self.log(f"ERREUR - Impossible d'enregistrer Alt+{key} avec keyboard: {e}")
            
            # Ajouter les raccourcis Ctrl+Alt pour MODE COPIE (1 à 9)
            for i in range(1, 10):
                try:
                    hotkey = f'ctrl+alt+{i}'
                    kb.add_hotkey(hotkey, lambda idx=i-1: self.on_keyboard_hotkey(idx, True), suppress=True)
                    self.keyboard_hooks.append(hotkey)
                    self.log(f"INFO - Raccourci Ctrl+Alt+{i} enregistré avec keyboard (COPIE vers {i})")
                except Exception as e:
                    self.log(f"ERREUR - Impossible d'enregistrer Ctrl+Alt+{i} avec keyboard: {e}")
            
            # Ajouter les raccourcis Ctrl+Alt pour MODE COPIE (10, 11, 12)
            for key, index, display_num in additional_keys:
                try:
                    hotkey = f'ctrl+alt+{key}'
                    kb.add_hotkey(hotkey, lambda idx=index: self.on_keyboard_hotkey(idx, True), suppress=True)
                    self.keyboard_hooks.append(hotkey)
                    self.log(f"INFO - Raccourci Ctrl+Alt+{key} enregistré avec keyboard (COPIE vers {display_num})")
                except Exception as e:
                    self.log(f"ERREUR - Impossible d'enregistrer Ctrl+Alt+{key} avec keyboard: {e}")
            
            if self.keyboard_hooks:
                self.log(f"INFO - {len(self.keyboard_hooks)} raccourci(s) enregistré(s) avec keyboard")
                self.log("INFO - Raccourcis clavier activés avec succès")
            else:
                self.log("ERREUR - Aucun raccourci n'a pu être enregistré")
                
        except ImportError:
            self.log("INFO - keyboard non disponible, installer avec: pip install keyboard")
            self.log("INFO - Raccourcis clavier désactivés")
    
    def on_keyboard_hotkey(self, index, copy_mode=False):
        """Callback appelé quand un hotkey keyboard est activé
        
        IMPORTANT: Ce callback tourne dans le thread 'keyboard'.
        On capture la fenêtre active ICI car quand self.after() 
        s'exécutera dans le thread Tkinter, le focus aura changé.
        
        Args:
            index: Index de la cible (0-11)
            copy_mode: Si True, copie au lieu de déplacer
        """
        mode_text = "COPIE" if copy_mode else "DÉPLACEMENT"
        shortcut = f"Ctrl+Alt+{index + 1}" if copy_mode else f"Alt+{index + 1}"
        self.log(f"DEBUG - Hotkey keyboard détecté : {shortcut} (MODE {mode_text})")
        
        # CRITIQUE : Capturer la fenêtre active MAINTENANT (dans le thread keyboard)
        # car quand self.after() s'exécute, le focus peut avoir changé vers FILE ORGANIZER
        captured_hwnd = None
        captured_title = ""
        captured_pid = 0
        
        if HAS_WIN32:
            try:
                captured_hwnd = win32gui.GetForegroundWindow()
                captured_title = win32gui.GetWindowText(captured_hwnd)
                _, captured_pid = win32process.GetWindowThreadProcessId(captured_hwnd)
                self.log(f"DEBUG - Fenêtre capturée au moment du hotkey : '{captured_title}' (hwnd={captured_hwnd}, pid={captured_pid})")
            except Exception as e:
                self.log(f"ERREUR - Capture fenêtre active : {e}")
        
        # Exécuter dans le thread principal Tkinter (avec les infos capturées)
        self.after(0, lambda: self.handle_hotkey(index, copy_mode, captured_hwnd, captured_title, captured_pid))
    
    def handle_hotkey(self, target_index, copy_mode=False, captured_hwnd=None, captured_title="", captured_pid=0):
        """Gérer l'activation d'un raccourci clavier
        
        Args:
            target_index: Index de la cible (0-11)
            copy_mode: Si True, copie au lieu de déplacer
            captured_hwnd: Handle de la fenêtre active capturé dans le thread keyboard
            captured_title: Titre de la fenêtre active capturé dans le thread keyboard
            captured_pid: PID du processus capturé dans le thread keyboard
        """
        shortcut = f"Ctrl+Alt+{target_index + 1}" if copy_mode else f"Alt+{target_index + 1}"
        action = "COPIE" if copy_mode else "DÉPLACEMENT"
        action_verb = "Copie" if copy_mode else "Déplacement"
        
        self.log(f"DEBUG - Hotkey détecté pour index {target_index} ({shortcut}) - MODE {action}")
        
        if target_index not in self.targets:
            self.log(f"AVERTISSEMENT - {shortcut} : Aucune cible configurée")
            messagebox.showwarning(
                "Aucune cible",
                f"Le raccourci {shortcut} n'a pas de cible configurée.\n\n"
                f"Configurez d'abord une cible pour cette position."
            )
            return
        
        target_path = self.targets[target_index]["path"]
        self.log(f"INFO - Cible trouvée : {target_path}")
        
        # Afficher un message temporaire pour indiquer que le raccourci est détecté
        self.show_temporary_message(f"{shortcut} détecté...")
        
        # Récupérer les fichiers depuis la fenêtre active (Visionneuse ou Explorateur)
        # On passe les infos capturées pour éviter le problème de changement de focus
        self.log("DEBUG - Tentative de récupération du fichier depuis la fenêtre active...")
        files = self.get_file_from_active_window(captured_hwnd, captured_title, captured_pid)
        self.log(f"DEBUG - Fichiers récupérés : {files}")
        
        if not files:
            self.log(f"AVERTISSEMENT - {shortcut} : Aucun fichier détecté")
            messagebox.showinfo(
                f"{shortcut} détecté",
                f"Raccourci détecté pour : {Path(target_path).name}\n\n"
                f"❌ Aucun fichier sélectionné dans l'Explorateur Windows.\n\n"
                f"Sélectionnez d'abord des fichiers dans l'Explorateur,\n"
                f"ou ouvrez une image dans la Visionneuse,\n"
                f"puis appuyez sur {shortcut}."
            )
            return
        
        # Copier ou déplacer les fichiers
        self.log(f"INFO - Raccourci {shortcut} : {action} de {len(files)} fichier(s) vers {target_path}")
        
        # Message de confirmation
        self.show_temporary_message(f"{action_verb} de {len(files)} fichier(s)...")
        
        # Animation visuelle (vert pour déplacement, bleu pour copie)
        if target_index in self.drop_zones:
            self.drop_zones[target_index].highlight()
            flash_color = "#4A7CB8" if copy_mode else "#4A7C59"  # Bleu si copie, vert sinon
            self.after(500, lambda: self.drop_zones[target_index].success_flash(flash_color))
        
        # Utiliser la méthode de déplacement/copie
        if len(files) > 5:
            self.show_progress_window(files, target_path, target_index, copy_mode)
        else:
            self.move_files(files, target_path, target_index, copy_mode=copy_mode)
    
    def show_temporary_message(self, message):
        """Afficher un message temporaire dans l'interface"""
        # Créer un label temporaire au centre de la fenêtre
        temp_label = ctk.CTkLabel(
            self.main_frame,
            text=message,
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            fg_color="#4A7C59",
            corner_radius=8,
            text_color="white",
            padx=20,
            pady=10
        )
        temp_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Supprimer après 1 seconde
        self.after(1000, temp_label.destroy)
    
    def show_mode_banner(self, message, bg_color="#4A7CB8"):
        """Afficher un banner en haut pour indiquer le mode (COPIE/DÉPLACEMENT)"""
        # Créer un banner en haut de la fenêtre
        banner = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            fg_color=bg_color,
            text_color="white",
            height=35
        )
        banner.place(relx=0.5, rely=0.02, anchor="n")
        
        # Supprimer après 1.5 secondes
        self.after(1500, banner.destroy)
    
    def get_file_from_active_window(self, captured_hwnd=None, captured_title="", captured_pid=0):
        """Récupérer le fichier depuis la fenêtre active (Visionneuse ou Explorateur)
        
        Args:
            captured_hwnd: Handle de fenêtre pré-capturé (depuis le thread keyboard)
            captured_title: Titre de fenêtre pré-capturé
            captured_pid: PID du processus pré-capturé
        """
        if not HAS_WIN32:
            self.log("AVERTISSEMENT - Modules win32 non disponibles")
            return []
        
        try:
            import os
            
            # Utiliser les infos pré-capturées si disponibles,
            # sinon fallback sur GetForegroundWindow (cas du drag&drop par ex.)
            if captured_hwnd and captured_title:
                hwnd = captured_hwnd
                window_title = captured_title
                pid = captured_pid
                self.log(f"DEBUG - Utilisation fenêtre pré-capturée : '{window_title}' (pid={pid})")
            else:
                hwnd = win32gui.GetForegroundWindow()
                window_title = win32gui.GetWindowText(hwnd)
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                self.log(f"DEBUG - Fenêtre active (live) : '{window_title}' (pid={pid})")
            
            # Extensions d'images supportées
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.ico', '.heic', '.raw', '.cr2', '.nef', '.arw']
            
            # Détection du nom de process (plus fiable que le titre)
            process_name = ""
            try:
                if pid:
                    process_name = psutil.Process(pid).name().lower()
                    self.log(f"DEBUG - Process actif : {process_name}")
            except Exception as e:
                self.log(f"DEBUG - Impossible de lire le process : {e}")
            
            # Ignorer si la fenêtre capturée est FILE ORGANIZER lui-même
            if "file organizer" in window_title.lower():
                self.log("DEBUG - Fenêtre active = FILE ORGANIZER, fallback sur Explorer sélection")
                files = self.get_selected_files_from_explorer()
                if files:
                    return files
                if self.dopusrt_path.get().strip():
                    self.log("DEBUG - Explorer vide, tentative via Directory Opus...")
                    return self.get_files_from_directory_opus()
                return []
            
            # Détection Directory Opus : par process OU par titre
            is_dopus = (
                "dopus" in process_name or
                "directory opus" in window_title.lower() or
                "dopus" in window_title.lower()
            )
            if is_dopus:
                self.log(f"DEBUG - Directory Opus détecté (process='{process_name}', titre='{window_title}')")
                if self.dopusrt_path.get().strip():
                    return self.get_files_from_directory_opus()
                else:
                    self.log("AVERTISSEMENT - Directory Opus détecté mais dopusrt.exe non configuré (Paramètres ⚙️)")
                    return []
            
            # Vérifier si c'est une visionneuse d'images
            # Liste de mots-clés pour détecter les visionneuses
            viewer_keywords = [
                "xnview", "xnviewmp",          # XnView MP / XnView
                "photo",                         # Photos Windows, Visionneuse de photos
                "irfanview",                     # IrfanView
                "faststone",                     # FastStone
                "imageglass",                    # ImageGlass
                "acdsee",                        # ACDSee
                "picasa",                        # Picasa
                "visionneuse",                   # Visionneuse de photos Windows (FR)
                "viewer",                        # Generic viewer
                "aperçu",                        # Aperçu (macOS FR, au cas où)
            ]
            
            is_image_viewer = False
            
            title_lower = window_title.lower()
            
            for keyword in viewer_keywords:
                if keyword in title_lower:
                    is_image_viewer = True
                    self.log(f"DEBUG - Visionneuse détectée via mot-clé '{keyword}' !")
                    break
            
            if not is_image_viewer:
                # Vérifier si le titre se termine par une extension d'image
                for ext in image_extensions:
                    if title_lower.endswith(ext.lower()):
                        is_image_viewer = True
                        self.log(f"DEBUG - Visionneuse détectée (titre finit par {ext}) !")
                        break
            
            if is_image_viewer:
                self.log("DEBUG - Visionneuse d'images détectée (Photos ou XnView) !")
                
                # Utiliser le PID pré-capturé
                self.log(f"DEBUG - PID du processus : {pid}")
                
                try:
                    process = psutil.Process(pid)
                    self.log(f"DEBUG - Nom du processus : {process.name()}")
                    
                    # MÉTHODE 1 : Lire les arguments de ligne de commande
                    # La Visionneuse est lancée avec : rundll32.exe ... fichier.jpg
                    cmdline = process.cmdline()
                    self.log(f"DEBUG - Ligne de commande : {cmdline}")
                    
                    # Chercher un fichier image dans les arguments
                    for arg in cmdline:
                        # Vérifier si c'est un chemin de fichier
                        if any(arg.lower().endswith(ext) for ext in image_extensions):
                            if os.path.exists(arg) and os.path.isfile(arg):
                                self.log(f"DEBUG - ✓ Fichier trouvé via cmdline : {arg}")
                                return [arg]
                    
                    # MÉTHODE 2 : Lire les fichiers ouverts par le processus
                    self.log("DEBUG - Tentative via open_files()...")
                    for item in process.open_files():
                        file_path = item.path
                        if any(file_path.lower().endswith(ext) for ext in image_extensions):
                            if os.path.exists(file_path) and os.path.isfile(file_path):
                                self.log(f"DEBUG - ✓ Fichier trouvé via open_files : {file_path}")
                                return [file_path]
                    
                    # EXTRACTION DU NOM DU FICHIER depuis le titre de la fenêtre
                    # (nécessaire pour toutes les méthodes suivantes)
                    filename = None
                    
                    # Cas 1: Titre avec " - " (XnView MP, ancienne Visionneuse)
                    # Formats possibles:
                    #   "fichier.png - XnView MP"
                    #   "D:\path\fichier.png - XnView MP"
                    #   "fichier.png [1/156] - XnView MP"
                    #   "fichier.png - Visionneuse de photos Windows"
                    if " - " in window_title:
                        raw_part = window_title.split(" - ")[0].strip()
                        self.log(f"DEBUG - Partie brute avant ' - ' : {raw_part}")
                        
                        # Retirer les éventuels index [1/156] ou (1/156)
                        import re
                        raw_part = re.sub(r'\s*[\[\(]\d+/\d+[\]\)]\s*$', '', raw_part).strip()
                        
                        # Si c'est un chemin complet (contient \ ou /), extraire le nom
                        if '\\' in raw_part or '/' in raw_part:
                            filename = os.path.basename(raw_part)
                        else:
                            filename = raw_part
                        
                        self.log(f"DEBUG - Nom de fichier extrait du titre : {filename}")
                    
                    # Cas 2: Titre est directement le nom du fichier (app Photos moderne)
                    # Ex: "20250102_213327_IMG_3753.PNG"
                    elif any(window_title.lower().endswith(ext.lower()) for ext in image_extensions):
                        filename = window_title.strip()
                        self.log(f"DEBUG - Nom de fichier extrait du titre : {filename}")
                    
                    # Cas 3: Photos Windows 11 - titre peut être "Photos - fichier.png" 
                    elif "photo" in window_title.lower():
                        # Essayer d'extraire un nom de fichier du titre
                        parts = window_title.split(" - ")
                        for part in parts:
                            part = part.strip()
                            for ext in image_extensions:
                                if part.lower().endswith(ext):
                                    filename = part
                                    self.log(f"DEBUG - Nom de fichier extrait (Photos Win11) : {filename}")
                                    break
                            if filename:
                                break
                    
                    if not filename:
                        self.log("AVERTISSEMENT - Impossible d'extraire le nom du fichier depuis le titre")
                        return []
                    
                    # MÉTHODE PRIORITAIRE : Chercher dans les fenêtres Explorer ouvertes
                    # C'est la méthode la plus rapide et fiable pour le workflow :
                    # - Explorer ouvert sur le dossier
                    # - Visionneuse affiche une image du dossier
                    # - Alt+1 pour déplacer
                    self.log("DEBUG - Tentative via fenêtres Explorer ouvertes (PRIORITAIRE)...")
                    explorer_result = self.find_file_in_explorer_windows(filename)
                    if explorer_result:
                        return explorer_result
                    
                    # MÉTHODE 2.5 : Windows Search Index (ULTRA-RAPIDE !)
                    # Utilise l'index Windows au lieu de parcourir les disques
                    self.log("DEBUG - Tentative via Windows Search Index...")
                    try:
                        from win32com.client import Dispatch
                        
                        # Créer la connexion à Windows Search
                        objConnection = Dispatch("ADODB.Connection")
                        objRecordset = Dispatch("ADODB.Recordset")
                        
                        # Se connecter au catalogue de recherche Windows
                        objConnection.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows';")
                        
                        # Requête SQL pour chercher le fichier dans l'index
                        # Recherche par nom de fichier dans TOUT l'index
                        sql = f"SELECT System.ItemPathDisplay FROM SystemIndex WHERE System.FileName = '{filename}'"
                        
                        self.log(f"DEBUG - Recherche dans index Windows : {filename}")
                        objRecordset.Open(sql, objConnection)
                        
                        # Parcourir les résultats
                        found_paths = []
                        while not objRecordset.EOF:
                            file_path = objRecordset.Fields("System.ItemPathDisplay").Value
                            if file_path and os.path.exists(file_path):
                                found_paths.append(file_path)
                                self.log(f"DEBUG - Index Windows : trouvé {file_path}")
                            objRecordset.MoveNext()
                        
                        objRecordset.Close()
                        objConnection.Close()
                        
                        # Si on a trouvé exactement 1 fichier, c'est forcément le bon !
                        if len(found_paths) == 1:
                            self.log(f"DEBUG - ✓ Fichier trouvé via Windows Search Index : {found_paths[0]}")
                            return found_paths
                        elif len(found_paths) > 1:
                            # Plusieurs fichiers avec le même nom
                            # Prendre le plus récent (le plus probable d'être ouvert)
                            self.log(f"DEBUG - Plusieurs fichiers trouvés ({len(found_paths)}), utilisation du plus récent")
                            most_recent = max(found_paths, key=lambda p: os.path.getmtime(p))
                            self.log(f"DEBUG - ✓ Fichier le plus récent : {most_recent}")
                            return [most_recent]
                    
                    except Exception as e:
                        self.log(f"DEBUG - Erreur Windows Search Index : {e}")
                    
                    # MÉTHODE 2.5 : Lire l'historique dans le registre Windows
                    self.log("DEBUG - Tentative via registre Windows...")
                    try:
                        import winreg
                        
                        # Clé de registre de la Visionneuse Windows
                        reg_paths = [
                            r"Software\Microsoft\Windows Photo Viewer\Viewer\FileList",
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\RecentDocs\.png",
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\RecentDocs\.jpg",
                        ]
                        
                        for reg_path in reg_paths:
                            try:
                                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_READ)
                                
                                # Lire les valeurs
                                i = 0
                                while True:
                                    try:
                                        value_name, value_data, value_type = winreg.EnumValue(key, i)
                                        
                                        # Convertir les données binaires en string si nécessaire
                                        if isinstance(value_data, bytes):
                                            try:
                                                # Tenter de décoder en UTF-16 (format Windows)
                                                file_str = value_data.decode('utf-16-le').rstrip('\x00')
                                                
                                                # Vérifier si ça ressemble à un chemin et contient notre filename
                                                if '\\' in file_str and filename.lower() in file_str.lower():
                                                    # Extraire juste le chemin (peut contenir des caractères parasites)
                                                    if os.path.exists(file_str) and os.path.isfile(file_str):
                                                        self.log(f"DEBUG - ✓ Fichier trouvé via registre : {file_str}")
                                                        winreg.CloseKey(key)
                                                        return [file_str]
                                            except:
                                                pass
                                        
                                        i += 1
                                    except OSError:
                                        break
                                
                                winreg.CloseKey(key)
                            except FileNotFoundError:
                                continue
                            except Exception as e:
                                self.log(f"DEBUG - Erreur lecture registre {reg_path}: {e}")
                                continue
                    
                    except Exception as e:
                        self.log(f"DEBUG - Erreur registre Windows : {e}")
                    
                    # MÉTHODE 3 : Chercher dans les processus images ciblés
                    self.log("DEBUG - Recherche dans processus images (XnView, Photos, etc.)...")
                    
                    try:
                        # Liste des processus pour visionneuses d'images
                        image_processes = [
                            'Microsoft.Photos.exe',  # App Photos Windows 10/11
                            'Photos.exe',            # Variante
                            'xnviewmp.exe',          # XnView MP
                            'XnView.exe',            # XnView classique
                            'explorer.exe'           # Parfois utilisé pour prévisualiser
                        ]
                        
                        # Parcourir SEULEMENT ces processus (rapide !)
                        for proc in psutil.process_iter(['pid', 'name']):
                            try:
                                proc_name = proc.info['name']
                                
                                # Si c'est un processus suspect
                                if proc_name.lower() in [p.lower() for p in image_processes]:
                                    # Lire ses fichiers ouverts
                                    for item in proc.open_files():
                                        file_path = item.path
                                        file_name = os.path.basename(file_path)
                                        
                                        # Si le nom correspond ET c'est une image
                                        if file_name == filename:
                                            if any(file_path.lower().endswith(ext) for ext in image_extensions):
                                                if os.path.exists(file_path) and os.path.isfile(file_path):
                                                    self.log(f"DEBUG - ✓ Fichier trouvé via {proc_name} (PID {proc.info['pid']}) : {file_path}")
                                                    return [file_path]
                            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                                continue
                    except Exception as e:
                        self.log(f"DEBUG - Erreur recherche processus ciblés : {e}")
                    
                    # MÉTHODE 4 : Recent Items Windows (peut être désactivé)
                    self.log("DEBUG - Tentative via Recent Items Windows...")
                    try:
                        # Accéder aux fichiers récents via Shell
                        import win32com.client
                        shell = win32com.client.Dispatch("Shell.Application")
                        
                        # Namespace 22 = Recent Items (Fichiers récents)
                        recent_folder = shell.NameSpace(22)
                        if recent_folder:
                            self.log("DEBUG - Accès aux Recent Items Windows...")
                            for item in recent_folder.Items():
                                try:
                                    item_path = item.Path
                                    item_name = os.path.basename(item_path)
                                    
                                    # Comparer le nom du fichier
                                    if item_name == filename:
                                        if os.path.exists(item_path) and os.path.isfile(item_path):
                                            self.log(f"DEBUG - ✓ Fichier trouvé dans Recent Items : {item_path}")
                                            return [item_path]
                                except:
                                    continue
                    except Exception as e:
                        self.log(f"DEBUG - Erreur Recent Items : {e}")
                    
                    # MÉTHODE 5 : Recherche dans dossiers utilisateur et tous les lecteurs
                    
                    # Méthode 1: Chercher dans les dossiers utilisateur
                    from pathlib import Path
                    import string
                    
                    user_folders = [
                        Path.home() / "Documents",
                        Path.home() / "Desktop", 
                        Path.home() / "Downloads",
                        Path.home() / "Pictures",
                        Path.home() / "Images"
                    ]
                    
                    for folder in user_folders:
                        if folder.exists():
                            self.log(f"DEBUG - Recherche dans {folder}...")
                            # Recherche récursive (limité à 3 niveaux)
                            try:
                                for file in folder.rglob(filename):
                                    if file.is_file():
                                        self.log(f"DEBUG - ✓ Fichier trouvé : {file}")
                                        return [str(file)]
                            except Exception as e:
                                self.log(f"DEBUG - Erreur recherche dans {folder}: {e}")
                    
                    # Méthode 2: Chercher dans tous les disques (C:, D:, E:, etc.)
                    self.log("DEBUG - Recherche dans tous les lecteurs...")
                    try:
                        # Obtenir tous les lecteurs disponibles
                        import os
                        available_drives = []
                        for letter in string.ascii_uppercase:
                            drive = f"{letter}:\\"
                            if os.path.exists(drive):
                                available_drives.append(drive)
                        
                        self.log(f"DEBUG - Lecteurs trouvés : {available_drives}")
                        
                        # Chercher dans chaque lecteur (recherche à 3 niveaux max)
                        for drive in available_drives:
                            try:
                                self.log(f"DEBUG - Recherche dans {drive}...")
                                drive_path = Path(drive)
                                
                                # Niveau 1 : D:\fichier.png
                                for item1 in drive_path.iterdir():
                                    if item1.is_file() and item1.name == filename:
                                        self.log(f"DEBUG - ✓ Fichier trouvé (niveau 1) : {item1}")
                                        return [str(item1)]
                                    
                                    # Niveau 2 : D:\Dossier\fichier.png
                                    elif item1.is_dir():
                                        try:
                                            for item2 in item1.iterdir():
                                                if item2.is_file() and item2.name == filename:
                                                    self.log(f"DEBUG - ✓ Fichier trouvé (niveau 2) : {item2}")
                                                    return [str(item2)]
                                                
                                                # Niveau 3 : D:\Documents\Images\fichier.png
                                                elif item2.is_dir():
                                                    try:
                                                        for item3 in item2.iterdir():
                                                            if item3.is_file() and item3.name == filename:
                                                                self.log(f"DEBUG - ✓ Fichier trouvé (niveau 3) : {item3}")
                                                                return [str(item3)]
                                                    except (PermissionError, OSError):
                                                        continue
                                        except (PermissionError, OSError):
                                            continue
                            
                            except (PermissionError, OSError) as e:
                                self.log(f"DEBUG - Accès refusé à {drive}: {e}")
                                continue
                    
                    except Exception as e:
                        self.log(f"DEBUG - Erreur recherche lecteurs : {e}")
                    
                    self.log("AVERTISSEMENT - Fichier non trouvé via aucune méthode (mode visionneuse)")
                    return []
                    
                except Exception as e:
                    self.log(f"ERREUR - Impossible d'analyser le processus Visionneuse : {str(e)}")
                    return []
            
            # Sinon (pas de visionneuse), fallback sur l'Explorateur (fichiers sélectionnés)
            self.log("DEBUG - Pas de visionneuse d'images détectée, tentative avec Explorateur...")
            files = self.get_selected_files_from_explorer()
            if files:
                return files
            
            # Fallback final : Directory Opus (si configuré)
            if self.dopusrt_path.get().strip():
                self.log("DEBUG - Explorer vide, tentative via Directory Opus...")
                return self.get_files_from_directory_opus()
            return []
            
        except Exception as e:
            self.log(f"ERREUR - get_file_from_active_window : {str(e)}")
            import traceback
            self.log(f"DEBUG - Traceback : {traceback.format_exc()}")
            # Fallback sur Explorateur puis DOpus en cas d'erreur
            files = self.get_selected_files_from_explorer()
            if files:
                return files
            if self.dopusrt_path.get().strip():
                return self.get_files_from_directory_opus()
            return []
    
    def get_selected_files_from_explorer(self):
        """Récupérer les fichiers/dossiers sélectionnés dans l'Explorateur Windows"""
        if not HAS_WIN32:
            self.log("AVERTISSEMENT - Modules win32 non disponibles")
            return []
        
        com_initialized = False
        try:
            import os
            
            self.log("DEBUG - Initialisation COM...")
            try:
                pythoncom.CoInitialize()
                com_initialized = True
            except Exception as e:
                self.log(f"DEBUG - CoInitialize info : {e}")
            
            self.log("DEBUG - Création de l'objet Shell.Application...")
            shell = win32com.client.Dispatch("Shell.Application")
            
            self.log("DEBUG - Récupération des fenêtres Shell...")
            shell_windows = shell.Windows()
            total_windows = shell_windows.Count
            
            self.log(f"DEBUG - Nombre total de fenêtres Shell : {total_windows}")
            
            if total_windows == 0:
                self.log("AVERTISSEMENT - Aucune fenêtre Explorer ouverte")
                return []
            
            # Parcourir TOUTES les fenêtres et récupérer les fichiers sélectionnés
            all_files = []
            
            for i in range(total_windows):
                try:
                    self.log(f"DEBUG - Examen fenêtre {i+1}/{total_windows}...")
                    window = shell_windows.Item(i)
                    if window is None:
                        continue
                    
                    # Vérifier que c'est une fenêtre Explorer (pas IE ou autre)
                    try:
                        location = window.LocationURL
                        if not location or not location.startswith('file:'):
                            self.log(f"DEBUG - Fenêtre {i+1} : Pas un Explorer (URL: {location})")
                            continue
                    except:
                        self.log(f"DEBUG - Fenêtre {i+1} : Impossible de lire LocationURL")
                        continue
                    
                    self.log(f"DEBUG - Fenêtre {i+1} : Explorer valide détecté (URL: {location})")
                    
                    # Obtenir les éléments sélectionnés
                    try:
                        document = window.Document
                        selected_items = document.SelectedItems()
                        count = selected_items.Count
                        
                        self.log(f"DEBUG - Fenêtre {i+1} : {count} items sélectionnés")
                        
                        if count > 0:
                            for j in range(count):
                                try:
                                    item = selected_items.Item(j)
                                    path = item.Path
                                    
                                    self.log(f"DEBUG - Fenêtre {i+1}, Item {j+1} : {path}")
                                    
                                    # Accepter fichiers ET dossiers
                                    if os.path.exists(path):
                                        all_files.append(path)
                                        item_type = "dossier" if os.path.isdir(path) else "fichier"
                                        self.log(f"DEBUG - ✓ {item_type.capitalize()} ajouté : {path}")
                                    else:
                                        self.log(f"DEBUG - ✗ Ignoré (n'existe pas) : {path}")
                                
                                except Exception as e:
                                    self.log(f"DEBUG - Erreur item {j+1} : {e}")
                                    continue
                    
                    except Exception as e:
                        self.log(f"DEBUG - Erreur lecture sélection fenêtre {i+1} : {e}")
                        continue
                
                except Exception as e:
                    self.log(f"DEBUG - Erreur accès fenêtre {i+1} : {e}")
                    continue
            
            if len(all_files) > 0:
                self.log(f"INFO - ✓ {len(all_files)} élément(s) récupéré(s) au total")
                for f in all_files:
                    self.log(f"INFO -   → {f}")
            else:
                self.log("AVERTISSEMENT - Aucun élément sélectionné dans les fenêtres Explorer")
            
            return all_files
        
        except ImportError as e:
            self.log(f"ERREUR - pywin32 non disponible : {e}")
            self.log("ERREUR - Installez pywin32 : pip install pywin32")
            return []
        except Exception as e:
            self.log(f"ERREUR - Récupération fichiers Explorateur: {e}")
            import traceback
            self.log(f"TRACEBACK : {traceback.format_exc()}")
            return []
        finally:
            if com_initialized:
                try:
                    pythoncom.CoUninitialize()
                except:
                    pass
    
    def find_file_in_explorer_windows(self, filename):
        """
        Chercher un fichier par nom dans TOUTES les fenêtres Explorer ouvertes
        (parmi les fichiers AFFICHÉS, pas seulement sélectionnés)
        
        Args:
            filename: Nom du fichier à chercher (ex: "image.PNG")
        
        Returns:
            Liste contenant le chemin complet si trouvé, liste vide sinon
        """
        if not HAS_WIN32:
            self.log("AVERTISSEMENT - Modules win32 non disponibles")
            return []
        
        com_initialized = False
        try:
            import os
            
            self.log(f"DEBUG - Recherche de '{filename}' dans les fenêtres Explorer ouvertes...")
            
            # Initialiser COM pour CE thread
            try:
                pythoncom.CoInitialize()
                com_initialized = True
            except Exception as e:
                self.log(f"DEBUG - CoInitialize info : {e}")
                # COM peut déjà être initialisé, on continue
            
            shell = win32com.client.Dispatch("Shell.Application")
            shell_windows = shell.Windows()
            total_windows = shell_windows.Count
            
            explorer_count = 0
            
            if total_windows == 0:
                self.log("DEBUG - Aucune fenêtre Shell ouverte")
                return []
            
            # Parcourir toutes les fenêtres Explorer
            for i in range(total_windows):
                try:
                    window = shell_windows.Item(i)
                    if window is None:
                        continue
                    
                    # Vérifier que c'est bien un Explorer
                    # IMPORTANT: Accepter file: ET search-ms: (résultats de recherche)
                    # ET les URL vides (certaines vues spéciales Windows 11)
                    try:
                        location = window.LocationURL
                        location_name = getattr(window, 'LocationName', '')
                        
                        # Vérifier si c'est un Explorer valide via Document.Folder
                        try:
                            pass
                            # Si on peut accéder au Folder, c'est un Explorer valide
                        except:
                            self.log(f"DEBUG - Fenêtre Shell {i+1} ignorée (pas de Document.Folder, URL={location})")
                            continue
                    except:
                        continue
                    
                    explorer_count += 1
                    
                    # Afficher le chemin du dossier pour debug
                    try:
                        from urllib.parse import unquote, urlparse
                        if location and location.startswith('file:'):
                            folder_path = unquote(urlparse(location).path)
                            if folder_path.startswith('/') and len(folder_path) > 2 and folder_path[2] == ':':
                                folder_path = folder_path[1:]
                            self.log(f"DEBUG - Fenêtre Explorer {explorer_count} : {folder_path}")
                        elif location and location.startswith('search-ms:'):
                            self.log(f"DEBUG - Fenêtre Explorer {explorer_count} : [Recherche] {location_name or location[:80]}")
                        else:
                            self.log(f"DEBUG - Fenêtre Explorer {explorer_count} : {location_name or location or '(vue spéciale)'}")
                    except:
                        self.log(f"DEBUG - Fenêtre Explorer {explorer_count} : URL={location}")
                    
                    # Préparer les variantes du nom pour comparaison
                    filename_lower = filename.lower()
                    filename_no_ext = os.path.splitext(filename)[0].lower()
                    
                    # Obtenir le dossier et TOUS ses items affichés
                    try:
                        document = window.Document
                        folder = document.Folder
                        items = folder.Items()
                        item_count = items.Count
                        
                        self.log(f"DEBUG - Fenêtre {explorer_count} : {item_count} élément(s) affiché(s)")
                        
                        # Log des 3 premiers items pour debug (voir format Name vs Path)
                        debug_samples = min(3, item_count)
                        for s in range(debug_samples):
                            try:
                                sample = items.Item(s)
                                self.log(f"DEBUG -   Exemple[{s}]: Name='{sample.Name}' | basename(Path)='{os.path.basename(sample.Path)}'")
                            except:
                                pass
                        
                        # Parcourir TOUS les fichiers affichés
                        for j in range(item_count):
                            try:
                                item = items.Item(j)
                                
                                # CRITIQUE: Utiliser le chemin COMPLET pour extraire le vrai nom
                                # item.Name peut masquer l'extension si Windows est configuré ainsi
                                # ("Masquer les extensions des fichiers dont le type est connu")
                                item_path = item.Path
                                real_name = os.path.basename(item_path)
                                real_name_lower = real_name.lower()
                                
                                # Comparaison 1: Nom complet avec extension via Path (prioritaire)
                                if real_name_lower == filename_lower:
                                    if os.path.exists(item_path):
                                        self.log(f"DEBUG - ✓ FICHIER TROUVÉ dans Explorer (match via Path) : {item_path}")
                                        return [item_path]
                                    else:
                                        self.log(f"DEBUG - Match trouvé mais fichier n'existe pas : {item_path}")
                                
                                # Comparaison 2: item.Name directement (au cas où)
                                item_name_lower = item.Name.lower()
                                if item_name_lower == filename_lower:
                                    if os.path.exists(item_path):
                                        self.log(f"DEBUG - ✓ FICHIER TROUVÉ dans Explorer (match via Name) : {item_path}")
                                        return [item_path]
                                
                                # Comparaison 3: Sans extension (quand Name masque l'ext)
                                # Ex: Name="photo" et filename="photo.PNG" → match sur "photo"
                                if item_name_lower == filename_no_ext:
                                    # Vérifier que le vrai fichier a bien la bonne extension
                                    if real_name_lower.startswith(filename_no_ext):
                                        if os.path.exists(item_path):
                                            self.log(f"DEBUG - ✓ FICHIER TROUVÉ dans Explorer (match sans ext) : {item_path}")
                                            return [item_path]
                            
                            except Exception:
                                continue
                    
                    except Exception as e:
                        self.log(f"DEBUG - Erreur lecture contenu fenêtre {explorer_count} : {e}")
                        continue
                
                except Exception:
                    continue
            
            self.log(f"DEBUG - {explorer_count} fenêtre(s) Explorer examinée(s), fichier '{filename}' non trouvé")
            return []
        
        except Exception as e:
            self.log(f"ERREUR - find_file_in_explorer_windows : {str(e)}")
            import traceback
            self.log(f"DEBUG - Traceback : {traceback.format_exc()}")
            return []
        
        finally:
            # Toujours nettoyer COM
            if com_initialized:
                try:
                    pythoncom.CoUninitialize()
                except:
                    pass
    
    def get_files_from_any_explorer(self):
        """Récupérer les fichiers de n'importe quelle fenêtre Explorer ouverte"""
        try:
            from win32com.shell import shell
            import os
            
            self.log("DEBUG - Recherche dans toutes les fenêtres Explorer...")
            shell_windows = shell.Windows()
            
            all_files = []
            for i, window in enumerate(shell_windows):
                try:
                    selected_items = window.Document.SelectedItems()
                    if selected_items.Count > 0:
                        self.log(f"DEBUG - Fenêtre {i} a {selected_items.Count} items sélectionnés")
                        for j in range(selected_items.Count):
                            item = selected_items.Item(j)
                            path = item.Path
                            if os.path.isfile(path):
                                all_files.append(path)
                except:
                    continue
            
            if all_files:
                self.log(f"INFO - {len(all_files)} fichier(s) trouvé(s) dans les fenêtres Explorer")
            return all_files
        except Exception as e:
            self.log(f"ERREUR - get_files_from_any_explorer : {e}")
            return []
    
    
    def log(self, message):
        """Ajouter une entrée au log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry)
    
    def browse_dopusrt(self):
        """Sélectionner le fichier dopusrt.exe"""
        filename = filedialog.askopenfilename(
            title="Sélectionner dopusrt.exe",
            filetypes=[("dopusrt.exe", "dopusrt.exe"), ("Executable", "*.exe"), ("All", "*.*")],
            initialdir="C:\\Program Files\\GPSoftware\\Directory Opus"
        )
        if filename:
            self.dopusrt_path.set(filename)
            self.save_config()
            self.log(f"INFO - Chemin dopusrt.exe configuré : {filename}")
            messagebox.showinfo(
                "Directory Opus configuré",
                f"Chemin dopusrt.exe enregistré :\n{filename}\n\n"
                f"Les raccourcis Alt+1-12 fonctionneront désormais avec Directory Opus."
            )
    
    def clear_dopusrt(self):
        """Effacer le chemin dopusrt.exe"""
        self.dopusrt_path.set("")
        self.save_config()
        self.log("INFO - Chemin dopusrt.exe effacé")
    
    def get_files_from_directory_opus(self):
        """Récupérer les fichiers sélectionnés dans Directory Opus via dopusrt.exe + clipboard"""
        dopusrt = self.dopusrt_path.get().strip()
        
        if not dopusrt:
            self.log("DEBUG - dopusrt.exe non configuré")
            return []
        
        if not os.path.exists(dopusrt):
            self.log(f"ERREUR - dopusrt.exe introuvable : {dopusrt}")
            return []
        
        try:
            self.log(f"DEBUG - Tentative DOpus via {dopusrt}")
            
            # Vider le presse-papiers via win32clipboard (fiable sous Windows)
            try:
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                win32clipboard.CloseClipboard()
            except Exception as e:
                self.log(f"DEBUG - EmptyClipboard : {e}")
            
            # Demander à DOpus de copier les CHEMINS COMPLETS dans le clipboard
            # COPYNAMES=Win → chemins complets Windows des fichiers sélectionnés
            result = subprocess.run(
                [dopusrt, "/acmd", "Clipboard", "COPYNAMES=Win"],
                capture_output=True,
                timeout=3,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            self.log(f"DEBUG - dopusrt.exe code retour : {result.returncode}")
            
            # Attendre que DOpus écrive dans le clipboard
            time.sleep(0.3)
            
            # Lire le presse-papiers via win32clipboard (natif Windows)
            clipboard_content = ""
            try:
                win32clipboard.OpenClipboard()
                try:
                    if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                        clipboard_content = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                    elif win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_TEXT):
                        data = win32clipboard.GetClipboardData(win32clipboard.CF_TEXT)
                        if isinstance(data, bytes):
                            clipboard_content = data.decode('utf-8', errors='replace')
                        else:
                            clipboard_content = str(data)
                finally:
                    win32clipboard.CloseClipboard()
            except Exception as e:
                self.log(f"ERREUR - Lecture clipboard win32 : {e}")
            
            self.log(f"DEBUG - Clipboard reçu : {repr(clipboard_content[:300])}")
            
            if not clipboard_content.strip():
                self.log("AVERTISSEMENT - Clipboard vide après dopusrt.exe (vérifiez qu'un fichier est sélectionné dans DOpus)")
                return []
            
            # Parser les chemins (un par ligne)
            files = []
            for line in clipboard_content.splitlines():
                line = line.strip().strip('"').strip("'")
                if line and os.path.exists(line):
                    files.append(line)
                    self.log(f"DEBUG - ✓ DOpus : {line}")
                elif line:
                    self.log(f"DEBUG - Chemin invalide ignoré : {line}")
            
            # GARDE-FOU : refuser si DOpus retourne UN SEUL dossier
            # (signature du bug : aucune sélection → DOpus retourne le dossier courant)
            if len(files) == 1 and os.path.isdir(files[0]):
                self.log(f"⚠️ SÉCURITÉ - Refus : DOpus a retourné 1 seul dossier ({files[0]})")
                self.log("⚠️ Cause probable : aucune sélection dans DOpus au moment du raccourci")
                self.log("⚠️ Pour déplacer un dossier seul, utilisez le drag&drop")
                messagebox.showwarning(
                    "⚠️ Sécurité - Action bloquée",
                    f"DOpus a retourné un dossier seul :\n  📁 {os.path.basename(files[0])}\n\n"
                    f"Cause probable : aucun fichier sélectionné dans DOpus au moment du raccourci.\n\n"
                    f"Pour éviter un déplacement accidentel du dossier entier, "
                    f"l'opération a été bloquée.\n\n"
                    f"➜ Sélectionnez d'abord des fichiers dans DOpus\n"
                    f"➜ Ou utilisez le glisser-déposer pour déplacer un dossier"
                )
                return []
            
            if files:
                self.log(f"INFO - DOpus : {len(files)} fichier(s) récupéré(s)")
            else:
                self.log("AVERTISSEMENT - DOpus : aucun chemin valide dans le clipboard")
            
            return files
        
        except subprocess.TimeoutExpired:
            self.log("ERREUR - DOpus : timeout dopusrt.exe (>3s)")
            return []
        except Exception as e:
            self.log(f"ERREUR - DOpus : {e}")
            return []
    
    def load_history(self):
        """Charger l'historique persistant depuis le disque"""
        if self.history_file.exists():
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
                self.log(f"INFO - Historique chargé : {len(self.history)} opération(s)")
            except Exception as e:
                self.log(f"ERREUR - Chargement historique : {e}")
                self.history = []
    
    def save_history(self):
        """Sauvegarder l'historique sur disque"""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.log(f"ERREUR - Sauvegarde historique : {e}")
    
    def load_config(self):
        """Charger la configuration depuis le fichier JSON"""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.targets = self.normalize_targets(data.get("targets", {}))
                    
                    # Restaurer la taille/position de la fenêtre
                    if "window" in data:
                        self.geometry(data["window"].get("geometry", "800x600"))
                    
                    # Restaurer l'option auto_rename
                    self.auto_rename.set(data.get("auto_rename", True))
                    
                    # Restaurer l'option always_on_top
                    self.always_on_top.set(data.get("always_on_top", False))
                    
                    # Restaurer le chemin dopusrt.exe
                    self.dopusrt_path.set(data.get("dopusrt_path", ""))
            except Exception as e:
                self.log(f"Erreur chargement config: {e}")
    
    def save_config(self):
        """Sauvegarder la configuration dans le fichier JSON"""
        data = {
            "targets": {str(k): v for k, v in self.targets.items()},
            "window": {
                "geometry": self.geometry()
            },
            "auto_rename": self.auto_rename.get(),
            "always_on_top": self.always_on_top.get(),
            "dopusrt_path": self.dopusrt_path.get()
        }
        
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    
    def apply_always_on_top(self):
        """Appliquer ou retirer l'option 'toujours au premier plan'"""
        is_on_top = self.always_on_top.get()
        self.attributes('-topmost', is_on_top)
        self.log(f"INFO - Always on top: {'activé' if is_on_top else 'désactivé'}")
    
    def toggle_always_on_top(self):
        """Basculer l'option 'toujours au premier plan' et sauvegarder"""
        self.apply_always_on_top()
        self.save_config()
        
        # Message de confirmation
        status = "activé" if self.always_on_top.get() else "désactivé"
        messagebox.showinfo(
            "Toujours au premier plan",
            f"Mode 'Toujours au premier plan' {status}.\n\n"
            f"L'application {'reste' if self.always_on_top.get() else 'ne reste plus'} au-dessus des autres fenêtres."
        )
    
    def on_closing(self):
        """Gérer la fermeture de l'application"""
        # Désenregistrer les hotkeys keyboard
        if hasattr(self, 'keyboard_hooks') and self.keyboard_hooks:
            try:
                import keyboard as kb
                kb.unhook_all()
                self.log("INFO - Raccourcis keyboard désenregistrés")
            except Exception as e:
                self.log(f"ERREUR - Désenregistrement keyboard: {e}")
        
        self.save_config()
        self.destroy()


def main():
    """Point d'entrée de l'application"""
    app = FileOrganizerApp()
    app.report_callback_exception = lambda exc, val, tb: paths.report_error(exc, val, tb, show=True)
    app.mainloop()
