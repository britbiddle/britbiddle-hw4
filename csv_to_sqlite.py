
#!/usr/bin/env python3
"""
CSV to SQLite Converter

This script converts CSV files to SQLite databases.
It accepts two command line arguments:
1. The name of the SQLite database file
2. The name of the CSV file

Usage: python csv_to_sqlite.py <database_name> <csv_file>
"""

import csv
import sqlite3
import sys
import os


def create_table_from_csv(cursor, csv_file):
    """
    Create a SQLite table based on CSV headers.
    Returns the table name and column names.
    """
    with open(csv_file, 'r', newline='', encoding='utf-8-sig') as file:
        # Read the first row to get headers
        reader = csv.reader(file)
        headers = next(reader)
        
        # Clean headers to ensure they're valid SQL column names
        # Remove any whitespace and replace spaces with underscores
        clean_headers = []
        for header in headers:
            clean_header = header.strip().replace(' ', '_')
            # Ensure it starts with a letter or underscore
            if not clean_header[0].isalpha() and clean_header[0] != '_':
                clean_header = '_' + clean_header
            clean_headers.append(clean_header)
        
        # Create table with TEXT columns for all fields
        # We'll use TEXT for simplicity, but could be enhanced to detect data types
        column_definitions = ', '.join([f'"{col}" TEXT' for col in clean_headers])
        create_table_sql = f'CREATE TABLE IF NOT EXISTS data ({column_definitions})'
        
        cursor.execute(create_table_sql)
        
        return clean_headers


def insert_csv_data(cursor, csv_file, headers):
    """
    Insert CSV data into the SQLite table.
    """
    with open(csv_file, 'r', newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        
        # Prepare insert statement
        placeholders = ', '.join(['?' for _ in headers])
        column_names = ', '.join([f'"{h}"' for h in headers])
        insert_sql = f'INSERT INTO data ({column_names}) VALUES ({placeholders})'
        
        # Insert all rows
        for row in reader:
            # Convert row to list in the same order as headers
            values = [row.get(header, '') for header in headers]
            cursor.execute(insert_sql, values)


def main():
    """
    Main function to handle command line arguments and coordinate the conversion.
    """
    if len(sys.argv) != 3:
        print("Usage: python csv_to_sqlite.py <database_name> <csv_file>")
        print("Example: python csv_to_sqlite.py data.db input.csv")
        sys.exit(1)
    
    database_name = sys.argv[1]
    csv_file = sys.argv[2]
    
    # Check if CSV file exists
    if not os.path.exists(csv_file):
        print(f"Error: CSV file '{csv_file}' not found.")
        sys.exit(1)
    
    try:
        # Connect to SQLite database
        conn = sqlite3.connect(database_name)
        cursor = conn.cursor()
        
        # Create table from CSV headers
        print(f"Reading CSV file: {csv_file}")
        headers = create_table_from_csv(cursor, csv_file)
        print(f"Created table with columns: {', '.join(headers)}")
        
        # Insert CSV data
        print("Inserting data...")
        insert_csv_data(cursor, csv_file, headers)
        
        # Commit changes and close connection
        conn.commit()
        conn.close()
        
        print(f"Successfully converted '{csv_file}' to SQLite database '{database_name}'")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
