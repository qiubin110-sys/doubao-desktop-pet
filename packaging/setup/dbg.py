import zipfile, tempfile, os
p = r"D:\Doubao\桌宠\packaging\release\DoubaoPet-1.0.0-win-x64.zip"
tmp = tempfile.mkdtemp()
with zipfile.ZipFile(p) as zf:
    zf.extractall(tmp)
print("tmp:", tmp)
print(os.listdir(tmp))
print("exe exists:", os.path.exists(os.path.join(tmp, "DoubaoPet.exe")))
print("internal count:", len(os.listdir(os.path.join(tmp, "_internal"))))
