"""
One-time setup script.
Downloads required spaCy model and NLTK data.
Run:  python setup.py
"""
import subprocess
import sys


def run(cmd):
    print(f"\n>>> {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"WARNING: command exited with code {result.returncode}")


def main():
    print("=" * 60)
    print("SmartResume AI — Initial Setup")
    print("=" * 60)

    # Install requirements
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

    # Download spaCy English model
    print("\n>>> Downloading spaCy en_core_web_sm model...")
    run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])

    # Download NLTK data
    print("\n>>> Downloading NLTK data...")
    import nltk
    nltk.download("punkt", quiet=True)
    nltk.download("stopwords", quiet=True)
    nltk.download("averaged_perceptron_tagger", quiet=True)
    nltk.download("maxent_ne_chunker", quiet=True)
    nltk.download("words", quiet=True)
    print("NLTK data downloaded.")

    # Pre-download sentence transformer (optional — downloads on first use otherwise)
    print("\n>>> Pre-downloading Sentence Transformer model (all-MiniLM-L6-v2)...")
    try:
        from sentence_transformers import SentenceTransformer
        SentenceTransformer("all-MiniLM-L6-v2")
        print("Sentence Transformer model ready.")
    except Exception as e:
        print(f"WARNING: Could not pre-download Sentence Transformer: {e}")
        print("The model will be downloaded on first use when internet is available.")

    print("\n" + "=" * 60)
    print("Setup complete!")
    print("Run the application with:  python run.py")
    print("Then open:  http://localhost:5000")
    print("=" * 60)


if __name__ == "__main__":
    main()
