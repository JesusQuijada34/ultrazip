import sys
import os
import zipfile
import tarfile
import py7zr
import rarfile
import hashlib
from PyQt5.QtWidgets import (QApplication, QMainWindow, QFileDialog, QMessageBox,
                            QProgressBar, QToolBar, QAction, QLabel, QComboBox,
                            QSpinBox, QCheckBox, QSplitter, QListWidget, QTextEdit,
                            QVBoxLayout, QHBoxLayout, QWidget, QPushButton)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon
from rich.progress import Progress
from rich.console import Console
import argparse
import platform

class CompressionThread(QThread):
    progress_updated = pyqtSignal(int)
    operation_completed = pyqtSignal(bool, str)

    def __init__(self, operation, src, dest=None, format='zip', compression_level=6, split_size=0):
        super().__init__()
        self.operation = operation
        self.src = src
        self.dest = dest
        self.format = format
        self.compression_level = compression_level
        self.split_size = split_size
        self.stop_flag = False

    def run(self):
        try:
            if self.operation == 'compress':
                self.compress_files()
            elif self.operation == 'extract':
                self.extract_files()
            self.operation_completed.emit(True, "Operación completada")
        except Exception as e:
            self.operation_completed.emit(False, str(e))

    def compress_files(self):
        total_files = sum(len(files) for _, _, files in os.walk(self.src)) if os.path.isdir(self.src) else 1
        processed_files = 0

        if self.format == 'zip':
            with zipfile.ZipFile(self.dest, 'w', zipfile.ZIP_DEFLATED) as zipf:
                if os.path.isdir(self.src):
                    for root, dirs, files in os.walk(self.src):
                        for file in files:
                            if self.stop_flag:
                                return
                            file_path = os.path.join(root, file)
                            zipf.write(file_path, os.path.relpath(file_path, os.path.dirname(self.src)))
                            processed_files += 1
                            self.progress_updated.emit(int((processed_files / total_files) * 100))
                else:
                    zipf.write(self.src, os.path.basename(self.src))
                    self.progress_updated.emit(100)

        elif self.format == '7z':
            with py7zr.SevenZipFile(self.dest, 'w', compression=py7zr.COMPRESSION_LZMA2) as archive:
                if os.path.isdir(self.src):
                    archive.writeall(self.src, os.path.basename(self.src))
                else:
                    archive.write(self.src, os.path.basename(self.src))
                self.progress_updated.emit(100)

    def extract_files(self):
        if self.src.endswith('.zip'):
            with zipfile.ZipFile(self.src, 'r') as zipf:
                total_files = len(zipf.infolist())
                for i, file in enumerate(zipf.infolist()):
                    if self.stop_flag:
                        return
                    zipf.extract(file, self.dest)
                    self.progress_updated.emit(int((i + 1) / total_files * 100))

        elif self.src.endswith('.7z'):
            with py7zr.SevenZipFile(self.src, mode='r') as archive:
                archive.extractall(path=self.dest)
                self.progress_updated.emit(100)

    def stop(self):
        self.stop_flag = True

class UltraZIPPro(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UltraZIP Pro Edition")
        self.setGeometry(100, 100, 900, 600)

        # Variables
        self.current_archive = None
        self.thread = None

        # UI
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        # Toolbar
        toolbar = QToolBar()
        self.addToolBar(toolbar)

        # Actions
        new_action = QAction("Nuevo", self)
        new_action.triggered.connect(self.new_archive)
        toolbar.addAction(new_action)

        open_action = QAction("Abrir", self)
        open_action.triggered.connect(self.open_archive)
        toolbar.addAction(open_action)

        extract_action = QAction("Extraer", self)
        extract_action.triggered.connect(self.extract_files)
        toolbar.addAction(extract_action)

        toolbar.addSeparator()

        compress_action = QAction("Comprimir", self)
        compress_action.triggered.connect(self.compress_files)
        toolbar.addAction(compress_action)

        test_action = QAction("Probar", self)
        test_action.triggered.connect(self.test_archive)
        toolbar.addAction(test_action)

        repair_action = QAction("Reparar", self)
        repair_action.triggered.connect(self.repair_archive)
        toolbar.addAction(repair_action)

        # Main layout
        main_splitter = QSplitter(Qt.Horizontal)

        # File browser
        self.file_list = QListWidget()
        self.file_list.itemDoubleClicked.connect(self.preview_file)
        main_splitter.addWidget(self.file_list)

        # Preview and options
        right_panel = QWidget()
        right_layout = QVBoxLayout()

        self.preview_area = QTextEdit()
        self.preview_area.setReadOnly(True)
        right_layout.addWidget(self.preview_area)

        # Options panel
        options_panel = QWidget()
        options_layout = QVBoxLayout()

        # Format selection
        format_layout = QHBoxLayout()
        format_label = QLabel("Formato:")
        self.format_combo = QComboBox()
        self.format_combo.addItems(["ZIP", "7Z", "TAR", "RAR"])
        format_layout.addWidget(format_label)
        format_layout.addWidget(self.format_combo)
        options_layout.addLayout(format_layout)

        # Compression level
        comp_layout = QHBoxLayout()
        comp_label = QLabel("Compresión:")
        self.comp_slider = QSpinBox()
        self.comp_slider.setRange(0, 9)
        self.comp_slider.setValue(6)
        comp_layout.addWidget(comp_label)
        comp_layout.addWidget(self.comp_slider)
        options_layout.addLayout(comp_layout)

        # Options
        self.split_check = QCheckBox("Dividir archivo (MB):")
        self.split_size = QSpinBox()
        self.split_size.setRange(0, 10000)
        self.split_size.setValue(0)
        self.split_size.setEnabled(False)
        self.split_check.toggled.connect(self.split_size.setEnabled)

        split_layout = QHBoxLayout()
        split_layout.addWidget(self.split_check)
        split_layout.addWidget(self.split_size)
        options_layout.addLayout(split_layout)

        self.password_check = QCheckBox("Proteger con contraseña")
        options_layout.addWidget(self.password_check)

        self.solid_check = QCheckBox("Archivo sólido")
        options_layout.addWidget(self.solid_check)

        self.encrypt_check = QCheckBox("Encriptar nombres")
        options_layout.addWidget(self.encrypt_check)

        options_panel.setLayout(options_layout)
        right_layout.addWidget(options_panel)

        # Progress bar
        self.progress_bar = QProgressBar()
        right_layout.addWidget(self.progress_bar)

        # Action buttons
        button_layout = QHBoxLayout()
        self.start_btn = QPushButton("Iniciar")
        self.start_btn.clicked.connect(self.start_operation)
        self.stop_btn = QPushButton("Detener")
        self.stop_btn.clicked.connect(self.stop_operation)
        self.stop_btn.setEnabled(False)

        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.stop_btn)
        right_layout.addLayout(button_layout)

        right_panel.setLayout(right_layout)
        main_splitter.addWidget(right_panel)

        self.setCentralWidget(main_splitter)

        # Status bar
        self.status_bar = self.statusBar()
        self.status_label = QLabel("Listo")
        self.status_bar.addWidget(self.status_label)

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }

            QToolBar {
                background-color: #2e7d32;
                border: none;
                padding: 2px;
                spacing: 5px;
            }

            QToolButton {
                background-color: transparent;
                color: white;
                padding: 5px;
                border-radius: 1px;
                font-family: 'Roboto';
            }

            QToolButton:hover {
                background-color: #4caf50;
            }

            QToolButton:pressed {
                background-color: #1b5e20;
            }

            QListWidget {
                background-color: white;
                border: 1px solid #ccc;
                font-family: 'Roboto';
            }

            QTextEdit {
                background-color: white;
                border: 1px solid #ccc;
                font-family: 'Roboto';
            }

            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 1px;
                text-align: center;
            }

            QProgressBar::chunk {
                background-color: #4caf50;
                width: 10px;
            }

            QPushButton {
                background-color: #2e7d32;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 1px;
                font-family: 'Roboto';
            }

            QPushButton:hover {
                background-color: #4caf50;
            }

            QPushButton:pressed {
                background-color: #1b5e20;
            }

            QPushButton:disabled {
                background-color: #a5d6a7;
            }

            QComboBox, QSpinBox, QCheckBox {
                font-family: 'Roboto';
                border-radius: 1px;
            }
        """)

        # Set font
        font = QFont("Roboto", 10)
        self.setFont(font)

    def new_archive(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Nuevo archivo", "",
                                                 "Archivos ZIP (*.zip);;Archivos 7Z (*.7z);;Todos los archivos (*.*)",
                                                 options=options)
        if file_path:
            self.current_archive = file_path
            self.status_label.setText(f"Nuevo archivo: {file_path}")
            self.file_list.clear()

    def open_archive(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Abrir archivo", "",
                                                  "Archivos comprimidos (*.zip *.7z *.rar *.tar);;Todos los archivos (*.*)",
                                                  options=options)
        if file_path:
            self.current_archive = file_path
            self.status_label.setText(f"Archivo abierto: {file_path}")
            self.list_archive_contents(file_path)

    def list_archive_contents(self, archive_path):
        self.file_list.clear()

        if archive_path.endswith('.zip'):
            with zipfile.ZipFile(archive_path, 'r') as zipf:
                for file in zipf.namelist():
                    self.file_list.addItem(file)

        elif archive_path.endswith('.7z'):
            with py7zr.SevenZipFile(archive_path, mode='r') as archive:
                for file in archive.getnames():
                    self.file_list.addItem(file)

    def preview_file(self, item):
        if not self.current_archive:
            return

        file_name = item.text()

        if self.current_archive.endswith('.zip'):
            with zipfile.ZipFile(self.current_archive, 'r') as zipf:
                with zipf.open(file_name) as file:
                    content = file.read().decode('utf-8', errors='replace')
                    self.preview_area.setText(content)

        elif self.current_archive.endswith('.7z'):
            with py7zr.SevenZipFile(self.current_archive, mode='r') as archive:
                with archive.read([file_name]) as files:
                    content = files[file_name].read().decode('utf-8', errors='replace')
                    self.preview_area.setText(content)

    def compress_files(self):
        options = QFileDialog.Options()
        src_path = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta para comprimir",
                                                  options=options) if self.sender() == self.compress_action else self.current_archive

        if not src_path:
            return

        dest_path, _ = QFileDialog.getSaveFileName(self, "Guardar archivo como", "",
                                                 f"Archivos {self.format_combo.currentText()} (*.{self.format_combo.currentText().lower()})",
                                                 options=options)
        if dest_path:
            self.start_operation('compress', src_path, dest_path)

    def extract_files(self):
        if not self.current_archive:
            QMessageBox.warning(self, "Error", "No hay archivo abierto")
            return

        dest_path = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta de destino")

        if dest_path:
            self.start_operation('extract', self.current_archive, dest_path)

    def test_archive(self):
        if not self.current_archive:
            QMessageBox.warning(self, "Error", "No hay archivo abierto")
            return

        if self.current_archive.endswith('.zip'):
            try:
                with zipfile.ZipFile(self.current_archive, 'r') as zipf:
                    bad_file = zipf.testzip()
                    if bad_file:
                        QMessageBox.warning(self, "Error", f"Archivo corrupto: {bad_file}")
                    else:
                        QMessageBox.information(self, "Éxito", "El archivo está intacto")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def repair_archive(self):
        QMessageBox.information(self, "Info", "Función de reparación en desarrollo")

    def start_operation(self, operation=None, src=None, dest=None):
        if not operation:
            operation = 'compress' if self.sender() == self.start_btn else 'extract'

        if not src:
            src = self.current_archive

        if not dest:
            dest = os.path.splitext(src)[0] if operation == 'extract' else src + '.zip'

        format = self.format_combo.currentText().lower()
        comp_level = self.comp_slider.value()
        split_size = self.split_size.value() if self.split_check.isChecked() else 0

        self.thread = CompressionThread(operation, src, dest, format, comp_level, split_size)
        self.thread.progress_updated.connect(self.update_progress)
        self.thread.operation_completed.connect(self.operation_finished)
        self.thread.start()

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_label.setText("Operación en progreso...")

    def stop_operation(self):
        if self.thread:
            self.thread.stop()
            self.thread.wait()

        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_label.setText("Operación detenida")

    def update_progress(self, value):
        self.progress_bar.setValue(value)

    def operation_finished(self, success, message):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setValue(0)

        if success:
            self.status_label.setText("Operación completada")
            QMessageBox.information(self, "Éxito", message)
        else:
            self.status_label.setText("Error en la operación")
            QMessageBox.critical(self, "Error", message)

def console_main():
    parser = argparse.ArgumentParser(description='UltraZIP Pro - Versión de consola')
    parser.add_argument('operation', choices=['compress', 'extract', 'test', 'repair'], help='Operación a realizar')
    parser.add_argument('source', help='Archivo o directorio fuente')
    parser.add_argument('-d', '--dest', help='Directorio destino (para extracción)')
    parser.add_argument('-f', '--format', choices=['zip', '7z', 'tar', 'rar'], default='zip', help='Formato de compresión')
    parser.add_argument('-l', '--level', type=int, choices=range(0, 10), default=6, help='Nivel de compresión (0-9)')
    parser.add_argument('-s', '--split', type=int, default=0, help='Tamaño para dividir archivo (MB)')
    parser.add_argument('-p', '--password', help='Contraseña para archivo')

    args = parser.parse_args()
    console = Console()

    try:
        with Progress() as progress:
            task = progress.add_task("[green]Procesando...", total=100)

            if args.operation == 'compress':
                if os.path.isdir(args.source):
                    total_files = sum(len(files) for _, _, files in os.walk(args.source))
                else:
                    total_files = 1

                if args.format == 'zip':
                    with zipfile.ZipFile(f"{args.source}.{args.format}", 'w', zipfile.ZIP_DEFLATED) as zipf:
                        if os.path.isdir(args.source):
                            for root, dirs, files in os.walk(args.source):
                                for file in files:
                                    file_path = os.path.join(root, file)
                                    zipf.write(file_path, os.path.relpath(file_path, os.path.dirname(args.source)))
                                    progress.update(task, advance=100/total_files)
                        else:
                            zipf.write(args.source, os.path.basename(args.source))
                            progress.update(task, advance=100)

                console.print(f"[bold green]✓ Archivo comprimido creado: {args.source}.{args.format}")

            elif args.operation == 'extract':
                if args.format == 'zip':
                    with zipfile.ZipFile(args.source, 'r') as zipf:
                        zipf.extractall(args.dest or os.path.splitext(args.source)[0])

                console.print(f"[bold green]✓ Archivos extraídos a: {args.dest or os.path.splitext(args.source)[0]}")

            elif args.operation == 'test':
                if args.source.endswith('.zip'):
                    with zipfile.ZipFile(args.source, 'r') as zipf:
                        bad_file = zipf.testzip()
                        if bad_file:
                            console.print(f"[bold red]✗ Archivo corrupto: {bad_file}")
                        else:
                            console.print("[bold green]✓ El archivo está intacto")

            elif args.operation == 'repair':
                console.print("[yellow]⚠ Función de reparación en desarrollo")

    except Exception as e:
        console.print(f"[bold red]Error: {str(e)}")

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ['compress', 'extract', 'test', 'repair']:
        console_main()
    else:
        app = QApplication(sys.argv)

        # Check if GUI is available
        if platform.system() == 'Linux' and 'DISPLAY' not in os.environ:
            print("Modo GUI no disponible. Usando versión de consola.")
            print("Ejecuta con argumentos para usar la versión de consola:")
            print("  compress/ extract/ test/ repair")
            sys.exit(1)

        window = UltraZIPPro()
        window.show()
        sys.exit(app.exec_())
