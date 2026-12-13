import os
import sys
import shutil

print("=== CHECKING CLI PATHS ===")
for cmd in ["blender", "makehuman", "vroid", "vroidstudio"]:
    p = shutil.which(cmd)
    print(f"{cmd} in PATH:", p)

print("\n=== CHECKING COMMON DIRECTORIES ===")
common_paths = [
    r"C:\Program Files\Blender Foundation",
    r"C:\Program Files\Blender",
    r"C:\Program Files (x86)\Blender Foundation",
    r"C:\Program Files\MakeHuman",
    r"C:\Program Files\makehuman-community",
    r"C:\Program Files (x86)\MakeHuman",
    r"C:\Program Files\VRoid",
    r"C:\Program Files\VRoid Studio",
    r"C:\Program Files (x86)\Steam\steamapps\common\VRoid Studio",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\vroid-studio"),
    os.path.expandvars(r"%LOCALAPPDATA%\VRoidStudio"),
    os.path.expandvars(r"%APPDATA%\MakeHuman"),
]

for cp in common_paths:
    print(cp, "->", "EXISTS" if os.path.exists(cp) else "NOT FOUND")

print("\n=== CHECKING PYTHON 3D PACKAGES ===")
for pkg in ["numpy", "PIL", "scipy", "trimesh", "pygltflib", "moderngl", "pygame"]:
    try:
        mod = __import__(pkg)
        file_path = getattr(mod, "__file__", "builtin")
        print(f"{pkg}: INSTALLED -> {file_path}")
    except ImportError:
        print(f"{pkg}: NOT INSTALLED")
