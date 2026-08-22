import shutil
import sys

REQUIRED_TOOLS = ["git", "make", "g++", "flex", "bison", "makeinfo", "msiextract"]

def doctor() -> None:
    missing = [t for t in REQUIRED_TOOLS if shutil.which(t) is None]
    if missing:
        print("Missing required tools:")
        for t in missing:
            print(f"  - {t}")
        sys.exit(1)
    print("All required tools found:")
    for t in REQUIRED_TOOLS:
        print(f"  - {t}: {shutil.which(t)}")