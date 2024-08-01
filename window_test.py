# Import Library
from tkinter import *
from infi.systray import SysTrayIcon
import os
import sys
import time


# Create Object
root = Tk()
# root.protocol("WM_DELETE_WINDOW", root.iconify)
root.overrideredirect(True)
root.withdraw()


# New part showing and closing program over icon in system tray(!Windows only!)
def hide_window(systray):
	root.withdraw()


def show_window(systray):
	root.deiconify()


def on_quit_callback(systray):
	os._exit(0)


menu_options = (("Hide", None, hide_window),("Show",None,show_window))
systray = SysTrayIcon("icon.ico", "Example tray icon", menu_options, on_quit=on_quit_callback)
systray.start()

# Set title
root.title("Main Window")

# Set Geometry
root.geometry("200x200")

textbox=Text(root)
textbox.pack()
button1=Button(root, text='output', command=lambda : print('printing to GUI'))
button1.pack()


def redirector(inputStr):
	textbox.insert(INSERT, inputStr)


# whenever sys.stdout.write is called, redirector is called.
sys.stdout.write = redirector

# While loop to generate text
a = 0
while a < 5:
	print ("test!")
	time.sleep(1)
	a = a+1

# Execute Tkinter
root.mainloop()
