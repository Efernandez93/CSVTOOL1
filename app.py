"""
CSV Report Dashboard - PyQt6 Desktop Application
"""

import sys
import os
import subprocess
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QListWidget, QListWidgetItem, QPushButton, QLabel,
    QGroupBox, QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox,
    QHeaderView, QMenuBar, QMenu, QLineEdit, QComboBox
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QColor, QIcon
import csv

from database import Database
from utils import validate_csv, clean_data, save_csv_file


class CSVDashboardApp(QMainWindow):
    """Main application window for CSV Report Dashboard"""

    def __init__(self):
        super().__init__()
        self.db = Database()
        self.current_upload_id = None
        self.current_filter = 'all'  # 'all', 'with_frl', 'without_frl', 'new_items', 'new_frl', 'removed_items'
        self.upload_folder = 'uploads'
        self.current_dataframe = None  # Store current displayed data for CSV export
        self.search_text = ''  # Current search text
        self.search_field = 'All Fields'  # Current search field
        self.is_master_list_view = True  # Default to Master List view
        self.setup_ui()
        self.load_uploads()

    def setup_ui(self):
        """Setup the main UI"""
        self.setWindowTitle("CSV Report Dashboard")
        self.setGeometry(100, 100, 1400, 800)

        # Apply theme - muted white and grey
        self.apply_theme()

        # Create menu bar
        self.create_menu_bar()

        # Create central widget with splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Left panel
        left_panel = self.create_left_panel()

        # Right panel
        right_panel = self.create_right_panel()

        # Add to splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        main_layout.addWidget(splitter)

    def apply_theme(self):
        """Apply muted white and grey theme"""
        # Set stylesheet for the entire application
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QWidget {
                background-color: #f5f5f5;
                color: #333333;
            }
            QPushButton {
                background-color: #e8e8e8;
                color: #333333;
                border: 1px solid #d0d0d0;
                border-radius: 4px;
                padding: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d8d8d8;
            }
            QPushButton:pressed {
                background-color: #c8c8c8;
            }
            QTableWidget {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #d0d0d0;
            }
            QTableWidget::item {
                padding: 5px;
                border-bottom: 1px solid #e8e8e8;
                background-color: #ffffff;
                color: #333333;
            }
            QTableWidget::item:alternate {
                background-color: #ffffff;
                color: #333333;
            }
            QTableWidget::item:selected {
                background-color: #d0d0d0;
                color: #333333;
            }
            QHeaderView::section {
                background-color: #e0e0e0;
                color: #333333;
                padding: 5px;
                border: none;
                border-right: 1px solid #c0c0c0;
            }
            QListWidget {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #d0d0d0;
            }
            QGroupBox {
                color: #333333;
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QLabel {
                color: #333333;
            }
            QMenuBar {
                background-color: #e8e8e8;
                color: #333333;
                border-bottom: 1px solid #d0d0d0;
            }
            QMenuBar::item:selected {
                background-color: #d4e6f1;
            }
            QMenu {
                background-color: #e8e8e8;
                color: #333333;
                border: 1px solid #d0d0d0;
            }
            QMenu::item:selected {
                background-color: #d4e6f1;
            }
        """)

    def create_menu_bar(self):
        """Create menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")

        upload_action = file_menu.addAction("Upload CSV")
        upload_action.triggered.connect(self.on_upload_clicked)

        file_menu.addSeparator()

        rebuild_master_action = file_menu.addAction("Rebuild Master List")
        rebuild_master_action.triggered.connect(self.on_rebuild_master_list)

        file_menu.addSeparator()

        exit_action = file_menu.addAction("Exit")
        exit_action.triggered.connect(self.close)

        # Help menu
        help_menu = menubar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self.show_about)

    def create_left_panel(self):
        """Create left panel with upload button and upload list"""
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Upload button
        upload_btn = QPushButton("Upload CSV")
        upload_btn.setMinimumHeight(40)
        upload_btn.clicked.connect(self.on_upload_clicked)
        left_layout.addWidget(upload_btn)

        # Upload history list
        list_label = QLabel("Upload History")
        list_label_font = list_label.font()
        list_label_font.setBold(True)
        list_label.setFont(list_label_font)
        left_layout.addWidget(list_label)

        self.upload_list = QListWidget()
        self.upload_list.itemClicked.connect(self.on_upload_selected)
        left_layout.addWidget(self.upload_list)

        # Button row for Open Folder and Delete
        button_row = QHBoxLayout()
        
        # Open Folder button
        open_folder_btn = QPushButton("Open Folder")
        open_folder_btn.setMinimumHeight(30)
        open_folder_btn.clicked.connect(self.on_open_folder_clicked)
        button_row.addWidget(open_folder_btn)
        
        # Delete Upload button
        delete_upload_btn = QPushButton("Delete")
        delete_upload_btn.setMinimumHeight(30)
        delete_upload_btn.clicked.connect(self.on_delete_upload_clicked)
        button_row.addWidget(delete_upload_btn)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.setMinimumHeight(30)
        refresh_btn.clicked.connect(self.on_refresh_clicked)
        button_row.addWidget(refresh_btn)
        
        left_layout.addLayout(button_row)

        return left_widget

    def create_right_panel(self):
        """Create right panel with metrics and data table"""
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # Info label
        self.info_label = QLabel("Select an upload to view")
        right_layout.addWidget(self.info_label)

        # Metrics panel
        self.metrics_panel = self.create_metrics_panel()
        right_layout.addWidget(self.metrics_panel)

        # Clear filter button, row count, and download button
        toolbar_layout = QHBoxLayout()
        self.clear_filter_btn = QPushButton("Clear Filter")
        self.clear_filter_btn.clicked.connect(self.on_clear_filter)
        self.clear_filter_btn.setVisible(False)
        toolbar_layout.addWidget(self.clear_filter_btn)

        self.row_count_label = QLabel("")
        toolbar_layout.addWidget(self.row_count_label)
        toolbar_layout.addStretch()

        # Download CSV button
        self.download_csv_btn = QPushButton("Download as CSV")
        self.download_csv_btn.clicked.connect(self.on_download_csv)
        toolbar_layout.addWidget(self.download_csv_btn)

        right_layout.addLayout(toolbar_layout)

        # Search bar row
        search_layout = QHBoxLayout()
        
        search_label = QLabel("Search:")
        search_layout.addWidget(search_label)
        
        # Field selector dropdown
        self.search_field_combo = QComboBox()
        self.search_field_combo.addItems([
            'All Fields', 'HB', 'MBL', 'CONTAINER', 'CNEE', 'CARRIER', 'VESSEL', 'FILE_NO', 'DEST'
        ])
        self.search_field_combo.setMinimumWidth(100)
        self.search_field_combo.currentTextChanged.connect(self.on_search_field_changed)
        search_layout.addWidget(self.search_field_combo)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter search term...")
        self.search_input.textChanged.connect(self.on_search_text_changed)
        self.search_input.setMinimumWidth(200)
        search_layout.addWidget(self.search_input)
        
        # Clear search button
        clear_search_btn = QPushButton("Clear")
        clear_search_btn.clicked.connect(self.on_clear_search)
        search_layout.addWidget(clear_search_btn)
        
        search_layout.addStretch()
        right_layout.addLayout(search_layout)

        # Data table
        self.data_table = QTableWidget()
        self.data_table.setColumnCount(17)  # All columns from CSV
        self.data_table.setHorizontalHeaderLabels([
            'CONTAINER', 'SEAL #', 'CARRIER', 'MBL', 'MI', 'VESSEL', 'HB',
            'OUTER QUANTITY', 'PCS', 'WT_LBS', 'CNEE', 'FRL', 'FILE_NO',
            'DEST', 'VOLUME', 'VBOND#', 'TDF'
        ])
        self.data_table.setSelectionBehavior(self.data_table.SelectionBehavior.SelectRows)
        self.data_table.setSelectionMode(self.data_table.SelectionMode.SingleSelection)
        self.data_table.setAlternatingRowColors(False)

        # Make table sortable
        header = self.data_table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setStretchLastSection(False)

        right_layout.addWidget(self.data_table)

        return right_widget

    def create_metrics_panel(self):
        """Create metrics panel with metric cards"""
        metrics_group = QGroupBox("")
        metrics_layout = QHBoxLayout(metrics_group)
        metrics_layout.setSpacing(10)

        # Total rows (clickable - shows all data)
        self.total_rows_btn = QPushButton("Total Rows\n0")
        self.total_rows_btn.clicked.connect(lambda: self.on_filter_clicked('all'))
        self.style_metric_button(self.total_rows_btn)
        metrics_layout.addWidget(self.total_rows_btn)

        # Items WITH FRL
        self.with_frl_btn = QPushButton("Items WITH FRL\n0")
        self.with_frl_btn.clicked.connect(lambda: self.on_filter_clicked('with_frl'))
        self.style_metric_button(self.with_frl_btn)
        metrics_layout.addWidget(self.with_frl_btn)

        # Items WITHOUT FRL
        self.without_frl_btn = QPushButton("Items WITHOUT FRL\n0")
        self.without_frl_btn.clicked.connect(lambda: self.on_filter_clicked('without_frl'))
        self.style_metric_button(self.without_frl_btn)
        metrics_layout.addWidget(self.without_frl_btn)

        # NEW Items
        self.new_items_btn = QPushButton("NEW Items\n0")
        self.new_items_btn.clicked.connect(lambda: self.on_filter_clicked('new_items'))
        self.style_metric_button(self.new_items_btn)
        self.new_items_btn.setEnabled(False)
        metrics_layout.addWidget(self.new_items_btn)

        # Removed Items
        self.removed_items_btn = QPushButton("Removed Items\n0")
        self.removed_items_btn.clicked.connect(lambda: self.on_filter_clicked('removed_items'))
        self.style_metric_button(self.removed_items_btn)
        self.removed_items_btn.setEnabled(False)
        metrics_layout.addWidget(self.removed_items_btn)

        # Newly FRL'd
        self.new_frl_btn = QPushButton("Newly FRL'd\n0")
        self.new_frl_btn.clicked.connect(lambda: self.on_filter_clicked('new_frl'))
        self.style_metric_button(self.new_frl_btn)
        self.new_frl_btn.setEnabled(False)
        metrics_layout.addWidget(self.new_frl_btn)

        # Removed History
        self.removed_history_btn = QPushButton("Removed\n0")
        self.removed_history_btn.clicked.connect(lambda: self.on_filter_clicked('removed_history'))
        self.style_metric_button(self.removed_history_btn)
        metrics_layout.addWidget(self.removed_history_btn)

        return metrics_group

    def style_metric_label(self, label):
        """Style metric labels"""
        font = label.font()
        font.setPointSize(14)
        font.setBold(True)
        label.setFont(font)
        label.setMinimumHeight(80)
        label.setStyleSheet("""
            background-color: #f0f0f0;
            border: 1px solid #ccc;
            border-radius: 5px;
        """)

    def style_metric_button(self, button):
        """Style metric buttons"""
        font = button.font()
        font.setPointSize(12)
        font.setBold(True)
        button.setFont(font)
        button.setMinimumHeight(80)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet("""
            QPushButton {
                background-color: #e8e8e8;
                color: #333333;
                border: 2px solid #d0d0d0;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d8d8d8;
            }
        """)

    def highlight_metric_button(self, button):
        """Highlight a metric button with blue to show it's active"""
        button.setStyleSheet("""
            QPushButton {
                background-color: #d4e6f1;
                color: #1a5276;
                border: 2px solid #3498db;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #aed6f1;
            }
        """)

    def load_uploads(self):
        """Load all uploads from database"""
        self.upload_list.clear()
        uploads = self.db.get_all_uploads()

        # Add Master List as the first item
        master_metrics = self.db.get_master_list_metrics()
        master_item_text = f"📦 Master List\n({master_metrics['total_rows']} items)"
        master_item = QListWidgetItem(master_item_text)
        master_item.setData(Qt.ItemDataRole.UserRole, 'MASTER_LIST')  # Special identifier
        master_item.setBackground(QColor("#e8f0e8"))  # Light green background
        font = master_item.font()
        font.setBold(True)
        master_item.setFont(font)
        self.upload_list.addItem(master_item)

        for idx, (upload_id, upload_date, filename, row_count) in enumerate(uploads):
            try:
                dt = datetime.fromisoformat(upload_date)
                formatted_date = dt.strftime('%m/%d/%Y %H:%M:%S')
            except:
                formatted_date = upload_date

            # Highlight latest (first) one with star
            is_latest = (idx == 0)
            # Truncate filename if too long for display
            display_name = filename if len(filename) <= 30 else filename[:27] + "..."
            item_text = f"{'⭐ ' if is_latest else ''}{formatted_date}\n{display_name}\n({row_count} rows)"

            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, upload_id)

            if is_latest:
                item.setBackground(QColor("#e8f4f8"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)

            self.upload_list.addItem(item)

        # Default to Master List view
        self.is_master_list_view = True
        self.upload_list.setCurrentRow(0)
        self.on_master_list_selected()

    def on_upload_clicked(self):
        """Handle upload button click"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select CSV File",
                "",
                "CSV Files (*.csv)"
            )

            if not file_path:
                return

            # Validate CSV
            is_valid, message, df = validate_csv(file_path)
            if not is_valid:
                QMessageBox.critical(self, "Validation Error", message)
                return

            # Clean data
            df = clean_data(df)

            # Save file
            saved_path = save_csv_file(file_path, self.upload_folder)
            if not saved_path:
                QMessageBox.critical(self, "Error", "Failed to save CSV file")
                return

            # Save to database
            filename = os.path.basename(file_path)
            row_count = len(df)
            upload_id = self.db.save_upload(filename, saved_path, row_count)

            if not upload_id:
                QMessageBox.critical(self, "Error", "Failed to save upload record")
                return

            # Save report data
            rows_inserted = self.db.save_report_data(upload_id, df)
            if not rows_inserted:
                QMessageBox.critical(self, "Error", "Failed to save report data")
                return

            # Update master list with new data
            items_added, items_updated = self.db.update_master_list(upload_id, df)

            # Log any removed items (items in previous upload but not in this one)
            removed_count = self.db.log_removed_items(upload_id)

            # Refresh UI
            self.load_uploads()
            removed_msg = f"\n• {removed_count} items removed" if removed_count > 0 else ""
            QMessageBox.information(
                self,
                "Success",
                f"Upload successful!\n{rows_inserted} rows imported\n\n"
                f"Master List updated:\n• {items_added} new items added\n• {items_updated} existing items updated{removed_msg}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Upload Error", f"An error occurred during upload:\n\n{str(e)}")

    def on_upload_selected(self, item):
        """Handle upload selection"""
        item_data = item.data(Qt.ItemDataRole.UserRole)
        
        # Check if Master List was selected
        if item_data == 'MASTER_LIST':
            self.on_master_list_selected()
            return
        
        # Regular upload selected
        self.is_master_list_view = False
        self.current_upload_id = item_data
        self.current_filter = 'all'
        self.clear_filter_btn.setVisible(False)
        self.reset_table_columns()  # Reset to standard columns

        if self.current_upload_id:
            self.refresh_display()

    def on_master_list_selected(self):
        """Handle Master List selection"""
        self.is_master_list_view = True
        self.current_upload_id = None
        self.current_filter = 'all'
        self.clear_filter_btn.setVisible(False)
        self.reset_table_columns()  # Reset to standard columns
        
        # Update info label
        self.info_label.setText("Selected: 📦 Master List")
        
        # Update metrics for Master List
        self.update_master_list_metrics()
        
        # Populate table with Master List data
        self.populate_master_list_table()

    def update_master_list_metrics(self):
        """Update metrics display for Master List"""
        metrics = self.db.get_master_list_metrics()

        # Update total rows
        self.total_rows_btn.setText(f"Total Rows\n{metrics['total_rows']}")

        # Update FRL metrics
        self.with_frl_btn.setText(f"Items WITH FRL\n{metrics['with_frl']}")
        self.without_frl_btn.setText(f"Items WITHOUT FRL\n{metrics['without_frl']}")

        # Get new items count (items added in latest upload)
        new_items = self.db.get_master_list_new_items_count()
        new_frl = self.db.get_master_list_new_frl_count()
        updated_items = self.db.get_master_list_updated_items_count()

        self.new_items_btn.setText(f"NEW Items\n{new_items}")
        self.new_items_btn.setEnabled(True)

        # Show "Updated Items" for Master List instead of "Removed Items"
        # This counts ALL items that were touched by the latest upload (new + updated)
        self.removed_items_btn.setText(f"Updated Items\n{updated_items}")
        self.removed_items_btn.setEnabled(True)

        self.new_frl_btn.setText(f"Newly FRL'd\n{new_frl}")
        self.new_frl_btn.setEnabled(True)

        # Update Removed History count (always available)
        removed_history_count = self.db.get_removed_items_history_count()
        self.removed_history_btn.setText(f"Removed\n{removed_history_count}")

    def populate_master_list_table(self):
        """Populate data table with Master List data"""
        try:
            # Get data based on filter
            if self.current_filter == 'with_frl':
                df = self.db.get_master_list_filtered_data('with_frl')
            elif self.current_filter == 'without_frl':
                df = self.db.get_master_list_filtered_data('without_frl')
            elif self.current_filter == 'new_items':
                df = self.db.get_master_list_new_items_data()
            elif self.current_filter == 'removed_items':
                # In Master List, this shows "Updated Items" instead
                df = self.db.get_master_list_updated_items_data()
                if df is not None and len(df) > 0:
                    # Special handling for updated items - show with UPDATE REASON column
                    self.populate_updated_items_table(df)
                    return
            elif self.current_filter == 'new_frl':
                df = self.db.get_master_list_new_frl_data()
            elif self.current_filter == 'removed_history':
                df = self.db.get_removed_items_history_data()
                if df is not None and len(df) > 0:
                    # Special handling for removed history - show with extra columns
                    self.populate_removed_history_table(df)
                    return
            else:  # 'all'
                df = self.db.get_master_list_data()

            if df is None or len(df) == 0:
                self.data_table.setSortingEnabled(False)
                self.data_table.setRowCount(0)
                self.row_count_label.setText("")
                self.current_dataframe = None
                return

            # Store the current dataframe for CSV export
            self.current_dataframe = df.copy()

            # Update row count label
            total = self.db.get_master_list_metrics()['total_rows']
            filtered = len(df)
            if filtered < total:
                self.row_count_label.setText(f"Showing {filtered} of {total} rows")
            else:
                self.row_count_label.setText(f"Showing {filtered} rows")

            # IMPORTANT: Disable sorting BEFORE modifying table contents
            self.data_table.setSortingEnabled(False)
            
            # Clear table and set row count
            self.data_table.setRowCount(0)
            self.data_table.setRowCount(len(df))

            # Column mapping
            columns = [
                'container', 'seal_number', 'carrier', 'mbl', 'mi', 'vessel', 'hb',
                'outer_quantity', 'pcs', 'wt_lbs', 'cnee', 'frl', 'file_no',
                'dest', 'volume', 'vbond', 'tdf'
            ]

            for row_idx, (_, row) in enumerate(df.iterrows()):
                for col_idx, col in enumerate(columns):
                    try:
                        raw_value = row[col] if col in row.index else ''
                        # Handle None, NaN, and 'nan' values - show as blank
                        if raw_value is None or (isinstance(raw_value, float) and str(raw_value) == 'nan'):
                            value = ''
                        else:
                            value = str(raw_value)
                            # Also catch string 'None' and 'nan'
                            if value.lower() in ('none', 'nan'):
                                value = ''
                    except:
                        value = ''
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    # Force white background and dark text on every cell
                    item.setBackground(QColor(255, 255, 255))
                    item.setForeground(QColor(51, 51, 51))
                    self.data_table.setItem(row_idx, col_idx, item)

            # Re-enable sorting AFTER all data is loaded
            self.data_table.setSortingEnabled(True)

            # Resize columns
            self.data_table.resizeColumnsToContents()
            
            # Clear any active search when table is repopulated
            if hasattr(self, 'search_input'):
                self.search_input.clear()
                self.search_text = ''
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error populating master list table: {str(e)}")


    def refresh_display(self):
        """Refresh metrics and data table"""
        # Get all uploads to check if current is latest
        uploads = self.db.get_all_uploads()
        is_latest = uploads and uploads[0][0] == self.current_upload_id

        # Update info label
        selected_item = self.upload_list.currentItem()
        if selected_item:
            self.info_label.setText(f"Selected: {selected_item.text().split(chr(10))[0]}")

        # Update metrics
        self.update_metrics(is_latest)

        # Populate table
        self.populate_table()

    def update_metrics(self, is_latest):
        """Update metrics display"""
        metrics = self.db.get_metrics(self.current_upload_id)

        # Update total rows
        self.total_rows_btn.setText(f"Total Rows\n{metrics['total_rows']}")

        # Update FRL metrics
        self.with_frl_btn.setText(f"Items WITH FRL\n{metrics['with_frl']}")
        self.without_frl_btn.setText(f"Items WITHOUT FRL\n{metrics['without_frl']}")

        # Update NEW items, REMOVED items, and NEW FRL (only for latest)
        if is_latest:
            new_items = self.db.detect_new_items(self.current_upload_id)
            removed_items = self.db.detect_removed_items(self.current_upload_id)
            new_frl = self.db.detect_new_frl_dates(self.current_upload_id)

            self.new_items_btn.setText(f"NEW Items\n{new_items}")
            self.removed_items_btn.setText(f"Removed Items\n{removed_items}")
            self.new_frl_btn.setText(f"Newly FRL'd\n{new_frl}")
            self.new_items_btn.setEnabled(True)
            self.removed_items_btn.setEnabled(True)
            self.new_frl_btn.setEnabled(True)
        else:
            self.new_items_btn.setText("NEW Items\n-")
            self.removed_items_btn.setText("Removed Items\n-")
            self.new_frl_btn.setText("Newly FRL'd\n-")
            self.new_items_btn.setEnabled(False)
            self.removed_items_btn.setEnabled(False)
            self.new_frl_btn.setEnabled(False)

        # Update Removed History count (always available)
        removed_history_count = self.db.get_removed_items_history_count()
        self.removed_history_btn.setText(f"Removed\n{removed_history_count}")

    def populate_table(self, dataframe=None):
        """Populate data table"""
        try:
            # Get data based on filter
            if self.current_filter == 'with_frl':
                df = self.db.get_filtered_data(self.current_upload_id, 'with_frl')
            elif self.current_filter == 'without_frl':
                df = self.db.get_filtered_data(self.current_upload_id, 'without_frl')
            elif self.current_filter == 'new_items':
                df = self.db.get_new_items_data(self.current_upload_id)
            elif self.current_filter == 'removed_items':
                df = self.db.get_removed_items_data(self.current_upload_id)
            elif self.current_filter == 'new_frl':
                df = self.db.get_new_frl_dates_data(self.current_upload_id)
            elif self.current_filter == 'removed_history':
                df = self.db.get_removed_items_history_data()
                if df is not None and len(df) > 0:
                    # Special handling for removed history - show with extra columns
                    self.populate_removed_history_table(df)
                    return
            else:  # 'all'
                df = self.db.get_report_data(self.current_upload_id)

            if df is None or len(df) == 0:
                self.data_table.setSortingEnabled(False)
                self.data_table.setRowCount(0)
                self.row_count_label.setText("")
                self.current_dataframe = None
                return

            # Store the current dataframe for CSV export
            self.current_dataframe = df.copy()

            # Update row count label
            total_metrics = self.db.get_metrics(self.current_upload_id)
            total = total_metrics['total_rows']
            filtered = len(df)
            if filtered < total:
                self.row_count_label.setText(f"Showing {filtered} of {total} rows")
            else:
                self.row_count_label.setText(f"Showing {filtered} rows")

            # IMPORTANT: Disable sorting BEFORE modifying table contents
            # This prevents Qt from reordering rows during population which causes blank cells
            self.data_table.setSortingEnabled(False)
            
            # Clear table and set row count
            self.data_table.setRowCount(0)
            self.data_table.setRowCount(len(df))

            # Column mapping
            columns = [
                'container', 'seal_number', 'carrier', 'mbl', 'mi', 'vessel', 'hb',
                'outer_quantity', 'pcs', 'wt_lbs', 'cnee', 'frl', 'file_no',
                'dest', 'volume', 'vbond', 'tdf'
            ]

            for row_idx, (_, row) in enumerate(df.iterrows()):
                for col_idx, col in enumerate(columns):
                    try:
                        raw_value = row[col] if col in row.index else ''
                        # Handle None, NaN, and 'nan' values - show as blank
                        if raw_value is None or (isinstance(raw_value, float) and str(raw_value) == 'nan'):
                            value = ''
                        else:
                            value = str(raw_value)
                            # Also catch string 'None' and 'nan'
                            if value.lower() in ('none', 'nan'):
                                value = ''
                    except:
                        value = ''
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    # Force white background and dark text on every cell
                    item.setBackground(QColor(255, 255, 255))
                    item.setForeground(QColor(51, 51, 51))
                    self.data_table.setItem(row_idx, col_idx, item)

            # Re-enable sorting AFTER all data is loaded
            self.data_table.setSortingEnabled(True)

            # Resize columns
            self.data_table.resizeColumnsToContents()
            
            # Clear any active search when table is repopulated
            if hasattr(self, 'search_input'):
                self.search_input.clear()
                self.search_text = ''
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error populating table: {str(e)}")

    def populate_removed_history_table(self, df):
        """Populate data table with removed items history (includes extra columns)"""
        try:
            # Store the current dataframe for CSV export
            self.current_dataframe = df.copy()

            # Update row count label
            self.row_count_label.setText(f"Showing {len(df)} removed items")

            # IMPORTANT: Disable sorting BEFORE modifying table contents
            self.data_table.setSortingEnabled(False)

            # Set column count to 19 (17 standard + 2 extra: Last Seen File, Last Seen Date)
            self.data_table.setColumnCount(19)

            # Update headers to include the extra columns
            headers = [
                'CONTAINER', 'SEAL #', 'CARRIER', 'MBL', 'M/I', 'VESSEL', 'HB',
                'OUTER QTY', 'PCS', 'WT LBS', 'CNEE', 'FRL', 'FILE NO',
                'DEST', 'VOLUME', 'VBOND', 'TDF', 'LAST SEEN FILE', 'LAST SEEN DATE'
            ]
            self.data_table.setHorizontalHeaderLabels(headers)

            # Clear table and set row count
            self.data_table.setRowCount(0)
            self.data_table.setRowCount(len(df))

            # Column mapping (includes the extra columns)
            columns = [
                'container', 'seal_number', 'carrier', 'mbl', 'mi', 'vessel', 'hb',
                'outer_quantity', 'pcs', 'wt_lbs', 'cnee', 'frl', 'file_no',
                'dest', 'volume', 'vbond', 'tdf', 'last_seen_file', 'last_seen_date'
            ]

            for row_idx, (_, row) in enumerate(df.iterrows()):
                for col_idx, col in enumerate(columns):
                    try:
                        raw_value = row[col] if col in row.index else ''
                        # Handle None, NaN, and 'nan' values - show as blank
                        if raw_value is None or (isinstance(raw_value, float) and str(raw_value) == 'nan'):
                            value = ''
                        else:
                            value = str(raw_value)
                            # Also catch string 'None' and 'nan'
                            if value.lower() in ('none', 'nan'):
                                value = ''
                            # Format the last_seen_date nicely
                            if col == 'last_seen_date' and value:
                                try:
                                    from datetime import datetime
                                    dt = datetime.fromisoformat(value)
                                    value = dt.strftime('%m/%d/%Y %H:%M')
                                except:
                                    pass
                    except:
                        value = ''
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    # Force white background and dark text on every cell
                    item.setBackground(QColor(255, 255, 255))
                    item.setForeground(QColor(51, 51, 51))
                    self.data_table.setItem(row_idx, col_idx, item)

            # Re-enable sorting AFTER all data is loaded
            self.data_table.setSortingEnabled(True)

            # Resize columns
            self.data_table.resizeColumnsToContents()

            # Clear any active search when table is repopulated
            if hasattr(self, 'search_input'):
                self.search_input.clear()
                self.search_text = ''

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error populating removed history table: {str(e)}")

    def populate_updated_items_table(self, df):
        """Populate data table with updated items (includes UPDATE REASON column)"""
        try:
            # Store the current dataframe for CSV export
            self.current_dataframe = df.copy()

            # Update row count label
            self.row_count_label.setText(f"Showing {len(df)} updated items")

            # IMPORTANT: Disable sorting BEFORE modifying table contents
            self.data_table.setSortingEnabled(False)

            # Set column count to 18 (17 standard + 1 extra: Update Reason)
            self.data_table.setColumnCount(18)

            # Update headers to include the extra column
            headers = [
                'CONTAINER', 'SEAL #', 'CARRIER', 'MBL', 'M/I', 'VESSEL', 'HB',
                'OUTER QTY', 'PCS', 'WT LBS', 'CNEE', 'FRL', 'FILE NO',
                'DEST', 'VOLUME', 'VBOND', 'TDF', 'UPDATE REASON'
            ]
            self.data_table.setHorizontalHeaderLabels(headers)

            # Clear table and set row count
            self.data_table.setRowCount(0)
            self.data_table.setRowCount(len(df))

            # Column mapping (includes the extra column)
            columns = [
                'container', 'seal_number', 'carrier', 'mbl', 'mi', 'vessel', 'hb',
                'outer_quantity', 'pcs', 'wt_lbs', 'cnee', 'frl', 'file_no',
                'dest', 'volume', 'vbond', 'tdf', 'last_update_reason'
            ]

            for row_idx, (_, row) in enumerate(df.iterrows()):
                for col_idx, col in enumerate(columns):
                    try:
                        raw_value = row[col] if col in row.index else ''
                        # Handle None, NaN, and 'nan' values - show as blank
                        if raw_value is None or (isinstance(raw_value, float) and str(raw_value) == 'nan'):
                            value = ''
                        else:
                            value = str(raw_value)
                            # Also catch string 'None' and 'nan'
                            if value.lower() in ('none', 'nan'):
                                value = ''
                    except:
                        value = ''
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    # Force white background and dark text on every cell
                    item.setBackground(QColor(255, 255, 255))
                    item.setForeground(QColor(51, 51, 51))
                    self.data_table.setItem(row_idx, col_idx, item)

            # Re-enable sorting AFTER all data is loaded
            self.data_table.setSortingEnabled(True)

            # Resize columns
            self.data_table.resizeColumnsToContents()

            # Clear any active search when table is repopulated
            if hasattr(self, 'search_input'):
                self.search_input.clear()
                self.search_text = ''

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error populating updated items table: {str(e)}")

    def reset_table_columns(self):
        """Reset table to standard 17 columns"""
        self.data_table.setColumnCount(17)
        headers = [
            'CONTAINER', 'SEAL #', 'CARRIER', 'MBL', 'M/I', 'VESSEL', 'HB',
            'OUTER QTY', 'PCS', 'WT LBS', 'CNEE', 'FRL', 'FILE NO',
            'DEST', 'VOLUME', 'VBOND', 'TDF'
        ]
        self.data_table.setHorizontalHeaderLabels(headers)

    def on_filter_clicked(self, filter_type):
        """Handle filter button click"""
        previous_filter = getattr(self, 'current_filter', 'all')
        self.current_filter = filter_type
        # Show clear filter button only if not viewing all data
        self.clear_filter_btn.setVisible(filter_type != 'all')
        self.update_button_highlighting()

        # Reset table columns if switching away from views with extra columns
        special_views = ['removed_history', 'removed_items']  # removed_items shows Updated Items in Master List
        if previous_filter in special_views and filter_type not in special_views:
            self.reset_table_columns()
        
        # Route to appropriate table population method
        if self.is_master_list_view:
            self.populate_master_list_table()
        else:
            self.populate_table()

    def on_clear_filter(self):
        """Handle clear filter"""
        self.current_filter = 'all'
        self.clear_filter_btn.setVisible(False)
        self.update_button_highlighting()
        
        # Route to appropriate table population method
        if self.is_master_list_view:
            self.populate_master_list_table()
        else:
            self.populate_table()

    def update_button_highlighting(self):
        """Update highlighting of metric buttons based on current filter"""
        # Reset all buttons to normal style
        for btn in [self.total_rows_btn, self.with_frl_btn, self.without_frl_btn, self.new_items_btn, self.removed_items_btn, self.new_frl_btn, self.removed_history_btn]:
            self.style_metric_button(btn)

        # Highlight the current filter button
        if self.current_filter == 'all':
            self.highlight_metric_button(self.total_rows_btn)
        elif self.current_filter == 'with_frl':
            self.highlight_metric_button(self.with_frl_btn)
        elif self.current_filter == 'without_frl':
            self.highlight_metric_button(self.without_frl_btn)
        elif self.current_filter == 'new_items':
            self.highlight_metric_button(self.new_items_btn)
        elif self.current_filter == 'removed_items':
            self.highlight_metric_button(self.removed_items_btn)
        elif self.current_filter == 'new_frl':
            self.highlight_metric_button(self.new_frl_btn)
        elif self.current_filter == 'removed_history':
            self.highlight_metric_button(self.removed_history_btn)

    def on_download_csv(self):
        """Download current displayed data as CSV"""
        try:
            if self.current_dataframe is None or len(self.current_dataframe) == 0:
                QMessageBox.warning(self, "No Data", "There is no data to download")
                return

            # Open save dialog
            default_filename = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save CSV File",
                default_filename,
                "CSV Files (*.csv)"
            )

            if not file_path:
                return

            # Save the dataframe to CSV
            self.current_dataframe.to_csv(file_path, index=False)

            QMessageBox.information(
                self,
                "Success",
                f"Data exported successfully!\n\nRows exported: {len(self.current_dataframe)}\nFile: {file_path}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to download CSV:\n\n{str(e)}")

    def on_open_folder_clicked(self):
        """Open the uploads folder in Windows Explorer"""
        try:
            # Get the absolute path to uploads folder
            uploads_path = os.path.abspath(self.upload_folder)
            
            # Create folder if it doesn't exist
            if not os.path.exists(uploads_path):
                os.makedirs(uploads_path)
            
            # Open folder in Windows Explorer
            subprocess.Popen(['explorer', uploads_path])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open folder:\n\n{str(e)}")

    def on_delete_upload_clicked(self):
        """Delete the selected upload from the database"""
        try:
            selected_item = self.upload_list.currentItem()
            if not selected_item:
                QMessageBox.warning(self, "No Selection", "Please select an upload to delete")
                return
            
            upload_id = selected_item.data(Qt.ItemDataRole.UserRole)
            
            # Confirm deletion
            reply = QMessageBox.question(
                self,
                "Confirm Delete",
                f"Are you sure you want to delete this upload?\n\n{selected_item.text()}\n\nThis will remove all associated data from the database.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Delete from database
                success = self.db.delete_upload(upload_id)
                
                if success:
                    QMessageBox.information(self, "Success", "Upload deleted successfully")
                    # Reset current upload id and refresh
                    self.current_upload_id = None
                    self.load_uploads()
                else:
                    QMessageBox.critical(self, "Error", "Failed to delete upload from database")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete upload:\n\n{str(e)}")

    def on_refresh_clicked(self):
        """Refresh the upload list and current display"""
        self.load_uploads()

    def on_search_text_changed(self, text):
        """Handle search text change - filter table in real-time"""
        self.search_text = text.strip().lower()
        self.filter_table_by_search()

    def on_search_field_changed(self, field):
        """Handle search field dropdown change"""
        self.search_field = field
        self.filter_table_by_search()

    def on_clear_search(self):
        """Clear the search input and show all rows"""
        self.search_input.clear()
        self.search_text = ''
        self.filter_table_by_search()

    def filter_table_by_search(self):
        """Filter the table rows based on search text and field"""
        search_text = self.search_text
        search_field = self.search_field
        
        # Column mapping for search
        field_to_column = {
            'HB': 6,
            'MBL': 3,
            'CONTAINER': 0,
            'CNEE': 10,
            'CARRIER': 2,
            'VESSEL': 5,
            'FILE_NO': 12,
            'DEST': 13
        }
        
        for row in range(self.data_table.rowCount()):
            show_row = True
            
            if search_text:
                show_row = False
                
                if search_field == 'All Fields':
                    # Search all columns
                    for col in range(self.data_table.columnCount()):
                        item = self.data_table.item(row, col)
                        if item and search_text in item.text().lower():
                            show_row = True
                            break
                else:
                    # Search specific column
                    col = field_to_column.get(search_field)
                    if col is not None:
                        item = self.data_table.item(row, col)
                        if item and search_text in item.text().lower():
                            show_row = True
            
            self.data_table.setRowHidden(row, not show_row)
        
        # Update row count label to show visible rows
        visible_count = sum(1 for row in range(self.data_table.rowCount()) if not self.data_table.isRowHidden(row))
        total_count = self.data_table.rowCount()
        if search_text:
            self.row_count_label.setText(f"Showing {visible_count} of {total_count} rows (filtered)")
        elif self.current_dataframe is not None:
            # Get total metrics based on current view
            if self.is_master_list_view:
                total_metrics = self.db.get_master_list_metrics()
            else:
                total_metrics = self.db.get_metrics(self.current_upload_id) if self.current_upload_id else {'total_rows': total_count}
            if visible_count < total_metrics.get('total_rows', total_count):
                self.row_count_label.setText(f"Showing {visible_count} of {total_metrics.get('total_rows', total_count)} rows")
            else:
                self.row_count_label.setText(f"Showing {visible_count} rows")

    def on_rebuild_master_list(self):
        """Rebuild master list from all existing uploads"""
        try:
            # Confirm with user
            reply = QMessageBox.question(
                self,
                "Rebuild Master List",
                "This will rebuild the Master List from all existing uploads.\n\n"
                "This is useful if you have historical uploads that need to be combined.\n\n"
                "Do you want to continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                total_items, success = self.db.rebuild_master_list()
                
                if success:
                    QMessageBox.information(
                        self,
                        "Success",
                        f"Master List rebuilt successfully!\n\nTotal items: {total_items}"
                    )
                    # Refresh the display
                    self.load_uploads()
                else:
                    QMessageBox.critical(self, "Error", "Failed to rebuild Master List")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to rebuild Master List:\n\n{str(e)}")

    def show_about(self):
        """Show about dialog"""
        QMessageBox.information(
            self,
            "About CSV Report Dashboard",
            "CSV Report Dashboard\n\n"
            "Upload and analyze ocean carrier reports.\n\n"
            "Version 5.0 - Master List Edition\n"
            "© 2024"
        )


def main():
    """Main entry point"""
    app = QApplication(sys.argv)

    # Set application style
    app.setStyle('Fusion')

    window = CSVDashboardApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
