#to execute in cmd: C:\Python\python.exe ./modules/setup.py build

from cx_Freeze import setup, Executable


build_exe_options = {"packages": ["pandas", "numpy", "sys", "os", "yaml",
                                  "ctypes", "logging", "platform"],
                     "excludes": ["tkinter"],
                     "include_files": ["settings.yaml", "Errors/"]}


setup(
    name="Logger v2.1.3",
    version="2.1.3",
    options={"build_exe": build_exe_options},
    executables=[Executable("server.py")]
)

