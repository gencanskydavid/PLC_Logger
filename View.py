import sys

from PyQt5.QtCore import QDateTime
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtWidgets import QDateEdit
from PyQt5.QtWidgets import QDialog
from PyQt5.QtWidgets import QFormLayout
from PyQt5.QtWidgets import QListWidget
from PyQt5.QtWidgets import QListWidgetItem
from PyQt5.QtWidgets import QPushButton
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QFileDialog
from PyQt5.QtWidgets import QLineEdit

from modules import model
import matplotlib.pyplot as plt
import pandas as pd
import traceback


class PathLineEdit(QLineEdit):

    def __init__(self, parent):
        super(PathLineEdit, self).__init__(parent)
        self.parentWindow = parent


    def mousePressEvent(self, event):
        selection = self.getDirectory()
        if selection: # User did not escaped dialog
            self.setText(selection)
        else:
            path = self.text()
            self.clear()
            self.setText(path)

        # self.parentWindow.mousePressEvent(event)

    def getDirectory(self):
        return QFileDialog.getExistingDirectory(self, caption="Select a root folder for Logger")


class QCheckableListView(QListWidget):
    def __init__(self):
        super().__init__()

    def add_items(self, item_list):
        for it in item_list:
            item = QListWidgetItem(it)
            item.setCheckState(Qt.Checked)
            self.addItem(item)

    def update_items(self, item_list):
        # Keeps check state of previous items
        prev_text = [self.item(i).text() for i in range(self.count())]
        prev_check = [self.item(i).checkState() for i in range(self.count())]
        self.clear()
        for it in item_list:
            item = QListWidgetItem(it)
            item.setCheckState(prev_check[prev_text.index(it)] if it in prev_text else Qt.Checked)
            self.addItem(item)

    def list_all_unchecked(self):
        unchecked_list = []
        for i in range(self.count()):
            # print(self.item(i).text())
            if self.item(i).checkState() == Qt.Unchecked:
                unchecked_list.append(self.item(i).text())
        return unchecked_list

    def select_all(self):
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.Checked)

    def uncheck_all(self):
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.Unchecked)


class Dialog(QDialog):
    """Dialog."""

    def __init__(self, parent=None):
        #
        super().__init__(parent)
        self.setWindowTitle('Logger Viewer')
        dlgLayout = QVBoxLayout()
        formLayout = QFormLayout()
        dlgLayout.addLayout(formLayout)
        self.setLayout(dlgLayout)

        # Model init
        self.model = model.Model()

        # File path
        self.ui_path_line = PathLineEdit(self)
        formLayout.addRow('Root folder:', self.ui_path_line)

        # Start Date
        self.ui_start_date = QDateEdit(calendarPopup=True)
        self.ui_start_date.setDisplayFormat("dd.MM.yyyy")
        self.ui_start_date.setDateTime(QDateTime.currentDateTime().addDays(0))
        self.ui_start_date.dateChanged.connect(self.start_date_changed)
        self.model.set_start_date(self.ui_start_date.text())
        formLayout.addRow('Start date:', self.ui_start_date)

        # End Date
        self.ui_end_date = QDateEdit(calendarPopup=True)
        self.ui_end_date.setDisplayFormat("dd.MM.yyyy")
        self.ui_end_date.setDateTime(QDateTime.currentDateTime())
        self.ui_end_date.dateChanged.connect(self.end_date_changed)
        self.model.set_end_date(self.ui_end_date.text())
        formLayout.addRow('End date:', self.ui_end_date)

        # Process Filter
        self.ui_list_process = QCheckableListView()
        formLayout.addRow("Process Filter:", self.ui_list_process)

        # Button Select All/Uncheck All
        self.ui_button_process_select = QPushButton('Select All', self)
        self.ui_button_process_select.clicked.connect(self.ui_list_process.select_all)
        self.ui_button_process_uncheck = QPushButton('Uncheck All', self)
        self.ui_button_process_uncheck.clicked.connect(self.ui_list_process.uncheck_all)
        formLayout.addRow(self.ui_button_process_select, self.ui_button_process_uncheck)

        # Model Filter
        self.ui_list_model = QCheckableListView()
        formLayout.addRow("Model Filter:", self.ui_list_model)


        # Button Select All/Uncheck All
        self.ui_button_model_select = QPushButton('Select All', self)
        self.ui_button_model_select.clicked.connect(self.ui_list_model.select_all)
        self.ui_button_model_uncheck = QPushButton('Uncheck All', self)
        self.ui_button_model_uncheck.clicked.connect(self.ui_list_model.uncheck_all)
        formLayout.addRow(self.ui_button_model_select, self.ui_button_model_uncheck)

        # TODO Shift Filter
        # self.ui_list_shift = QCheckableListView()
        # formLayout.addRow("Shift Filter:", self.ui_list_shift)
        # for i in self.model.shifts:
        #     print(i)
        #     item = QListWidgetItem(i)
        #     item.setCheckState(Qt.Checked)
        #     self.ui_list_shift.addItem(item)

        # Button Load
        self.ui_button_load = QPushButton('Load Data', self)
        self.ui_button_load.clicked.connect(self.button_load_click)
        formLayout.addRow(self.ui_button_load)

        # Signals
        # Path was changed
        self.ui_path_line.textChanged.connect(self.file_path_edited)
        self.ui_path_line.setText(self.model.path)

    def file_path_edited(self):
        if self.ui_path_line.text():
            self.model.change_path(self.ui_path_line.text())
            self.ui_list_process.update_items(self.model.df_process_unique)
            self.ui_list_model.update_items(self.model.df_model_unique)

    def button_load_click(self):
        try:
            self.model.model_filter = self.ui_list_model.list_all_unchecked()
            self.model.process_filter = self.ui_list_process.list_all_unchecked()
            print("Model filter", self.model.model_filter)
            print("Process filter", self.model.process_filter)
            self.model.load()
            self.ui_list_process.update_items(self.model.df_process_unique)
            self.ui_list_model.update_items(self.model.df_model_unique)
            self.plot_data()
        except:
            print (traceback.format_exc())

    def start_date_changed(self):
        self.model.set_start_date(self.ui_start_date.text())
        #print("Start date Changed:", self.model.start_date)

    def end_date_changed(self):
        self.model.set_end_date(self.ui_end_date.text())
        #print("End date Changed:", self.model.end_date)

    def plot_data(self):
        plt.close('all')  # Close all figures

        if self.model.df_info_errors is None:
            print("No data")
            return

        color_map = plt.cm.Set2.colors


        # TODO move logic to Model component
        # Keep only first N labels, the rest are shown as Others, so it can fit the Window
        first_n = 10
        df_error_counts = self.model.df_info_errors['param1'].value_counts()
        others = df_error_counts.iloc[first_n:].sum()

        # Do not show an empty bar if the count of labels is less than N
        if others:
            others = pd.Series(others)
            others.index = ["Others"]
            df_error_counts = pd.concat([df_error_counts.iloc[:first_n], others])

        fig, ax = plt.subplots(figsize=(12, 5))
        df_error_counts.plot(kind='bar',title='Errors',ylabel='Frequency [-]',color=color_map)

        ax.set_xticklabels(ax.get_xticklabels(), rotation=-20, wrap=True, ha='left', va='center')
        ax.title.set_size(30)
        ax.bar_label(ax.containers[0])
        fig.align_labels()

        fig, ax = plt.subplots(figsize=(12, 5))
        self.model.df_info_errors['model'].value_counts().plot(kind='bar',
                                                               title='Errors by models',
                                                               ylabel='Frequency [-]',
                                                               color=color_map)
        ax.set_xticklabels(ax.get_xticklabels(), rotation=-20, wrap=True, ha='left', va='center')
        ax.title.set_size(30)
        ax.bar_label(ax.containers[0])

        fig, ax = plt.subplots(figsize=(12, 5))
        self.model.df_info_errors['process'].value_counts().plot(kind='bar',
                                                                 title='Errors by processes',
                                                                 ylabel='Frequency [-]',
                                                                 color=color_map)
        ax.set_xticklabels(ax.get_xticklabels(), rotation=-20, wrap=True, ha='left', va='center')
        ax.title.set_size(30)
        ax.bar_label(ax.containers[0])

        #Production counter test
        fig, ax = plt.subplots(figsize=(12, 5))
        self.model.df_info_production['process'].value_counts().plot(kind='bar',
                                                                 title='Output by processes',
                                                                 ylabel='Frequency [-]',
                                                                 color=color_map)
        ax.set_xticklabels(ax.get_xticklabels(), rotation=-20, wrap=True, ha='left', va='center')
        ax.title.set_size(30)
        ax.bar_label(ax.containers[0])

        plt.show()


if __name__ == '__main__':
    try:
        app = QApplication(sys.argv)
        app.setAttribute(Qt.AA_DisableWindowContextHelpButton)
        dlg = Dialog()
        dlg.show()
        sys.exit(app.exec_())
    except Exception as e:
        print(e)
