"""
CSV processing utilities for the CSV Report Dashboard
"""

import pandas as pd
import os
from datetime import datetime


REQUIRED_COLUMNS = [
    'CONTAINER', 'SEAL #', 'CARRIER', 'MBL', 'MI', 'VESSEL', 'HB',
    'OUTER QUANTITY', 'PCS', 'WT_LBS', 'CNEE', 'FRL', 'FILE_NO',
    'DEST', 'VOLUME', 'VBOND#', 'TDF'
]


def validate_csv(file):
    """
    Validate that CSV has all required columns.
    Returns: (is_valid: bool, message: str, dataframe: DataFrame or None)
    """
    try:
        # Handle both file objects and paths
        if hasattr(file, 'read'):
            df = pd.read_csv(file)
        else:
            df = pd.read_csv(file)

        # Check if all required columns exist
        missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]

        if missing_columns:
            return False, f"Missing required columns: {', '.join(missing_columns)}", None

        if len(df) == 0:
            return False, "CSV file is empty", None

        return True, "CSV is valid", df

    except Exception as e:
        return False, f"Error reading CSV: {str(e)}", None


def parse_csv(file):
    """
    Load CSV file into pandas DataFrame.
    Returns: DataFrame or None
    """
    try:
        df = pd.read_csv(file)
        return df
    except Exception as e:
        print(f"Error parsing CSV: {str(e)}")
        return None


def clean_data(df):
    """
    Clean CSV data: trim whitespace, handle missing values, remove empty rows.
    Returns: cleaned DataFrame
    """
    df = df.copy()

    # Trim whitespace from string columns
    string_columns = df.select_dtypes(include='object').columns
    for col in string_columns:
        df[col] = df[col].str.strip() if df[col].dtype == 'object' else df[col]

    # Normalize HB column - convert scientific notation and floats to consistent integer string format
    # This is critical for comparison between uploads
    if 'HB' in df.columns:
        def normalize_hb(val):
            if pd.isna(val) or val == '' or str(val).strip() == '':
                return ''
            try:
                # Convert to float first (handles scientific notation like 6.17E+08)
                num = float(val)
                # Convert to integer (removes decimal places) then to string
                return str(int(num))
            except (ValueError, TypeError):
                # If conversion fails, just return the stripped string value
                return str(val).strip()
        
        df['HB'] = df['HB'].apply(normalize_hb)

    # Convert FRL column - keep as string for display
    # but mark empty/null values consistently
    if 'FRL' in df.columns:
        df['FRL'] = df['FRL'].fillna('').astype(str)
        df['FRL'] = df['FRL'].apply(lambda x: x.strip() if x else '')

    # Remove rows where all values are empty or None
    # Check if CONTAINER or HB is empty - these are key fields
    df = df.dropna(subset=['CONTAINER', 'HB'], how='all')

    # Also remove rows where CONTAINER is empty/None
    df = df[df['CONTAINER'].notna() & (df['CONTAINER'] != '') & (df['CONTAINER'].astype(str) != 'nan')]

    return df


def save_csv_file(source_file_path, upload_folder):
    """
    Save CSV file to uploads folder with timestamp.
    source_file_path: str - path to source CSV file
    upload_folder: str - destination folder path
    Returns: file_path (str) or None
    """
    try:
        import shutil

        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_name = os.path.basename(source_file_path).replace('.csv', '')
        new_filename = f"{timestamp}_{original_name}.csv"
        dest_file_path = os.path.join(upload_folder, new_filename)

        # Copy file
        shutil.copy2(source_file_path, dest_file_path)

        return dest_file_path

    except Exception as e:
        print(f"Error saving CSV file: {str(e)}")
        return None


def get_column_mapping():
    """
    Map CSV column names to database column names (convert special chars).
    Returns: dict mapping
    """
    return {
        'CONTAINER': 'container',
        'SEAL #': 'seal_number',
        'CARRIER': 'carrier',
        'MBL': 'mbl',
        'MI': 'mi',
        'VESSEL': 'vessel',
        'HB': 'hb',
        'OUTER QUANTITY': 'outer_quantity',
        'PCS': 'pcs',
        'WT_LBS': 'wt_lbs',
        'CNEE': 'cnee',
        'FRL': 'frl',
        'FILE_NO': 'file_no',
        'DEST': 'dest',
        'VOLUME': 'volume',
        'VBOND#': 'vbond',
        'TDF': 'tdf'
    }
