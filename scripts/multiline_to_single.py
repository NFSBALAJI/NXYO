#!/usr/bin/env python3
"""
Script to convert multiline text to single line with proper escape sequences.
Converts actual newlines to \n and tabs to \t escape sequences.
"""

def multiline_to_single_line(text):
    """
    Convert multiline text to single line with escape sequences.
    
    Args:
        text (str): Input multiline text
        
    Returns:
        str: Single line text with \n and \t escape sequences
    """
    # Replace actual newlines with \n escape sequence
    single_line = text.replace('\n', '\\n')
    
    # Replace actual tabs with \t escape sequence
    single_line = single_line.replace('\t', '\\t')
    
    return single_line


def main():
    """Main function to handle user input and conversion."""
    print("Multiline to Single Line Converter")
    print("=" * 40)
    print("Enter your multiline text (press Ctrl+D on Unix/Mac or Ctrl+Z on Windows when done):")
    print()
    
    try:
        # Read multiline input
        lines = []
        while True:
            try:
                line = input()
                lines.append(line)
            except EOFError:
                break
        
        # Join all lines with newlines
        multiline_text = '\n'.join(lines)
        
        # Convert to single line
        single_line_text = multiline_to_single_line(multiline_text)
        
        print("\n" + "=" * 40)
        print("RESULT:")
        print("=" * 40)
        print(single_line_text)
        
        # Optional: Save to file
        save_option = input("\nDo you want to save the result to a file? (y/n): ").lower().strip()
        if save_option == 'y':
            filename = input("Enter filename (default: output.txt): ").strip()
            if not filename:
                filename = "output.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(single_line_text)
            print(f"Result saved to {filename}")
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == "__main__":
    main()
