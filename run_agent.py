#!/usr/bin/env python3
"""
CLI interface for SEBI Reference Extraction Agent

Usage:
    python run_agent.py <pdf_file> [--output <output_file>]
    python run_agent.py --batch <directory>
"""

import sys
import argparse
from pathlib import Path
from src.agent import SEBIReferenceAgent


def process_single_file(agent: SEBIReferenceAgent, pdf_path: str, output_path: str = None):
    """Process a single PDF file"""
    try:
        # Auto-generate output path if not provided
        if not output_path:
            pdf_name = Path(pdf_path).stem
            output_path = f"data/outputs/{pdf_name}_output.json"

        output = agent.process_circular(pdf_path, output_path)
        agent.print_summary(output)

        return True

    except Exception as e:
        print(f"\n❌ Error processing {pdf_path}:")
        print(f"   {str(e)}\n")
        return False


def process_batch(agent: SEBIReferenceAgent, directory: str):
    """Process all PDF files in a directory"""
    pdf_dir = Path(directory)

    if not pdf_dir.exists() or not pdf_dir.is_dir():
        print(f"❌ Directory not found: {directory}")
        return

    pdf_files = list(pdf_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"❌ No PDF files found in {directory}")
        return

    print(f"\n🚀 Found {len(pdf_files)} PDF files to process\n")

    success_count = 0
    failed_files = []

    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{i}/{len(pdf_files)}] Processing {pdf_file.name}...")

        output_path = f"data/outputs/{pdf_file.stem}_output.json"
        success = process_single_file(agent, str(pdf_file), output_path)

        if success:
            success_count += 1
        else:
            failed_files.append(pdf_file.name)

    # Summary
    print("\n" + "="*60)
    print("BATCH PROCESSING SUMMARY")
    print("="*60)
    print(f"Total files: {len(pdf_files)}")
    print(f"Successful: {success_count}")
    print(f"Failed: {len(failed_files)}")

    if failed_files:
        print(f"\nFailed files:")
        for fname in failed_files:
            print(f"  - {fname}")

    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="SEBI Reference Extraction Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process single file
  python run_agent.py data/sebi_circulars/1757430792935.pdf

  # Process with custom output path
  python run_agent.py data/sebi_circulars/1757430792935.pdf --output my_output.json

  # Process all PDFs in directory
  python run_agent.py --batch data/sebi_circulars/
        """
    )

    parser.add_argument(
        "pdf_file",
        nargs="?",
        help="Path to SEBI circular PDF file"
    )

    parser.add_argument(
        "--output", "-o",
        help="Output JSON file path (default: data/outputs/<filename>_output.json)"
    )

    parser.add_argument(
        "--batch", "-b",
        help="Process all PDF files in the specified directory"
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.pdf_file and not args.batch:
        parser.print_help()
        sys.exit(1)

    if args.pdf_file and args.batch:
        print("❌ Error: Cannot specify both pdf_file and --batch")
        sys.exit(1)

    # Initialize agent
    try:
        print("\n🚀 Initializing SEBI Reference Extraction Agent...")
        agent = SEBIReferenceAgent()
    except Exception as e:
        print(f"\n❌ Failed to initialize agent: {str(e)}")
        print("\nTroubleshooting:")
        print("  1. Make sure you've created .env file (copy from .env.example)")
        print("  2. Add your API key to .env")
        print("  3. Set MODEL_PROVIDER in .env (gemini-3-flash, gemini-3.1-pro, or claude-sonnet-3-5)\n")
        sys.exit(1)

    # Process files
    if args.batch:
        process_batch(agent, args.batch)
    else:
        success = process_single_file(agent, args.pdf_file, args.output)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
