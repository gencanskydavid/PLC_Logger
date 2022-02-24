#to execute in cmd: C:\Python\python.exe ./modules/setup.py build

from cx_Freeze import setup, Executable


build_exe_options = {"packages": ["pandas", "numpy", "sys", "os", "yaml"],
                     "excludes": ["tkinter"],
                     "include_files": ["settings.yaml", "modules"]}


setup(
    name="Logger v2.0.1",
    version="2.0.1",
    options={"build_exe": build_exe_options},
    executables=[Executable("server.py")]
)

