"""Simple entry point for running the DSR Template Population System.

This script checks prerequisites and launches the main application.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def check_prerequisites() -> bool:
    """Check if all prerequisites are met.

    Returns:
        True if all checks pass, False otherwise.
    """
    print("Checking prerequisites...")

    # Check if .env file exists
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ ERROR: .env file not found")
        print("   Please copy env.example to .env and add your OPENAI_API_KEY")
        return False
    print("✓ .env file found")

    # Load environment variables
    load_dotenv()

    # Check for OpenAI API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ ERROR: OPENAI_API_KEY not set in .env file")
        return False
    if api_key == "your-key-here":
        print("❌ ERROR: Please replace 'your-key-here' with your actual OpenAI API key")
        return False
    print("✓ OPENAI_API_KEY found")

    # Check if required directories exist
    required_dirs = [
        "data/source_documents",
        "data/templates",
        "src/ingestion",
        "src/population"
    ]

    for dir_path in required_dirs:
        if not Path(dir_path).exists():
            print(f"❌ ERROR: Required directory not found: {dir_path}")
            return False
    print("✓ All required directories found")

    # Check if template file exists
    template_file = Path("data/templates/dsr_template.json")
    if not template_file.exists():
        print("❌ ERROR: Template file not found: data/templates/dsr_template.json")
        print("   Please create the DSR template schema")
        return False
    print("✓ Template file found")

    # Check if source documents exist
    source_dir = Path("data/source_documents")
    source_files = list(source_dir.rglob("*"))
    source_files = [
        f for f in source_files
        if f.is_file() and f.suffix.lower() in ['.xlsx', '.xls', '.pdf']
    ]
    if not source_files:
        print("⚠️  WARNING: No Excel or PDF files found in data/source_documents/")
        print("   You may need to add source documents before running")
    else:
        print(f"✓ Found {len(source_files)} source documents")

    print("\nAll prerequisites met!")
    return True


def main():
    """Main entry point."""
    print("="*60)
    print("DSR Template Population System - Launcher")
    print("="*60)
    print()

    # Check prerequisites
    if not check_prerequisites():
        print("\n❌ Prerequisites check failed. Please fix the issues above.")
        sys.exit(1)

    print("\n" + "="*60)
    print("Starting DSR Template Population System...")
    print("="*60)
    print()

    # Import and run main
    try:
        from src.main import main as run_main
        run_main()
    except ImportError as e:
        print(f"❌ ERROR: Failed to import main module: {str(e)}")
        print("   Make sure all dependencies are installed:")
        print("   pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: Application failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()

