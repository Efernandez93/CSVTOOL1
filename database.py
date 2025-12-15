"""
SQLite database operations for the CSV Report Dashboard
"""

import sqlite3
import os
from datetime import datetime
from utils import get_column_mapping


class Database:
    def __init__(self, db_path='data/reports.db'):
        self.db_path = db_path
        self._ensure_data_folder()
        self.init_database()

    def _ensure_data_folder(self):
        """Create data folder if it doesn't exist"""
        folder = os.path.dirname(self.db_path)
        if folder and not os.path.exists(folder):
            os.makedirs(folder)

    def _get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        return conn

    def init_database(self):
        """Initialize database tables if they don't exist"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Create uploads table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                upload_date DATETIME NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                row_count INTEGER NOT NULL
            )
        ''')

        # Create report_data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS report_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                upload_id INTEGER NOT NULL,
                container TEXT,
                seal_number TEXT,
                carrier TEXT,
                mbl TEXT,
                mi TEXT,
                vessel TEXT,
                hb TEXT,
                outer_quantity TEXT,
                pcs TEXT,
                wt_lbs TEXT,
                cnee TEXT,
                frl TEXT,
                file_no TEXT,
                dest TEXT,
                volume TEXT,
                vbond TEXT,
                tdf TEXT,
                FOREIGN KEY (upload_id) REFERENCES uploads (id)
            )
        ''')

        # Create indexes for faster queries
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_upload_id ON report_data(upload_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_hb ON report_data(hb)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_upload_date ON uploads(upload_date)')

        # Create master_list table - consolidated data that never removes items
        # HB is the unique key - items are only added or updated, never removed
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS master_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                container TEXT,
                seal_number TEXT,
                carrier TEXT,
                mbl TEXT,
                mi TEXT,
                vessel TEXT,
                hb TEXT UNIQUE,
                outer_quantity TEXT,
                pcs TEXT,
                wt_lbs TEXT,
                cnee TEXT,
                frl TEXT,
                file_no TEXT,
                dest TEXT,
                volume TEXT,
                vbond TEXT,
                tdf TEXT,
                first_seen_upload_id INTEGER,
                last_updated_upload_id INTEGER,
                last_update_reason TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create index for master_list HB lookups
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_master_hb ON master_list(hb)')

        # Add last_update_reason column if it doesn't exist (for existing databases)
        try:
            cursor.execute('ALTER TABLE master_list ADD COLUMN last_update_reason TEXT')
        except:
            pass  # Column already exists

        # Create removed_items_history table - tracks all items ever removed from uploads
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS removed_items_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hb TEXT,
                container TEXT,
                seal_number TEXT,
                carrier TEXT,
                mbl TEXT,
                mi TEXT,
                vessel TEXT,
                outer_quantity TEXT,
                pcs TEXT,
                wt_lbs TEXT,
                cnee TEXT,
                frl TEXT,
                file_no TEXT,
                dest TEXT,
                volume TEXT,
                vbond TEXT,
                tdf TEXT,
                last_seen_upload_id INTEGER,
                removed_at_upload_id INTEGER,
                last_seen_date DATETIME,
                removed_at_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (last_seen_upload_id) REFERENCES uploads (id),
                FOREIGN KEY (removed_at_upload_id) REFERENCES uploads (id)
            )
        ''')

        # Create index for removed_items_history lookups
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_removed_hb ON removed_items_history(hb)')

        conn.commit()
        conn.close()

    def save_upload(self, filename, file_path, row_count):
        """
        Save upload record to database.
        Returns: upload_id (int) or None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO uploads (upload_date, filename, file_path, row_count)
                VALUES (?, ?, ?, ?)
            ''', (datetime.now(), filename, file_path, row_count))

            upload_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return upload_id

        except Exception as e:
            print(f"Error saving upload: {str(e)}")
            return None

    def save_report_data(self, upload_id, dataframe):
        """
        Bulk insert CSV data into report_data table.
        Returns: number of rows inserted or None
        """
        try:
            mapping = get_column_mapping()
            conn = self._get_connection()
            cursor = conn.cursor()

            # Rename columns to match database schema
            df = dataframe.copy()
            df = df.rename(columns=mapping)

            # Prepare data for insertion
            rows_to_insert = []
            for _, row in df.iterrows():
                values = [upload_id]  # First column is upload_id
                for col in mapping.values():
                    values.append(row.get(col, None))
                rows_to_insert.append(tuple(values))

            # Insert all rows
            cursor.executemany('''
                INSERT INTO report_data (
                    upload_id, container, seal_number, carrier, mbl, mi, vessel,
                    hb, outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                    volume, vbond, tdf
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', rows_to_insert)

            conn.commit()
            conn.close()

            return len(rows_to_insert)

        except Exception as e:
            print(f"Error saving report data: {str(e)}")
            return None

    def get_all_uploads(self):
        """
        Get all uploads ordered by date descending (most recent first).
        Returns: list of tuples (id, upload_date, filename, row_count)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, upload_date, filename, row_count
                FROM uploads
                ORDER BY upload_date DESC
            ''')

            uploads = cursor.fetchall()
            conn.close()

            return uploads

        except Exception as e:
            print(f"Error getting uploads: {str(e)}")
            return []

    def delete_upload(self, upload_id):
        """
        Delete an upload and its associated report data.
        Returns: True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Delete report data first (foreign key constraint)
            cursor.execute('DELETE FROM report_data WHERE upload_id = ?', (upload_id,))
            
            # Delete the upload record
            cursor.execute('DELETE FROM uploads WHERE id = ?', (upload_id,))

            conn.commit()
            conn.close()

            return True

        except Exception as e:
            print(f"Error deleting upload: {str(e)}")
            return False

    def get_latest_upload_id(self):
        """
        Get the ID of the most recent upload.
        Returns: upload_id (int) or None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id FROM uploads
                ORDER BY upload_date DESC
                LIMIT 1
            ''')

            result = cursor.fetchone()
            conn.close()

            return result[0] if result else None

        except Exception as e:
            print(f"Error getting latest upload ID: {str(e)}")
            return None

    def get_report_data(self, upload_id):
        """
        Get all rows for a specific upload.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()

            query = '''
                SELECT
                    container, seal_number, carrier, mbl, mi, vessel, hb,
                    outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                    volume, vbond, tdf
                FROM report_data
                WHERE upload_id = ?
                ORDER BY id
            '''

            df = pd.read_sql_query(query, conn, params=(upload_id,))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting report data: {str(e)}")
            return None

    def get_metrics(self, upload_id):
        """
        Calculate dashboard metrics for an upload.
        Returns: dict with metrics
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Total rows
            cursor.execute(
                'SELECT COUNT(*) FROM report_data WHERE upload_id = ?',
                (upload_id,)
            )
            total_rows = cursor.fetchone()[0]

            # Items WITH FRL date (non-empty FRL)
            cursor.execute(
                "SELECT COUNT(*) FROM report_data WHERE upload_id = ? AND frl IS NOT NULL AND frl != ''",
                (upload_id,)
            )
            with_frl = cursor.fetchone()[0]

            # Items WITHOUT FRL date (empty/null FRL)
            cursor.execute(
                "SELECT COUNT(*) FROM report_data WHERE upload_id = ? AND (frl IS NULL OR frl = '')",
                (upload_id,)
            )
            without_frl = cursor.fetchone()[0]

            conn.close()

            return {
                'total_rows': total_rows,
                'with_frl': with_frl,
                'without_frl': without_frl
            }

        except Exception as e:
            print(f"Error calculating metrics: {str(e)}")
            return {'total_rows': 0, 'with_frl': 0, 'without_frl': 0}

    def detect_new_items(self, current_upload_id):
        """
        Find HB values that are NEW in current upload (don't exist in previous).
        Returns: int (count of new items)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload, all items are "new"
                cursor.execute(
                    'SELECT COUNT(*) FROM report_data WHERE upload_id = ?',
                    (current_upload_id,)
                )
                count = cursor.fetchone()[0]
                conn.close()
                return count

            prev_upload_id = prev_result[0]

            # Find HB values in current but not in previous using LEFT JOIN
            # This is more reliable than NOT IN for handling NULL/empty values
            cursor.execute('''
                SELECT COUNT(*) FROM (
                    SELECT DISTINCT c.hb
                    FROM report_data c
                    LEFT JOIN report_data p ON c.hb = p.hb AND p.upload_id = ?
                    WHERE c.upload_id = ?
                    AND c.hb IS NOT NULL
                    AND TRIM(c.hb) != ''
                    AND p.hb IS NULL
                )
            ''', (prev_upload_id, current_upload_id))

            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error detecting new items: {str(e)}")
            return 0

    def detect_removed_items(self, current_upload_id):
        """
        Find HB values that WERE in previous upload but are NOT in current.
        Returns: int (count of removed items)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload, nothing was removed
                conn.close()
                return 0

            prev_upload_id = prev_result[0]

            # Find HB values in previous but not in current using LEFT JOIN
            # This is more reliable than NOT IN for handling NULL/empty values
            cursor.execute('''
                SELECT COUNT(*) FROM (
                    SELECT DISTINCT p.hb
                    FROM report_data p
                    LEFT JOIN report_data c ON p.hb = c.hb AND c.upload_id = ?
                    WHERE p.upload_id = ?
                    AND p.hb IS NOT NULL
                    AND TRIM(p.hb) != ''
                    AND c.hb IS NULL
                )
            ''', (current_upload_id, prev_upload_id))

            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error detecting removed items: {str(e)}")
            return 0

    def get_removed_items_data(self, current_upload_id):
        """
        Get rows with REMOVED HB values (that were in previous but not in current).
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload to compare
                conn.close()
                return None

            prev_upload_id = prev_result[0]

            # Use LEFT JOIN to find items in previous but not in current
            query = '''
                SELECT
                    p.container, p.seal_number, p.carrier, p.mbl, p.mi, p.vessel, p.hb,
                    p.outer_quantity, p.pcs, p.wt_lbs, p.cnee, p.frl, p.file_no, p.dest,
                    p.volume, p.vbond, p.tdf
                FROM report_data p
                LEFT JOIN report_data c ON p.hb = c.hb AND c.upload_id = ?
                WHERE p.upload_id = ?
                AND p.hb IS NOT NULL
                AND TRIM(p.hb) != ''
                AND c.hb IS NULL
                ORDER BY p.id
            '''

            df = pd.read_sql_query(query, conn, params=(current_upload_id, prev_upload_id))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting removed items data: {str(e)}")
            return None

    def get_new_items_data(self, current_upload_id):
        """
        Get rows with NEW HB values.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload, return all rows
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM report_data
                    WHERE upload_id = ?
                    ORDER BY id
                '''
                df = pd.read_sql_query(query, conn, params=(current_upload_id,))
            else:
                prev_upload_id = prev_result[0]
                # Use LEFT JOIN to find items in current but not in previous
                query = '''
                    SELECT
                        c.container, c.seal_number, c.carrier, c.mbl, c.mi, c.vessel, c.hb,
                        c.outer_quantity, c.pcs, c.wt_lbs, c.cnee, c.frl, c.file_no, c.dest,
                        c.volume, c.vbond, c.tdf
                    FROM report_data c
                    LEFT JOIN report_data p ON c.hb = p.hb AND p.upload_id = ?
                    WHERE c.upload_id = ?
                    AND c.hb IS NOT NULL
                    AND TRIM(c.hb) != ''
                    AND p.hb IS NULL
                    ORDER BY c.id
                '''
                df = pd.read_sql_query(query, conn, params=(prev_upload_id, current_upload_id))

            conn.close()
            return df

        except Exception as e:
            print(f"Error getting new items data: {str(e)}")
            return None

    def detect_new_frl_dates(self, current_upload_id):
        """
        Find items that newly received FRL dates (had empty, now have value).
        Returns: int (count)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload to compare
                conn.close()
                return 0

            prev_upload_id = prev_result[0]

            # Find HB values where previous had no FRL but current has FRL
            cursor.execute('''
                SELECT COUNT(DISTINCT c.hb)
                FROM report_data c
                INNER JOIN report_data p ON c.hb = p.hb
                WHERE c.upload_id = ?
                AND p.upload_id = ?
                AND (p.frl IS NULL OR p.frl = '')
                AND c.frl IS NOT NULL
                AND c.frl != ''
            ''', (current_upload_id, prev_upload_id))

            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error detecting new FRL dates: {str(e)}")
            return 0

    def get_new_frl_dates_data(self, current_upload_id):
        """
        Get rows with newly received FRL dates.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload to compare
                conn.close()
                return None

            prev_upload_id = prev_result[0]

            query = '''
                SELECT
                    c.container, c.seal_number, c.carrier, c.mbl, c.mi, c.vessel, c.hb,
                    c.outer_quantity, c.pcs, c.wt_lbs, c.cnee, c.frl, c.file_no, c.dest,
                    c.volume, c.vbond, c.tdf
                FROM report_data c
                INNER JOIN report_data p ON c.hb = p.hb
                WHERE c.upload_id = ?
                AND p.upload_id = ?
                AND (p.frl IS NULL OR p.frl = '')
                AND c.frl IS NOT NULL
                AND c.frl != ''
                ORDER BY c.id
            '''

            df = pd.read_sql_query(query, conn, params=(current_upload_id, prev_upload_id))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting new FRL dates data: {str(e)}")
            return None

    def get_filtered_data(self, upload_id, filter_type):
        """
        Get filtered data based on filter type.
        filter_type can be: 'all', 'with_frl', 'without_frl'
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()

            if filter_type == 'with_frl':
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM report_data
                    WHERE upload_id = ? AND frl IS NOT NULL AND frl != ''
                    ORDER BY id
                '''
            elif filter_type == 'without_frl':
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM report_data
                    WHERE upload_id = ? AND (frl IS NULL OR frl = '')
                    ORDER BY id
                '''
            else:  # 'all'
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM report_data
                    WHERE upload_id = ?
                    ORDER BY id
                '''

            df = pd.read_sql_query(query, conn, params=(upload_id,))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting filtered data: {str(e)}")
            return None

    # ===== MASTER LIST METHODS =====

    def update_master_list(self, upload_id, dataframe):
        """
        Update the master list with new data from an upload.
        - New HB values are inserted
        - Existing HB values are updated with latest data (FRL, TDF, VBOND, etc.)
        - Items are NEVER removed from the master list
        Returns: tuple (items_added, items_updated)
        """
        try:
            from datetime import datetime
            mapping = get_column_mapping()
            conn = self._get_connection()
            cursor = conn.cursor()

            # Rename columns to match database schema
            df = dataframe.copy()
            df = df.rename(columns=mapping)

            items_added = 0
            items_updated = 0

            # Helper function to normalize values (handle None, NaN, 'nan', 'None', empty strings)
            def normalize_value(val):
                if val is None:
                    return ''
                str_val = str(val).strip()
                # Check for pandas NaN values and other empty representations
                if str_val.lower() in ('nan', 'none', 'nat', ''):
                    return ''
                return str_val

            for _, row in df.iterrows():
                hb_value = row.get('hb', None)
                if hb_value is None or str(hb_value).strip() == '':
                    continue  # Skip rows without HB

                # Check if HB already exists in master list
                cursor.execute('SELECT id, frl, tdf, vbond FROM master_list WHERE hb = ?', (str(hb_value),))
                existing = cursor.fetchone()

                # Get values from current row
                container = row.get('container', None)
                seal_number = row.get('seal_number', None)
                carrier = row.get('carrier', None)
                mbl = row.get('mbl', None)
                mi = row.get('mi', None)
                vessel = row.get('vessel', None)
                outer_quantity = row.get('outer_quantity', None)
                pcs = row.get('pcs', None)
                wt_lbs = row.get('wt_lbs', None)
                cnee = row.get('cnee', None)
                frl = row.get('frl', None)
                file_no = row.get('file_no', None)
                dest = row.get('dest', None)
                volume = row.get('volume', None)
                vbond = row.get('vbond', None)
                tdf = row.get('tdf', None)

                # Normalize FRL, TDF, VBOND values from the upload
                normalized_frl = normalize_value(frl)
                normalized_tdf = normalize_value(tdf)
                normalized_vbond = normalize_value(vbond)

                if existing:
                    # Normalize EXISTING values from database (they might be 'nan' strings!)
                    existing_frl = normalize_value(existing[1])
                    existing_tdf = normalize_value(existing[2])
                    existing_vbond = normalize_value(existing[3])

                    # Check if there's an actual change to FRL, TDF, or VBOND
                    # A change occurs when: new value is not empty AND (existing was empty OR new is different)
                    frl_changed = normalized_frl != '' and (existing_frl == '' or normalized_frl != existing_frl)
                    tdf_changed = normalized_tdf != '' and (existing_tdf == '' or normalized_tdf != existing_tdf)
                    vbond_changed = normalized_vbond != '' and (existing_vbond == '' or normalized_vbond != existing_vbond)

                    has_actual_change = frl_changed or tdf_changed or vbond_changed

                    # Use new value if not empty, otherwise keep existing
                    final_frl = normalized_frl if normalized_frl != '' else existing_frl
                    final_tdf = normalized_tdf if normalized_tdf != '' else existing_tdf
                    final_vbond = normalized_vbond if normalized_vbond != '' else existing_vbond

                    # Build the update reason string
                    reasons = []
                    if frl_changed:
                        reasons.append('FRL')
                    if tdf_changed:
                        reasons.append('TDF')
                    if vbond_changed:
                        reasons.append('VBOND')
                    update_reason = ', '.join(reasons) if reasons else None

                    # Only update last_updated_upload_id if there was an actual change
                    if has_actual_change:
                        cursor.execute('''
                            UPDATE master_list SET
                                container = COALESCE(?, container),
                                seal_number = COALESCE(?, seal_number),
                                carrier = COALESCE(?, carrier),
                                mbl = COALESCE(?, mbl),
                                mi = COALESCE(?, mi),
                                vessel = COALESCE(?, vessel),
                                outer_quantity = COALESCE(?, outer_quantity),
                                pcs = COALESCE(?, pcs),
                                wt_lbs = COALESCE(?, wt_lbs),
                                cnee = COALESCE(?, cnee),
                                frl = ?,
                                file_no = COALESCE(?, file_no),
                                dest = COALESCE(?, dest),
                                volume = COALESCE(?, volume),
                                vbond = ?,
                                tdf = ?,
                                last_updated_upload_id = ?,
                                last_update_reason = ?,
                                updated_at = ?
                            WHERE hb = ?
                        ''', (container, seal_number, carrier, mbl, mi, vessel,
                              outer_quantity, pcs, wt_lbs, cnee, final_frl, file_no,
                              dest, volume, final_vbond, final_tdf, upload_id,
                              update_reason, datetime.now(), str(hb_value)))
                        items_updated += 1
                    else:
                        # Still update non-key fields but DON'T update last_updated_upload_id
                        cursor.execute('''
                            UPDATE master_list SET
                                container = COALESCE(?, container),
                                seal_number = COALESCE(?, seal_number),
                                carrier = COALESCE(?, carrier),
                                mbl = COALESCE(?, mbl),
                                mi = COALESCE(?, mi),
                                vessel = COALESCE(?, vessel),
                                outer_quantity = COALESCE(?, outer_quantity),
                                pcs = COALESCE(?, pcs),
                                wt_lbs = COALESCE(?, wt_lbs),
                                cnee = COALESCE(?, cnee),
                                frl = ?,
                                file_no = COALESCE(?, file_no),
                                dest = COALESCE(?, dest),
                                volume = COALESCE(?, volume),
                                vbond = ?,
                                tdf = ?
                            WHERE hb = ?
                        ''', (container, seal_number, carrier, mbl, mi, vessel,
                              outer_quantity, pcs, wt_lbs, cnee, final_frl, file_no,
                              dest, volume, final_vbond, final_tdf, str(hb_value)))
                else:
                    # Insert new record - use normalized values for FRL/TDF/VBOND
                    cursor.execute('''
                        INSERT INTO master_list (
                            container, seal_number, carrier, mbl, mi, vessel, hb,
                            outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                            volume, vbond, tdf, first_seen_upload_id, last_updated_upload_id,
                            last_update_reason
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (container, seal_number, carrier, mbl, mi, vessel, str(hb_value),
                          outer_quantity, pcs, wt_lbs, cnee, normalized_frl, file_no, dest,
                          volume, normalized_vbond, normalized_tdf, upload_id, upload_id, 'NEW'))
                    items_added += 1

            conn.commit()
            conn.close()

            return (items_added, items_updated)

        except Exception as e:
            print(f"Error updating master list: {str(e)}")
            return (0, 0)

    def get_master_list_data(self):
        """
        Get all data from the master list.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()

            query = '''
                SELECT
                    container, seal_number, carrier, mbl, mi, vessel, hb,
                    outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                    volume, vbond, tdf
                FROM master_list
                ORDER BY id
            '''

            df = pd.read_sql_query(query, conn)
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting master list data: {str(e)}")
            return None

    def get_master_list_metrics(self):
        """
        Calculate metrics for the master list.
        Returns: dict with metrics
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Total rows
            cursor.execute('SELECT COUNT(*) FROM master_list')
            total_rows = cursor.fetchone()[0]

            # Items WITH FRL date (non-empty FRL)
            cursor.execute(
                "SELECT COUNT(*) FROM master_list WHERE frl IS NOT NULL AND frl != ''"
            )
            with_frl = cursor.fetchone()[0]

            # Items WITHOUT FRL date (empty/null FRL)
            cursor.execute(
                "SELECT COUNT(*) FROM master_list WHERE frl IS NULL OR frl = ''"
            )
            without_frl = cursor.fetchone()[0]

            conn.close()

            return {
                'total_rows': total_rows,
                'with_frl': with_frl,
                'without_frl': without_frl
            }

        except Exception as e:
            print(f"Error calculating master list metrics: {str(e)}")
            return {'total_rows': 0, 'with_frl': 0, 'without_frl': 0}

    def get_master_list_filtered_data(self, filter_type):
        """
        Get filtered data from master list.
        filter_type can be: 'all', 'with_frl', 'without_frl'
        Returns: DataFrame
        """
        try:
            import pandas as pd

            conn = self._get_connection()

            if filter_type == 'with_frl':
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM master_list
                    WHERE frl IS NOT NULL AND frl != ''
                    ORDER BY id
                '''
            elif filter_type == 'without_frl':
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM master_list
                    WHERE frl IS NULL OR frl = ''
                    ORDER BY id
                '''
            else:  # 'all'
                query = '''
                    SELECT
                        container, seal_number, carrier, mbl, mi, vessel, hb,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf
                    FROM master_list
                    ORDER BY id
                '''

            df = pd.read_sql_query(query, conn)
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting master list filtered data: {str(e)}")
            return None

    def get_master_list_new_items_count(self):
        """
        Count items that were added to master list from the latest upload.
        Returns: int
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get latest upload ID
            latest_id = self.get_latest_upload_id()
            if not latest_id:
                conn.close()
                return 0

            cursor.execute(
                'SELECT COUNT(*) FROM master_list WHERE first_seen_upload_id = ?',
                (latest_id,)
            )
            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error counting master list new items: {str(e)}")
            return 0

    def get_master_list_new_items_data(self):
        """
        Get items that were added to master list from the latest upload.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            latest_id = self.get_latest_upload_id()
            if not latest_id:
                return None

            conn = self._get_connection()

            query = '''
                SELECT
                    container, seal_number, carrier, mbl, mi, vessel, hb,
                    outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                    volume, vbond, tdf
                FROM master_list
                WHERE first_seen_upload_id = ?
                ORDER BY id
            '''

            df = pd.read_sql_query(query, conn, params=(latest_id,))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting master list new items data: {str(e)}")
            return None

    def get_master_list_new_frl_count(self):
        """
        Count items in master list that received FRL dates from the latest upload.
        These are items where the FRL was empty before but now has a value, 
        and the last update was from the latest upload.
        Returns: int
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get latest upload ID
            latest_id = self.get_latest_upload_id()
            if not latest_id:
                conn.close()
                return 0

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (latest_id,))
            prev_result = cursor.fetchone()

            if not prev_result:
                conn.close()
                return 0

            prev_upload_id = prev_result[0]

            # Find items where:
            # 1. They existed in the previous upload without FRL
            # 2. They now have FRL in the current upload
            # Note: Handle 'nan' strings which can come from pandas NaN values
            cursor.execute('''
                SELECT COUNT(DISTINCT c.hb)
                FROM report_data c
                INNER JOIN report_data p ON c.hb = p.hb
                WHERE c.upload_id = ?
                AND p.upload_id = ?
                AND (p.frl IS NULL OR p.frl = '' OR LOWER(p.frl) = 'nan' OR LOWER(p.frl) = 'none')
                AND c.frl IS NOT NULL
                AND c.frl != ''
                AND LOWER(c.frl) != 'nan'
                AND LOWER(c.frl) != 'none'
            ''', (latest_id, prev_upload_id))

            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error counting master list new FRL: {str(e)}")
            return 0

    def get_master_list_new_frl_data(self):
        """
        Get items in master list that received FRL dates from the latest upload.
        Returns: DataFrame
        """
        try:
            import pandas as pd

            latest_id = self.get_latest_upload_id()
            if not latest_id:
                return None

            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (latest_id,))
            prev_result = cursor.fetchone()

            if not prev_result:
                conn.close()
                return None

            prev_upload_id = prev_result[0]

            # Get items that newly received FRL in latest upload
            # Note: Handle 'nan' strings which can come from pandas NaN values
            query = '''
                SELECT
                    m.container, m.seal_number, m.carrier, m.mbl, m.mi, m.vessel, m.hb,
                    m.outer_quantity, m.pcs, m.wt_lbs, m.cnee, m.frl, m.file_no, m.dest,
                    m.volume, m.vbond, m.tdf
                FROM master_list m
                INNER JOIN report_data c ON m.hb = c.hb
                INNER JOIN report_data p ON m.hb = p.hb
                WHERE c.upload_id = ?
                AND p.upload_id = ?
                AND (p.frl IS NULL OR p.frl = '' OR LOWER(p.frl) = 'nan' OR LOWER(p.frl) = 'none')
                AND c.frl IS NOT NULL
                AND c.frl != ''
                AND LOWER(c.frl) != 'nan'
                AND LOWER(c.frl) != 'none'
                ORDER BY m.id
            '''

            df = pd.read_sql_query(query, conn, params=(latest_id, prev_upload_id))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting master list new FRL data: {str(e)}")
            return None

    def rebuild_master_list(self):
        """
        Rebuild the entire master list from all uploads in chronological order.
        This is useful for fixing data or after schema changes.
        Returns: tuple (total_items, success)
        """
        try:
            import pandas as pd

            conn = self._get_connection()
            cursor = conn.cursor()

            # Clear existing master list
            cursor.execute('DELETE FROM master_list')
            conn.commit()

            # Get all uploads in chronological order (oldest first)
            cursor.execute('''
                SELECT id FROM uploads ORDER BY upload_date ASC
            ''')
            uploads = cursor.fetchall()
            conn.close()

            # Process each upload
            for (upload_id,) in uploads:
                df = self.get_report_data(upload_id)
                if df is not None and len(df) > 0:
                    self.update_master_list(upload_id, df)

            # Get final count
            metrics = self.get_master_list_metrics()
            return (metrics['total_rows'], True)

        except Exception as e:
            print(f"Error rebuilding master list: {str(e)}")
            return (0, False)

    def get_master_list_updated_items_count(self):
        """
        Count items that were updated in the master list from the latest upload.
        This EXCLUDES new items (they have their own button).
        Only counts existing items that received FRL/TDF/VBOND updates.
        Returns: int
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get latest upload ID
            latest_id = self.get_latest_upload_id()
            if not latest_id:
                conn.close()
                return 0

            # Count items where last_updated_upload_id = latest upload
            # EXCLUDE new items (last_update_reason = 'NEW')
            cursor.execute(
                "SELECT COUNT(*) FROM master_list WHERE last_updated_upload_id = ? AND last_update_reason != 'NEW'",
                (latest_id,)
            )
            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error counting master list updated items: {str(e)}")
            return 0

    def get_master_list_updated_items_data(self):
        """
        Get items that were updated in the master list from the latest upload.
        This EXCLUDES new items (they have their own button).
        Only returns existing items that received FRL/TDF/VBOND updates.
        Returns: DataFrame with last_update_reason column
        """
        try:
            import pandas as pd

            latest_id = self.get_latest_upload_id()
            if not latest_id:
                return None

            conn = self._get_connection()

            query = '''
                SELECT
                    container, seal_number, carrier, mbl, mi, vessel, hb,
                    outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                    volume, vbond, tdf, last_update_reason
                FROM master_list
                WHERE last_updated_upload_id = ? AND last_update_reason != 'NEW'
                ORDER BY id
            '''

            df = pd.read_sql_query(query, conn, params=(latest_id,))
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting master list updated items data: {str(e)}")
            return None

    # ===== REMOVED ITEMS HISTORY METHODS =====

    def log_removed_items(self, current_upload_id):
        """
        Log items that were removed between the previous upload and current upload.
        This should be called after a new upload is processed.
        Returns: int (count of items logged)
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Get previous upload ID
            cursor.execute('''
                SELECT id, upload_date FROM uploads
                WHERE id < ?
                ORDER BY id DESC
                LIMIT 1
            ''', (current_upload_id,))

            prev_result = cursor.fetchone()

            if not prev_result:
                # No previous upload, nothing to log
                conn.close()
                return 0

            prev_upload_id = prev_result[0]
            prev_upload_date = prev_result[1]

            # Find items that were in previous upload but NOT in current upload
            # and are not already in removed_items_history
            cursor.execute('''
                SELECT
                    p.hb, p.container, p.seal_number, p.carrier, p.mbl, p.mi, p.vessel,
                    p.outer_quantity, p.pcs, p.wt_lbs, p.cnee, p.frl, p.file_no, p.dest,
                    p.volume, p.vbond, p.tdf
                FROM report_data p
                LEFT JOIN report_data c ON p.hb = c.hb AND c.upload_id = ?
                WHERE p.upload_id = ?
                AND p.hb IS NOT NULL
                AND TRIM(p.hb) != ''
                AND c.hb IS NULL
            ''', (current_upload_id, prev_upload_id))

            removed_items = cursor.fetchall()

            if not removed_items:
                conn.close()
                return 0

            # Insert each removed item into history
            count = 0
            for item in removed_items:
                cursor.execute('''
                    INSERT INTO removed_items_history (
                        hb, container, seal_number, carrier, mbl, mi, vessel,
                        outer_quantity, pcs, wt_lbs, cnee, frl, file_no, dest,
                        volume, vbond, tdf, last_seen_upload_id, removed_at_upload_id,
                        last_seen_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (*item, prev_upload_id, current_upload_id, prev_upload_date))
                count += 1

            conn.commit()
            conn.close()

            return count

        except Exception as e:
            print(f"Error logging removed items: {str(e)}")
            return 0

    def get_removed_items_history_count(self):
        """
        Get count of all items ever removed.
        Returns: int
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('SELECT COUNT(*) FROM removed_items_history')
            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            print(f"Error counting removed items history: {str(e)}")
            return 0

    def get_removed_items_history_data(self):
        """
        Get all removed items with their last seen upload date.
        Returns: DataFrame with an extra 'last_seen' column showing the upload date/filename
        """
        try:
            import pandas as pd

            conn = self._get_connection()

            query = '''
                SELECT
                    r.container, r.seal_number, r.carrier, r.mbl, r.mi, r.vessel, r.hb,
                    r.outer_quantity, r.pcs, r.wt_lbs, r.cnee, r.frl, r.file_no, r.dest,
                    r.volume, r.vbond, r.tdf,
                    u.filename as last_seen_file,
                    r.last_seen_date
                FROM removed_items_history r
                LEFT JOIN uploads u ON r.last_seen_upload_id = u.id
                ORDER BY r.removed_at_date DESC, r.id
            '''

            df = pd.read_sql_query(query, conn)
            conn.close()

            return df

        except Exception as e:
            print(f"Error getting removed items history: {str(e)}")
            return None
