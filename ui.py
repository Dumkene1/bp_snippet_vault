# ui.py
from __future__ import annotations


import sys 

from pathlib import Path
from typing import List, Optional

from PySide6 import QtWidgets, QtCore, QtGui

from models import Snippet
from storage import SnippetStorage
from summary import analyze_blueprint_text, format_summary_text
from visualizer import (
    VisualGraph,
    parse_blueprint_graph,
    format_flow_text,
)


def resource_path(relative: str) -> str:
    """
    Get absolute path to resource, works for dev and PyInstaller.
    """
    base_path = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return str(Path(base_path, relative))




class GraphView(QtWidgets.QGraphicsView):
    """
    Simple graph view: draws nodes as boxes and edges as lines.
    Layout is a basic grid so we don't depend on external libs.
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = QtWidgets.QGraphicsScene(self)
        self.setScene(self._scene)

        self.setRenderHint(QtGui.QPainter.Antialiasing)
        self.setRenderHint(QtGui.QPainter.TextAntialiasing)
        self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)

    def display_graph(self, graph: VisualGraph) -> None:
        self._scene.clear()

        if not graph.nodes:
            self._scene.addText("No nodes to display.")
            return

        # Simple grid layout
        node_positions: dict[str, QtCore.QPointF] = {}
        cols = max(1, int(len(graph.nodes) ** 0.5))

        box_width = 150
        box_height = 60
        h_spacing = 40
        v_spacing = 40

        pen = QtGui.QPen(QtGui.QColor("#cccccc"))
        pen.setWidth(2)
        brush = QtGui.QBrush(QtGui.QColor("#222222"))

        for idx, node in enumerate(graph.nodes):
            row = idx // cols
            col = idx % cols

            x = col * (box_width + h_spacing)
            y = row * (box_height + v_spacing)

            rect_item = self._scene.addRect(
                0, 0, box_width, box_height, pen, brush
            )
            rect_item.setPos(x, y)

            text_item = self._scene.addText(node.label)
            text_item.setDefaultTextColor(QtGui.QColor("#ffffff"))
            text_item.setPos(x + 8, y + 8)

            center = QtCore.QPointF(
                x + box_width / 2.0,
                y + box_height / 2.0,
            )
            node_positions[node.id] = center

        edge_pen = QtGui.QPen(QtGui.QColor("#8888ff"))
        edge_pen.setWidth(2)

        for edge in graph.edges:
            if edge.src not in node_positions or edge.dst not in node_positions:
                continue
            p1 = node_positions[edge.src]
            p2 = node_positions[edge.dst]
            self._scene.addLine(
                p1.x(), p1.y(), p2.x(), p2.y(), edge_pen
            )

        # Fit in view initially
        self.fitInView(self._scene.itemsBoundingRect(), QtCore.Qt.KeepAspectRatio)


class SnippetVaultWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()


        self.setWindowIcon(QtGui.QIcon(resource_path("bp_snippet_vault.ico")))


        self.storage: Optional[SnippetStorage] = None
        self.snippets: List[Snippet] = []
        self.current_snippet: Optional[Snippet] = None

        self.setWindowTitle("BP Snippet Vault")
        self.resize(1200, 700)

        # Make splitters visually obvious
        self.setStyleSheet("""
            QSplitter::handle {
                background-color: #444;
                border: 1px solid #222;
                margin: 0px;
            }
            QSplitter::handle:horizontal {
                width: 8px;
            }
            QSplitter::handle:vertical {
                height: 8px;
            }
        """)

        self._build_ui()
        self._update_library_label()

    # ---------- UI setup ----------

    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)

        main_layout = QtWidgets.QVBoxLayout(central)

        # Horizontal splitter: left (list) / right (details)
        main_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        main_splitter.setHandleWidth(8)
        main_layout.addWidget(main_splitter)

        # -------- LEFT SIDE: library controls + list --------
        left_widget = QtWidgets.QWidget()
        left_layout = QtWidgets.QVBoxLayout(left_widget)
        main_splitter.addWidget(left_widget)

        # Library folder label + open folder button
        lib_layout = QtWidgets.QHBoxLayout()
        left_layout.addLayout(lib_layout)

        self.library_label = QtWidgets.QLabel()
        self.library_label.setTextInteractionFlags(
            QtCore.Qt.TextSelectableByMouse
        )
        self.library_label.setMinimumHeight(22)
        lib_layout.addWidget(self.library_label, 1)

        self.btn_open_library = QtWidgets.QPushButton("Open Folder...")
        lib_layout.addWidget(self.btn_open_library)
        self.btn_open_library.clicked.connect(self.open_library_folder)

        # Buttons: save, copy, delete
        button_bar = QtWidgets.QHBoxLayout()
        left_layout.addLayout(button_bar)

        self.btn_save_from_clipboard = QtWidgets.QPushButton(
            "Save from Clipboard"
        )
        self.btn_copy_to_clipboard = QtWidgets.QPushButton(
            "Copy to Clipboard"
        )
        self.btn_delete = QtWidgets.QPushButton("Delete Selected")

        button_bar.addWidget(self.btn_save_from_clipboard)
        button_bar.addWidget(self.btn_copy_to_clipboard)
        button_bar.addWidget(self.btn_delete)

        self.btn_save_from_clipboard.clicked.connect(self.save_from_clipboard)
        self.btn_copy_to_clipboard.clicked.connect(
            self.copy_current_to_clipboard
        )
        self.btn_delete.clicked.connect(self.delete_selected_snippet)

        # Search bar
        self.search_box = QtWidgets.QLineEdit()
        self.search_box.setPlaceholderText("Search by name or tag...")
        left_layout.addWidget(self.search_box)
        self.search_box.textChanged.connect(self._populate_list)

        # List widget
        self.list_widget = QtWidgets.QListWidget()
        left_layout.addWidget(self.list_widget, 1)
        self.list_widget.currentItemChanged.connect(
            self.on_list_selection_changed
        )

        left_widget.setMinimumWidth(240)

        # -------- RIGHT SIDE: details + preview (split vertically) --------
        right_widget = QtWidgets.QWidget()
        right_layout = QtWidgets.QVBoxLayout(right_widget)
        main_splitter.addWidget(right_widget)

        right_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        right_splitter.setHandleWidth(8)
        right_layout.addWidget(right_splitter)

        # TOP AREA: split horizontally into left (meta+notes) & right (visual tabs)
        top_widget = QtWidgets.QWidget()
        top_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        top_splitter.setHandleWidth(8)
        top_layout = QtWidgets.QVBoxLayout(top_widget)
        top_layout.addWidget(top_splitter)
        right_splitter.addWidget(top_widget)

        # LEFT TOP: metadata + notes
        meta_widget = QtWidgets.QWidget()
        meta_layout = QtWidgets.QVBoxLayout(meta_widget)
        top_splitter.addWidget(meta_widget)

        form = QtWidgets.QFormLayout()
        meta_layout.addLayout(form)

        self.name_edit = QtWidgets.QLineEdit()
        self.category_edit = QtWidgets.QLineEdit()
        self.tags_edit = QtWidgets.QLineEdit()
        self.engine_version_edit = QtWidgets.QLineEdit()

        form.addRow("Name:", self.name_edit)
        form.addRow("Category:", self.category_edit)
        form.addRow("Tags (comma-separated):", self.tags_edit)
        form.addRow("Engine version:", self.engine_version_edit)

        meta_layout.addWidget(QtWidgets.QLabel("Notes:"))
        self.notes_edit = QtWidgets.QPlainTextEdit()
        meta_layout.addWidget(self.notes_edit, 1)

        # RIGHT TOP: visualization tabs (Summary, Flow, Graph, Screenshot)
        right_top_widget = QtWidgets.QWidget()
        right_top_layout = QtWidgets.QVBoxLayout(right_top_widget)
        top_splitter.addWidget(right_top_widget)

        self.visual_tabs = QtWidgets.QTabWidget()
        right_top_layout.addWidget(self.visual_tabs, 1)

        # --- Summary Tab ---
        summary_tab = QtWidgets.QWidget()
        summary_layout = QtWidgets.QVBoxLayout(summary_tab)
        self.summary_view = QtWidgets.QPlainTextEdit()
        self.summary_view.setReadOnly(True)
        summary_layout.addWidget(self.summary_view, 1)
        self.visual_tabs.addTab(summary_tab, "Summary")

        # --- Flow Tab ---
        flow_tab = QtWidgets.QWidget()
        flow_layout = QtWidgets.QVBoxLayout(flow_tab)
        self.flow_view = QtWidgets.QPlainTextEdit()
        self.flow_view.setReadOnly(True)
        flow_layout.addWidget(self.flow_view, 1)
        self.visual_tabs.addTab(flow_tab, "Flow")

        # --- Graph Tab ---
        graph_tab = QtWidgets.QWidget()
        graph_layout = QtWidgets.QVBoxLayout(graph_tab)
        self.graph_view = GraphView()
        graph_layout.addWidget(self.graph_view, 1)
        self.visual_tabs.addTab(graph_tab, "Graph")

        # --- Screenshot Tab ---
        screenshot_tab = QtWidgets.QWidget()
        screenshot_layout = QtWidgets.QVBoxLayout(screenshot_tab)

        self.screenshot_label = QtWidgets.QLabel("No screenshot")
        self.screenshot_label.setAlignment(QtCore.Qt.AlignCenter)
        self.screenshot_label.setMinimumHeight(180)
        self.screenshot_label.setFrameShape(QtWidgets.QFrame.StyledPanel)
        screenshot_layout.addWidget(self.screenshot_label, 1)

        self.btn_attach_screenshot = QtWidgets.QPushButton(
            "Attach Screenshot..."
        )
        screenshot_layout.addWidget(self.btn_attach_screenshot)
        self.btn_attach_screenshot.clicked.connect(
            self.attach_screenshot_to_current
        )

        self.visual_tabs.addTab(screenshot_tab, "Screenshot")

        # Save metadata changes button below tabs
        self.btn_save_changes = QtWidgets.QPushButton("Save Metadata Changes")
        right_top_layout.addWidget(self.btn_save_changes)
        self.btn_save_changes.clicked.connect(self.save_current_metadata)

        # BOTTOM AREA: raw text
        bottom_widget = QtWidgets.QWidget()
        bottom_layout = QtWidgets.QVBoxLayout(bottom_widget)
        right_splitter.addWidget(bottom_widget)

        bottom_layout.addWidget(
            QtWidgets.QLabel("Raw Blueprint Text (read-only):")
        )
        self.raw_text_view = QtWidgets.QPlainTextEdit()
        self.raw_text_view.setReadOnly(True)
        bottom_layout.addWidget(self.raw_text_view, 1)

        # Status bar
        self.status_bar = self.statusBar()

        # Initial sizes
        main_splitter.setSizes([300, 900])        # left / right
        right_splitter.setSizes([420, 260])       # top / bottom
        top_splitter.setSizes([550, 350])         # meta+notes / viz tabs

    # ---------- Library handling ----------

    def _update_library_label(self) -> None:
        if self.storage is None:
            self.library_label.setText("Library: (none)")
        else:
            self.library_label.setText(f"Library: {self.storage.library_root}")

    def open_library_folder(self) -> None:
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Select Snippet Library Folder",
            str(Path.home()),
        )
        if not folder:
            return

        self.storage = SnippetStorage(Path(folder))
        self.snippets = self.storage.load_all()
        self.current_snippet = None
        self._populate_list()
        self._clear_details()
        self._update_library_label()
        self.status_bar.showMessage("Library loaded.", 3000)

    # ---------- List + selection ----------

    def _populate_list(self) -> None:
        self.list_widget.clear()

        if self.storage is None:
            return

        search = self.search_box.text().strip().lower()

        for snippet in self.snippets:
            if search:
                tags_str = ", ".join(snippet.tags).lower()
                if (search not in snippet.name.lower()
                        and search not in tags_str):
                    continue

            item = QtWidgets.QListWidgetItem(snippet.name)
            item.setData(QtCore.Qt.UserRole, snippet.id)
            self.list_widget.addItem(item)

    def on_list_selection_changed(
        self,
        current: Optional[QtWidgets.QListWidgetItem],
        previous: Optional[QtWidgets.QListWidgetItem],
    ) -> None:
        if self.storage is None:
            return

        if not current:
            self.current_snippet = None
            self._clear_details()
            return

        snippet_id = current.data(QtCore.Qt.UserRole)
        snippet = next((s for s in self.snippets if s.id == snippet_id), None)
        self.current_snippet = snippet
        self._load_details(snippet)

    # ---------- Details view ----------

    def _clear_details(self) -> None:
        self.name_edit.clear()
        self.category_edit.clear()
        self.tags_edit.clear()
        self.engine_version_edit.clear()
        self.notes_edit.clear()
        self.raw_text_view.clear()
        self.summary_view.clear()
        self.flow_view.clear()
        self.graph_view.display_graph(VisualGraph(nodes=[], edges=[]))
        self.screenshot_label.setText("No screenshot")
        self.screenshot_label.setPixmap(QtGui.QPixmap())

    def _load_details(self, snippet: Optional[Snippet]) -> None:
        if self.storage is None or snippet is None:
            self._clear_details()
            return

        self.name_edit.setText(snippet.name)
        self.category_edit.setText(snippet.category)
        self.tags_edit.setText(", ".join(snippet.tags))
        self.engine_version_edit.setText(snippet.engine_version or "")
        self.notes_edit.setPlainText(snippet.notes)

        raw_text = self.storage.read_snippet_text(snippet)
        self.raw_text_view.setPlainText(raw_text)

        # Summary tab
        if raw_text:
            summary = analyze_blueprint_text(raw_text)
            summary_str = format_summary_text(summary)
        else:
            summary_str = ""
        self.summary_view.setPlainText(summary_str)

        # Flow tab
        if raw_text:
            graph = parse_blueprint_graph(raw_text)
            flow_str = format_flow_text(graph)
            self.flow_view.setPlainText(flow_str)
            self.graph_view.display_graph(graph)
        else:
            self.flow_view.clear()
            self.graph_view.display_graph(VisualGraph(nodes=[], edges=[]))

        # Screenshot tab
        shot_path = self.storage.screenshot_path_for(snippet)
        if shot_path and shot_path.exists():
            pix = QtGui.QPixmap(str(shot_path))
            if not pix.isNull():
                scaled = pix.scaled(
                    self.screenshot_label.width(),
                    self.screenshot_label.height(),
                    QtCore.Qt.KeepAspectRatio,
                    QtCore.Qt.SmoothTransformation,
                )
                self.screenshot_label.setPixmap(scaled)
                self.screenshot_label.setText("")
            else:
                self.screenshot_label.setText("Failed to load screenshot")
        else:
            self.screenshot_label.setText("No screenshot")
            self.screenshot_label.setPixmap(QtGui.QPixmap())

    # ---------- Actions ----------

    def save_current_metadata(self) -> None:
        if self.storage is None or self.current_snippet is None:
            return

        self.current_snippet.name = (
            self.name_edit.text().strip() or self.current_snippet.id
        )
        self.current_snippet.category = (
            self.category_edit.text().strip() or "General"
        )

        tags_text = self.tags_edit.text().strip()
        if tags_text:
            self.current_snippet.tags = [
                t.strip() for t in tags_text.split(",") if t.strip()
            ]
        else:
            self.current_snippet.tags = []

        self.current_snippet.engine_version = (
            self.engine_version_edit.text().strip() or None
        )
        self.current_snippet.notes = self.notes_edit.toPlainText()

        self.storage.update_snippet_metadata(self.current_snippet)

        self._populate_list()
        self.status_bar.showMessage("Snippet metadata updated.", 2000)

    def save_from_clipboard(self) -> None:
        if self.storage is None:
            self.status_bar.showMessage(
                "No library folder selected.", 3000
            )
            return

        clipboard = QtGui.QGuiApplication.clipboard()
        text = clipboard.text()

        if not text:
            self.status_bar.showMessage(
                "Clipboard is empty or has no text.", 3000
            )
            return

        if "Begin Object" not in text and "K2Node_" not in text:
            res = QtWidgets.QMessageBox.question(
                self,
                "Clipboard may not be a Blueprint snippet",
                "Clipboard text doesn't look like a Blueprint snippet.\n"
                "Save it anyway?",
            )
            if res != QtWidgets.QMessageBox.Yes:
                return

        name, ok = QtWidgets.QInputDialog.getText(
            self,
            "Snippet Name",
            "Name:",
            text="New Snippet",
        )
        if not ok:
            return

        category, ok = QtWidgets.QInputDialog.getText(
            self,
            "Category",
            "Category:",
            text="General",
        )
        if not ok:
            return

        tags_text, ok = QtWidgets.QInputDialog.getText(
            self,
            "Tags",
            "Tags (comma-separated):",
            text="",
        )
        if not ok:
            return

        tags = [t.strip() for t in tags_text.split(",") if t.strip()]

        snippet = self.storage.save_snippet_from_clipboard(
            clipboard_text=text,
            name=name or "New Snippet",
            category=category or "General",
            tags=tags,
        )

        self.snippets.append(snippet)
        self._populate_list()
        self.status_bar.showMessage("Snippet saved from clipboard.", 3000)

    def copy_current_to_clipboard(self) -> None:
        if self.storage is None:
            self.status_bar.showMessage(
                "No library folder selected.", 3000
            )
            return
        if self.current_snippet is None:
            self.status_bar.showMessage(
                "No snippet selected.", 3000
            )
            return

        raw_text = self.storage.read_snippet_text(self.current_snippet)
        if not raw_text:
            self.status_bar.showMessage(
                "Snippet text file missing or empty.", 3000
            )
            return

        clipboard = QtGui.QGuiApplication.clipboard()
        clipboard.setText(raw_text)
        self.status_bar.showMessage(
            "Snippet copied to clipboard. Paste in Blueprint with Ctrl+V.",
            4000,
        )

    def delete_selected_snippet(self) -> None:
        if self.storage is None:
            self.status_bar.showMessage(
                "No library folder selected.", 3000
            )
            return

        current_item = self.list_widget.currentItem()
        if not current_item:
            self.status_bar.showMessage(
                "No snippet selected to delete.", 3000
            )
            return

        snippet_id = current_item.data(QtCore.Qt.UserRole)
        snippet = next((s for s in self.snippets if s.id == snippet_id), None)
        if snippet is None:
            self.status_bar.showMessage(
                "Selected snippet not found.", 3000
            )
            return

        res = QtWidgets.QMessageBox.question(
            self,
            "Delete Snippet",
            f"Are you sure you want to delete '{snippet.name}'?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if res != QtWidgets.QMessageBox.Yes:
            return

        self.storage.delete_snippet(snippet)
        self.snippets = [s for s in self.snippets if s.id != snippet.id]
        self._populate_list()
        self._clear_details()
        self.status_bar.showMessage("Snippet deleted.", 3000)

    def attach_screenshot_to_current(self) -> None:
        if self.storage is None:
            self.status_bar.showMessage(
                "No library folder selected.", 3000
            )
            return
        if self.current_snippet is None:
            self.status_bar.showMessage(
                "No snippet selected.", 3000
            )
            return

        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Select Screenshot",
            str(self.storage.library_root),
            "Images (*.png *.jpg *.jpeg *.bmp *.gif);;All Files (*)",
        )
        if not file_path:
            return

        updated = self.storage.attach_screenshot(
            self.current_snippet, Path(file_path)
        )

        for i, s in enumerate(self.snippets):
            if s.id == updated.id:
                self.snippets[i] = updated
                break

        self.current_snippet = updated
        self._load_details(updated)
        self.status_bar.showMessage("Screenshot attached.", 3000)
