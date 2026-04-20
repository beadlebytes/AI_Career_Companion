import sys
import os

try:
    import pypandoc
except ImportError:
    print("Error: pypandoc not found. Please run 'pip install pypandoc'.")
    print("You may also need to install pandoc: https://pandoc.org/installing.html")
    sys.exit(1)

def convert_md_to_docx(md_file):
    if not os.path.exists(md_file):
        print(f"Error: File '{md_file}' not found.")
        return

    docx_file = md_file.replace(".md", ".docx")
    
    try:
        output = pypandoc.convert_file(md_file, 'docx', outputfile=docx_file)
        print(f"✅ Successfully converted: {docx_file}")
    except Exception as e:
        print(f"❌ Conversion failed: {str(e)}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python convert-resume.py path/to/resume.md")
    else:
        convert_md_to_docx(sys.argv[1])
